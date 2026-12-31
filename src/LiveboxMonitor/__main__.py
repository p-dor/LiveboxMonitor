#!/usr/bin/env python3
### Python program to monitor & administrate a Livebox 4, 5, 6, 7, W7 or S ###

import sys
import os
import re
import traceback
import locale
import argparse

from PyQt6 import QtCore, QtGui, QtWidgets
from wakepy import keep

from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmTask import LmTask
from LiveboxMonitor.app.LmIcons import LmIcon
from LiveboxMonitor.app.LmConfig import LmConf, set_application_style, set_livebox_model, release_check
from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.app.LmSidebar import LmSidebar, LmPageHeader, LmTabWidget, SIDEBAR_WIDTH
from LiveboxMonitor.api.LmSession import LmSession
from LiveboxMonitor.api.LmApiRegistry import ApiRegistry
from LiveboxMonitor.tabs import (LmDeviceListTab, LmInfoTab, LmGraphTab, LmDeviceInfoTab, LmEventsTab,
                                 LmDhcpTab, LmNatPatTab, LmFirewallTab, LmPhoneTab, LmActionsTab,
                                 LmRepeaterTab, LmTvDecoderTab, LmDashboardTab, LmMapTab)
from LiveboxMonitor.dlg.LmLiveboxCnx import LiveboxCnxDialog
from LiveboxMonitor.dlg.LmLiveboxSignin import LiveboxSigninDialog
from LiveboxMonitor.lang.LmLanguages import LANGUAGES_LOCALE, get_main_label as lx, get_main_message as mx
from LiveboxMonitor.tools import LmTools

from LiveboxMonitor.__init__ import __version__


# ################################ VARS & DEFS ################################

# Static Config
NO_THREAD = False   # Use only to speed up testing while developping
TAB_ORDER = [
    LmDashboardTab.TAB_NAME,
    LmDeviceListTab.TAB_NAME,
    LmInfoTab.TAB_NAME,
    LmGraphTab.TAB_NAME,
    LmDeviceInfoTab.TAB_NAME,
    LmEventsTab.TAB_NAME,
    LmMapTab.TAB_NAME,
    LmDhcpTab.TAB_NAME,
    LmNatPatTab.TAB_NAME,
    LmFirewallTab.TAB_NAME,
    LmPhoneTab.TAB_NAME,
    LmActionsTab.TAB_NAME
]

# Groups of tabs in the sidebar with their SVG icon, the last one is displayed at the bottom
SIDEBAR_GROUPS = [
    ("", {
        LmDashboardTab.TAB_NAME: "layout-dashboard"
    }),
    ("Monitoring", {
        LmDeviceListTab.TAB_NAME: "monitor",
        LmInfoTab.TAB_NAME: "gauge",
        LmGraphTab.TAB_NAME: "chart-line",
        LmDeviceInfoTab.TAB_NAME: "info",
        LmEventsTab.TAB_NAME: "bell",
        LmPhoneTab.TAB_NAME: "phone"
    }),
    ("Network", {
        LmMapTab.TAB_NAME: "waypoints",
        LmDhcpTab.TAB_NAME: "network",
        LmNatPatTab.TAB_NAME: "route",
        LmFirewallTab.TAB_NAME: "shield"
    }),
    ("Equipment", {
        LmRepeaterTab.TAB_NAME: "router",
        LmTvDecoderTab.TAB_NAME: "tv"
    }),
    ("", {
        LmActionsTab.TAB_NAME: "zap"
    })
]


# ################################ APPLICATION ################################

# ############# Main window class #############
class LiveboxMonitorUI(QtWidgets.QMainWindow, LmDeviceListTab.LmDeviceList,
                                              LmInfoTab.LmInfo,
                                              LmGraphTab.LmGraph,
                                              LmDeviceInfoTab.LmDeviceInfo,
                                              LmEventsTab.LmEvents,
                                              LmDhcpTab.LmDhcp,
                                              LmNatPatTab.LmNatPat,
                                              LmFirewallTab.LmFirewall,
                                              LmPhoneTab.LmPhone,
                                              LmActionsTab.LmActions,
                                              LmRepeaterTab.LmRepeater,
                                              LmTvDecoderTab.LmTvDecoder,
                                              LmDashboardTab.LmDashboard,
                                              LmMapTab.LmMap):

    ### Initialize the application
    def __init__(self):
        super().__init__()
        self._task = LmTask(self)
        self._reset_flag = False
        self._app_ready = False
        self._status_bar = None
        self._sidebar = None
        self._protocol_numbers = {}
        self._autodiag_dialog = None
        self._repeaters = []
        self._tvdecoders = []
        if not NO_THREAD:
            self.init_event_loop()
            self.init_wifi_stats_loop()
            self.init_stats_loop()
            self.init_repeater_stats_loop()
            self.init_tvdecoder_status_loop()
        self.init_dashboard_loop()
        self.init_map_loop()
        self._application_name = f"Livebox Monitor v{__version__}"
        self.setWindowIcon(QtGui.QIcon(LmIcon.AppIconPixmap))
        if self.restore_window_geometry():
            self.showMaximized()
        else:
            self.show()
        QtCore.QCoreApplication.processEvents()
        if self.signin():
            LmConf.set_cache_directory(self._api._info.get_software_version())
            if not self._api._intf.build_list():
                LmTools.error("Failed to build interface list.")
            self.adjust_to_livebox_model()
            self.init_ui()
            self.setWindowTitle(self.app_window_title())
            LmConf.load_mac_addr_table()
            LmConf.load_spam_calls_table()
            QtCore.QCoreApplication.processEvents()
            self.load_device_list()
            self.init_repeaters()
            self.init_tvdecoders()
            LmConfig.set_tooltips(self._tab_widget.parentWidget(), "main")
            self._app_ready = True
            if not NO_THREAD:
                self.start_event_loop()
                self.start_dashboard_loop()
                self.start_map_loop()

            # Force tag change tasks once app is ready, starting also the loop of the current tab
            self.tab_changed_event(self._tab_widget.currentIndex())

            # Propose to assign local names as LB name if no name base setup yet
            self.propose_to_assign_names_to_unkown_devices()


    ### Create main window
    def init_ui(self):
        # Status bar
        self._status_bar = QtWidgets.QStatusBar()
        self._status_bar_profile = QtWidgets.QLabel(f"[{LmConf.CurrProfile['Name']}]")
        self._status_bar_profile.mousePressEvent = self.status_bar_profile_click
        self._status_bar.addPermanentWidget(self._status_bar_profile)
        self.setStatusBar(self._status_bar)
        QtCore.QCoreApplication.processEvents()

        # Tab Widgets
        if LmTheme.Modern:
            self._tab_widget = LmTabWidget(self, objectName="tabWidget")
        else:
            self._tab_widget = QtWidgets.QTabWidget(self, objectName="tabWidget")
        self._tab_widget.setMovable(True)
        self._tab_widget.currentChanged.connect(self.tab_changed_event)
        self._tab_widget.tabBar().tabMoved.connect(self.tab_moved_event)

        tab_order = self.get_tabs_order()
        for t in tab_order:
            match t:
                case LmDashboardTab.TAB_NAME:
                    self.create_dashboard_tab()
                case LmDeviceListTab.TAB_NAME:
                    self.create_device_list_tab()
                case LmInfoTab.TAB_NAME:
                    self.create_livebox_info_tab()
                case LmGraphTab.TAB_NAME:
                    self.create_graph_tab()
                case LmDeviceInfoTab.TAB_NAME:
                    self.create_device_info_tab()
                case LmEventsTab.TAB_NAME:
                    self.create_events_tab()
                case LmMapTab.TAB_NAME:
                    self.create_map_tab()
                case LmDhcpTab.TAB_NAME:
                    self.create_dhcp_tab()
                case LmNatPatTab.TAB_NAME:
                    self.create_nat_pat_tab()
                case LmFirewallTab.TAB_NAME:
                    self.create_firewall_tab()
                case LmPhoneTab.TAB_NAME:
                    self.create_phone_tab()
                case LmActionsTab.TAB_NAME:
                    self.create_actions_tab()

        if LmTheme.Modern:
            self.create_sidebar()
        else:
            self.setCentralWidget(self._tab_widget)


    ### Create the sidebar & page header replacing the tab bar with modern style
    def create_sidebar(self):
        groups = [(lx(title) if title else "", icons) for title, icons in SIDEBAR_GROUPS]
        self._sidebar = LmSidebar(self._tab_widget, groups)
        self._page_header = LmPageHeader(self._tab_widget)
        self._page_header.set_action(self._dashboard_tab, self._dashboard_refresh_button)
        self._page_header.set_action(self._map_tab, self._map_refresh_button)

        page_box = QtWidgets.QVBoxLayout()
        page_box.setContentsMargins(0, 0, 0, 0)
        page_box.setSpacing(0)
        page_box.addWidget(self._page_header, 0)
        page_box.addWidget(self._tab_widget, 1)

        central_widget = QtWidgets.QWidget(self, objectName="centralWidget")
        hbox = QtWidgets.QHBoxLayout(central_widget)
        hbox.setContentsMargins(0, 0, 0, 0)
        hbox.setSpacing(0)
        hbox.addWidget(self._sidebar, 0)
        hbox.addLayout(page_box, 1)
        self.setCentralWidget(central_widget)

        # Display device counts in the header, delayed to be computed once for a series of changes
        self._device_count_timer = QtCore.QTimer(self)
        self._device_count_timer.setSingleShot(True)
        self._device_count_timer.setInterval(200)
        self._device_count_timer.timeout.connect(self.update_device_count)
        model = self._device_list.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.dataChanged, model.modelReset):
            signal.connect(lambda *_: self._device_count_timer.isActive() or self._device_count_timer.start())


    ### Update device counts in the page header
    def update_device_count(self):
        total = active = unknown = 0
        for i in range(self._device_list.rowCount()):
            if self._device_list.isRowHidden(i):
                continue
            total += 1
            active_item = self._device_list.item(i, LmDeviceListTab.DevCol.Active)
            if (active_item is not None) and active_item.data(QtCore.Qt.ItemDataRole.UserRole):
                active += 1
            name_item = self._device_list.item(i, LmDeviceListTab.DevCol.Name)
            if (name_item is not None) and name_item.data(LmQtTools.ItemDataRole.BadgeRole):
                unknown += 1
        text = lx("Devices: {}   Active: {}   Unknown: {}").format(total, active, unknown) if total else ""
        self._page_header.set_subtitle(self._device_list_tab, text)


    ### Reset the UI, e.g. after a change of profile
    def reset_ui(self):
        self._reset_flag = True
        self.close()


    ### Click on the profile indication in the status bar
    def status_bar_profile_click(self, event):
        self.change_profile_button_click()


    ### Handle change of tab event
    def tab_changed_event(self, new_tab_index):
        if self._app_ready:
            tab = self._tab_widget.widget(new_tab_index)
            match tab.objectName():
                case LmDashboardTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.dashboard_tab_click())
                case LmDeviceListTab.TAB_NAME:
                    if not NO_THREAD:
                        self.resume_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                case LmInfoTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.resume_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                case LmGraphTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.graph_tab_click())
                case LmDeviceInfoTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                case LmEventsTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                case LmMapTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.map_tab_click())
                case LmDhcpTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.dhcp_tab_click())
                case LmNatPatTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.nat_pat_tab_click())
                case LmFirewallTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.firewall_tab_click())
                case LmPhoneTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.phone_tab_click())
                case LmActionsTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.actions_tab_click())
                case LmRepeaterTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.resume_repeater_stats_loop()
                        self.suspend_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.repeater_tab_click(tab.property("Key")))
                case LmTvDecoderTab.TAB_NAME:
                    if not NO_THREAD:
                        self.suspend_wifi_stats_loop()
                        self.suspend_stats_loop()
                        self.suspend_repeater_stats_loop()
                        self.resume_tvdecoder_status_loop()
                    QtCore.QTimer.singleShot(0, lambda: self.tvdecoder_tab_click(tab.property("Key")))


    ### Handle move of tab event
    def tab_moved_event(self, from_index, to_index):
        self.save_tabs_order()


    ### Get tabs order
    def get_tabs_order(self):
        # If nothing in config return the standard order
        if LmConf.Tabs is None:
            return TAB_ORDER

        # Dashboard is the first tab for configurations saved before its creation
        if LmDashboardTab.TAB_NAME not in LmConf.Tabs:
            LmConf.Tabs.insert(0, LmDashboardTab.TAB_NAME)

        # Map is the first network tab for configurations saved before its creation
        if (LmMapTab.TAB_NAME not in LmConf.Tabs) and (LmDhcpTab.TAB_NAME in LmConf.Tabs):
            LmConf.Tabs.insert(LmConf.Tabs.index(LmDhcpTab.TAB_NAME), LmMapTab.TAB_NAME)

        # Rebuild the list by checking in case it would be corrupted / incomplete
        # Keep the order from config for known tabs, then add any missing standard tabs
        tabs = [t for t in LmConf.Tabs if t in TAB_ORDER]
        tabs += [t for t in TAB_ORDER if t not in tabs]
        return tabs


    ### Save tabs order in configuration
    def save_tabs_order(self):
        LmConf.Tabs = []    # Reset
        for i in range(self._tab_widget.count()):
            tab = self._tab_widget.widget(i)
            key = tab.property("Key")
            if key is not None:
                LmConf.Tabs.append(f"{tab.objectName()}_{key}")
            else:
                LmConf.Tabs.append(tab.objectName())
        LmConf.save()


    ### Get tab index from name & key, key can be None, returns -1 of not found
    def get_tab_index(self, name, key):
        for i in range(self._tab_widget.count()):
            tab = self._tab_widget.widget(i)
            if (name == tab.objectName()) and (key == tab.property("Key")):
                return i
        return -1


    ### Restore main window size & position from configuration, returns True if window must be maximized
    def restore_window_geometry(self):
        rect = QtCore.QRect(100, 100, 1300, 102 + LmConfig.window_height(21))    # Default
        if LmTheme.Modern:      # Add space for the sidebar if possible
            rect.setWidth(max(1300, min(1300 + SIDEBAR_WIDTH, self.screen().availableGeometry().width() - 200)))
        maximized = False

        w = LmConf.Window
        if isinstance(w, dict):
            try:
                saved_rect = QtCore.QRect(int(w["X"]), int(w["Y"]), int(w["Width"]), int(w["Height"]))
                saved_maximized = bool(w.get("Maximized", False))
            except Exception as e:
                LmTools.error(f"Invalid saved window geometry: {e}")
            else:
                if self.is_rect_on_screens(saved_rect):
                    rect = saved_rect
                    maximized = saved_maximized
                else:
                    LmTools.log_debug(1, "Saved window geometry is out of screens, applying default")

        self.setGeometry(rect)
        return maximized


    ### Check if a window rect is fully visible on the available area of the connected screens
    @staticmethod
    def is_rect_on_screens(rect):
        # Reject absurd sizes
        if (rect.width() < 200) or (rect.height() < 100):
            return False

        screens_area = QtGui.QRegion()
        for screen in QtGui.QGuiApplication.screens():
            screens_area = screens_area.united(QtGui.QRegion(screen.availableGeometry()))
        return QtGui.QRegion(rect).subtracted(screens_area).isEmpty()


    ### Save main window size & position in configuration
    def save_window_geometry(self):
        maximized = bool(self.windowState() & QtCore.Qt.WindowState.WindowMaximized)
        if maximized or self.isMinimized():
            rect = self.normalGeometry()
        else:
            rect = self.geometry()
        if not rect.isValid():
            return

        LmConf.Window = {"X": rect.x(), "Y": rect.y(), "Width": rect.width(), "Height": rect.height(), "Maximized": maximized}
        LmConf.save()


    ### Window close event - called by PyQT
    def closeEvent(self, event):
        # Save window geometry only if app fully started (close is also called during sign in)
        if self._app_ready:
            self.save_window_geometry()

        if not NO_THREAD:
            self._task.start(lx("Terminating threads..."))
            try:
                self.stop_event_loop()
                self.stop_stats_loop()
                self.stop_wifi_stats_loop()
                self.stop_repeater_stats_loop()
                self.stop_tvdecoder_status_loop()
                self.stop_dashboard_loop()
                self.stop_map_loop()
            finally:
                self._task.end()
        event.accept()


    ### Last chance to release resources
    def app_terminate(self):
        self.signout_repeaters()
        self.signout()
        self._app_ready = False
        if self._sidebar is not None:
            self._sidebar.stop()
            self._sidebar = None


    ### Sign in to Livebox
    def signin(self):
        while True:
            self._task.start(lx("Signing in..."))
            session = LmSession(LmConf.LiveboxURL, f"LiveboxMonitor_{LmConf.CurrProfile['Name']}")
            try:
                r = session.signin(LmConf.LiveboxUser, LmConf.LiveboxPassword, not LmConf.SavePasswords)
            except Exception as e:
                LmTools.error(str(e))
                r = -1
            finally:
                self._task.end()
            if r > 0:
                self._api = ApiRegistry(session)
                return True
            self._api = None
            self.close()

            if r < 0:
                dialog = LiveboxCnxDialog(LmConf.LiveboxURL, self)
                if dialog.exec():
                    url = dialog.get_url()
                    # Remove unwanted characters (can be set via Paste action) + cleanup
                    url = LmTools.clean_url(re.sub("[\n\t]", "", url))
                    LmConf.set_livebox_url(url)
                    self.show()
                    continue
                else:
                    self.display_error(mx("Cannot connect to the Livebox.", "cnx"))
                    return False

            dialog = LiveboxSigninDialog(LmConf.LiveboxUser, LmConf.LiveboxPassword, LmConf.SavePasswords, self)
            if dialog.exec():
                # Remove unwanted characters (can be set via Paste action)
                user = re.sub("[\n\t]", "", dialog.get_user())
                password = re.sub("[\n\t]", "", dialog.get_password())
                LmConf.SavePasswords = dialog.get_save_passwords()
                LmConf.set_livebox_user_password(user, password)
                self.show()
            else:
                self.display_error(mx("Livebox authentication failed.", "auth"))
                return False


    ### Check if signed to Livebox
    def is_signed(self):
        return self._api is not None


    ### Sign out from Livebox
    def signout(self):
        if self.is_signed():
            self._api.close()
            self._api = None


    ### Adjust configuration to Livebox model
    def adjust_to_livebox_model(self):
        LmConf.set_livebox_mac(self._api._info.get_mac())

        LmTools.log_debug(1, f"Identified Livebox model: {self._api._info.get_model_name()} ([{self._api._info.get_model()}] {self._api._info.get_raw_model_name()})")

        self.determine_fiber_link()
        self.determine_livebox_pro()
        set_livebox_model(self._api._info.get_model())


    ### Determine link type and if fiber or not
    def determine_fiber_link(self):
        # Determine link type
        try:
            d = self._api._info.get_wan_status()
        except Exception as e:
            LmTools.error(str(e))
            self._link_type = "UNKNOWN"
        else:
            self._link_type = d.get("LinkType", "UNKNOWN").upper()

        # Determine fiber link
        model = self._api._info.get_model()
        if model >= 5:
            self._fiber_link = True
        elif model <= 3:
            self._fiber_link = False
        else:
            # Check link type for Livebox 4
            self._fiber_link = (self._link_type == "SFP")

        LmTools.log_debug(1, f"Identified link type: {self._link_type}")
        LmTools.log_debug(1, f"Identified fiber link: {self._fiber_link}")


    ### Determine if Pro or Residential subscription
    def determine_livebox_pro(self):
        try:
            d = self._api._info.get_connection_status()
        except Exception as e:
            LmTools.error(str(e))
            self._livebox_pro = False
        else:
            offer_type = d.get("OfferType")
            if offer_type is None:
                LmTools.error("Missing offer type in NMC:get, cannot determine Livebox Pro model")
                self._livebox_pro = False
            else:
                self._livebox_pro = "PRO" in offer_type.upper()

        LmTools.log_debug(1, f"Identified Livebox Pro: {self._livebox_pro}")


    ### Exit with escape
    def keyPressEvent(self, e):
        if e.key() == QtCore.Qt.Key.Key_Escape:
            self.close()


    ### Return window base title to use
    def app_window_title(self):
        if (self._status_bar is None) and (len(LmConf.Profiles) > 1):
            return f"{self._application_name} [{LmConf.CurrProfile['Name']}]"
        return self._application_name


    # Display an error popup
    def display_error(self, error_msg, silent=False):
        LmTools.error(error_msg.rstrip())

        if not silent:
            self._task.suspend()
            try:
                LmQtTools.display_error(error_msg, self)
            finally:
                self._task.resume()


    # Display a status popup
    def display_status(self, status_msg):
        self._task.suspend()
        try:
            LmQtTools.display_status(status_msg, self)
        finally:
            self._task.resume()


    # Ask a question and return True if OK clicked
    def ask_question(self, question_msg):
        self._task.suspend()
        try:
            answer = LmQtTools.ask_question(question_msg, self)
        finally:
            self._task.resume()
        return answer


    # Display an info text popup
    def display_infos(self, title, info_msg, info_doc=None):
        self._task.suspend()
        try:
            LmQtTools.display_infos(title, info_msg, info_doc, self)
        finally:
            self._task.resume()


    ### Switch to network map tab
    def switch_to_map_tab(self):
        self._tab_widget.setCurrentWidget(self._map_tab)


    ### Switch to dashboard tab
    def switch_to_dashboard_tab(self):
        self._tab_widget.setCurrentWidget(self._dashboard_tab)


    ### Switch to device list tab
    def switch_to_device_list_tab(self):
        self._tab_widget.setCurrentWidget(self._device_list_tab)


    ### Switch to Livebox infos tab
    def switch_to_livebox_infos_tab(self):
        self._tab_widget.setCurrentWidget(self._livebox_info_tab)


    ### Switch to graph tab
    def switch_to_graph_tab(self):
        self._tab_widget.setCurrentWidget(self._graph_tab)


    ### Switch to device infos tab
    def switch_to_device_infos_tab(self):
        self._tab_widget.setCurrentWidget(self._device_info_tab)


    ### Switch to device events tab
    def switch_to_device_events_tab(self):
        self._tab_widget.setCurrentWidget(self._events_tab)


    ### Switch to DHCP tab
    def switch_to_dhcp_tab(self):
        self._tab_widget.setCurrentWidget(self._dhcp_tab)


    ### Switch to NAT/PAT tab
    def switch_to_nat_pat_tab(self):
        self._tab_widget.setCurrentWidget(self._nat_pat_tab)


    ### Switch to firewall tab
    def switch_to_firewall_tab(self):
        self._tab_widget.setCurrentWidget(self._firewall_tab)


    ### Switch to phone tab
    def switch_to_phone_tab(self):
        self._tab_widget.setCurrentWidget(self._phone_tab)


    ### Switch to actions tab
    def switch_to_actions_tab(self):
        self._tab_widget.setCurrentWidget(self._actions_tab)


# ### wakepy error handler
def wake_py_failure(result):
    LmTools.error(f"Failed to keep system awake mode={result.mode_name} active={result.active_method} success={result.success} err={result.get_failure_text()}")


# ### Fatal error handler
def except_hook(type, value, trace_back):
    trace_back = "".join(traceback.format_exception(type, value, trace_back))

    msg_box = QtWidgets.QMessageBox()
    msg_box.setWindowTitle(lx("Fatal Error"))
    msg_box.setIcon(QtWidgets.QMessageBox.Icon.Critical)
    msg_box.setText(f"{trace_back}\nApplication will now quit.")
    msg_box.exec()

    QtWidgets.QApplication.quit()


# ############# Main #############
def main(native_run=False):
    # Prevent logging to fail if running without console
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")

    LmConf.set_native_run(native_run)

    app = QtWidgets.QApplication(sys.argv)
    sys.excepthook = except_hook

    # Command line parameters - before loading config as profile detection must apply redirections
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument("--redir", "-r", help="add a url redirection, REDIR format must be url1=url2", action="append")
    args = arg_parser.parse_args()
    if args.redir:
        LmSession.load_url_redirections(args.redir)

    if LmConf.load():
        set_application_style()     # Useful for the dialogs displayed before the main window
        LmConf.load_custom_device_icons()
        release_check()

        while True:
            set_application_style()

            # Apply decoupled saved preferences
            LmConf.apply_saved_prefs()

            # Assign Python locale to selected preference (useful e.g. for pyqtgraph time axis localization)
            try:
                locale.setlocale(locale.LC_ALL, (LANGUAGES_LOCALE[LmConf.Language], "UTF-8"))
            except Exception as e:
                LmTools.error(f"setlocale() error: {e}")

            # Set Qt language to selected preference
            translator = QtCore.QTranslator()
            trans_path = QtCore.QLibraryInfo.path(QtCore.QLibraryInfo.LibraryPath.TranslationsPath)
            translator.load("qtbase_" + LmConf.Language.lower(), trans_path)
            app.installTranslator(translator)

            # Start UI
            ui = LiveboxMonitorUI()
            app.aboutToQuit.connect(ui.app_terminate)
            if ui.is_signed():
                if LmConf.PreventSleep:
                    with keep.running(on_fail=wake_py_failure):
                        app.exec()
                else:
                    app.exec()
                if not ui._reset_flag:
                    break
            else:
                break


if __name__ == "__main__":
    main(True)
