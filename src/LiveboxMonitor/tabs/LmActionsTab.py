### Livebox Monitor actions tab module ###

import webbrowser

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmGenApiDocumentation
from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmIcons import LmIcon
from LiveboxMonitor.app.LmConfig import LmConf, set_application_style
from LiveboxMonitor.app.LmSwitch import LmSwitch
from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.dlg.LmPrefs import PrefsDialog
from LiveboxMonitor.dlg.LmEmailSetup import EmailSetupDialog
from LiveboxMonitor.dlg.LmWifiConfig import WifiConfigDialog
from LiveboxMonitor.dlg.LmScheduler import SchedulerDialog, Mode
from LiveboxMonitor.dlg.LmWifiGlobalStatus import WifiGlobalStatusDialog
from LiveboxMonitor.dlg.LmWifiAnalysis import WifiAnalysisDialog
from LiveboxMonitor.dlg.LmRebootHistory import RebootHistoryDialog
from LiveboxMonitor.dlg.LmSpeedTests import SpeedTestsDialog
from LiveboxMonitor.dlg.LmDynDns import DynDnsSetupDialog
from LiveboxMonitor.dlg.LmDmz import DmzSetupDialog
from LiveboxMonitor.dlg.LmRouting import RoutingSetupDialog
from LiveboxMonitor.dlg.LmBackupRestore import BackupRestoreDialog
from LiveboxMonitor.dlg.LmScreen import ScreenDialog
from LiveboxMonitor.dlg.LmCallApi import CallApiDialog
from LiveboxMonitor.lang.LmLanguages import get_actions_label as lx, get_actions_message as mx
from LiveboxMonitor.tools import LmTools

from LiveboxMonitor.__init__ import __url__, __copyright__


# ################################ VARS & DEFS ################################

# Tab name
TAB_NAME = "actionTab"

# Static Config
BUTTON_WIDTH = 150


# ################################ LmActions class ################################
class LmActions:

    ### Create actions tab
    def create_actions_tab(self):
        self._actions_tab = QtWidgets.QWidget(objectName=TAB_NAME)
        self._wifi_switches_loading = False

        # Wifi & Misc column
        left_zone = QtWidgets.QVBoxLayout()
        left_zone.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        left_zone.setSpacing(20)

        # Wifi buttons group
        wifi_buttons = QtWidgets.QVBoxLayout()
        wifi_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        wifi_buttons.setSpacing(20)

        wifi_set = QtWidgets.QHBoxLayout()
        wifi_set.setSpacing(20)

        wifi_config_button = QtWidgets.QPushButton(lx("Configuration..."), objectName="wifiConfig")
        wifi_config_button.clicked.connect(self.wifi_config_button_click)
        wifi_config_button.setMinimumWidth(BUTTON_WIDTH)
        wifi_set.addWidget(wifi_config_button, 1)

        self._wifi_switch = LmSwitch(lx("ON"), lx("OFF"), objectName="wifiSwitch")
        self._wifi_switch._state_requested.connect(self.wifi_switch_click)
        wifi_set.addWidget(self._wifi_switch)
        wifi_buttons.addLayout(wifi_set, 0)

        guest_wifi_set = QtWidgets.QHBoxLayout()
        guest_wifi_set.setSpacing(20)

        wifi_guest_config_button = QtWidgets.QPushButton(lx("Guest..."), objectName="wifiGuestConfig")
        wifi_guest_config_button.clicked.connect(self.wifi_guest_config_button_click)
        wifi_guest_config_button.setMinimumWidth(BUTTON_WIDTH)
        guest_wifi_set.addWidget(wifi_guest_config_button, 1)

        self._guest_wifi_switch = LmSwitch(lx("ON"), lx("OFF"), objectName="guestWifiSwitch")
        self._guest_wifi_switch._state_requested.connect(self.guest_wifi_switch_click)
        guest_wifi_set.addWidget(self._guest_wifi_switch)
        wifi_buttons.addLayout(guest_wifi_set, 0)

        scheduler_set = QtWidgets.QHBoxLayout()
        scheduler_set.setSpacing(20)

        scheduler_config_button = QtWidgets.QPushButton(lx("Scheduler..."), objectName="schedulerConfig")
        scheduler_config_button.clicked.connect(self.scheduler_config_button_click)
        scheduler_config_button.setMinimumWidth(BUTTON_WIDTH)
        scheduler_set.addWidget(scheduler_config_button, 1)

        self._scheduler_switch = LmSwitch(lx("ON"), lx("OFF"), objectName="schedulerSwitch")
        self._scheduler_switch._state_requested.connect(self.scheduler_switch_click)
        scheduler_set.addWidget(self._scheduler_switch)
        wifi_buttons.addLayout(scheduler_set, 0)

        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        wifi_buttons.addWidget(separator)

        wifi_global_status_button = QtWidgets.QPushButton(lx("Show Global Status..."), objectName="wifiGlobalStatus")
        wifi_global_status_button.clicked.connect(self.wifi_global_status_button_click)
        wifi_buttons.addWidget(wifi_global_status_button)

        wifi_analysis_button = QtWidgets.QPushButton(lx("Wifi Analysis..."), objectName="wifiAnalysis")
        wifi_analysis_button.clicked.connect(self.wifi_analysis_button_click)
        wifi_buttons.addWidget(wifi_analysis_button)

        wifi_group_box = QtWidgets.QGroupBox(lx("Wifi"), objectName="wifiGroup")
        wifi_group_box.setLayout(wifi_buttons)
        left_zone.addWidget(wifi_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Misc buttons
        misc_buttons = QtWidgets.QVBoxLayout()
        misc_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        misc_buttons.setSpacing(20)

        backup_restore_button = QtWidgets.QPushButton(lx("Backup and Restore..."), objectName="backupRestore")
        backup_restore_button.clicked.connect(self.backup_restore_button_click)
        backup_restore_button.setMinimumWidth(BUTTON_WIDTH)
        misc_buttons.addWidget(backup_restore_button)

        screen_button = QtWidgets.QPushButton(lx("LEDs and Screen..."), objectName="screen")
        screen_button.clicked.connect(self.screen_button_click)
        screen_button.setMinimumWidth(BUTTON_WIDTH)
        misc_buttons.addWidget(screen_button)
        if self._api._info.get_model() < 6:
            screen_button.setEnabled(False)

        misc_group_box = QtWidgets.QGroupBox(lx("Miscellaneous"), objectName="miscGroup")
        misc_group_box.setLayout(misc_buttons)
        left_zone.addWidget(misc_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Reboot & Network column
        middle_zone = QtWidgets.QVBoxLayout()
        middle_zone.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        middle_zone.setSpacing(20)

        # Reboot buttons
        reboot_buttons = QtWidgets.QVBoxLayout()
        reboot_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        reboot_buttons.setSpacing(20)

        reboot_livebox_button = QtWidgets.QPushButton(lx("Reboot Livebox..."), objectName="rebootLivebox")
        reboot_livebox_button.clicked.connect(self.reboot_livebox_button_click)
        reboot_livebox_button.setMinimumWidth(BUTTON_WIDTH)
        reboot_buttons.addWidget(reboot_livebox_button)

        reset_livebox_button = QtWidgets.QPushButton(lx("Factory Reset Livebox..."), objectName="resetLivebox")
        reset_livebox_button.clicked.connect(self.reset_livebox_button_click)
        reset_livebox_button.setMinimumWidth(BUTTON_WIDTH)
        reboot_buttons.addWidget(reset_livebox_button)

        reboot_history_button = QtWidgets.QPushButton(lx("Reboot History..."), objectName="rebootHistory")
        reboot_history_button.clicked.connect(self.reboot_history_button_click)
        reboot_history_button.setMinimumWidth(BUTTON_WIDTH)
        reboot_buttons.addWidget(reboot_history_button)

        reboot_group_box = QtWidgets.QGroupBox(lx("Reboots"), objectName="rebootGroup")
        reboot_group_box.setLayout(reboot_buttons)
        middle_zone.addWidget(reboot_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Network buttons
        network_buttons = QtWidgets.QVBoxLayout()
        network_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        network_buttons.setSpacing(20)

        speedtests_button = QtWidgets.QPushButton(lx("Speed Tests..."), objectName="speedTests")
        speedtests_button.clicked.connect(self.speedtests_button_click)
        speedtests_button.setMinimumWidth(BUTTON_WIDTH)
        network_buttons.addWidget(speedtests_button)

        dyndns_button = QtWidgets.QPushButton(lx("DynDNS..."), objectName="dynDNS")
        dyndns_button.clicked.connect(self.dyndns_button_click)
        dyndns_button.setMinimumWidth(BUTTON_WIDTH)
        network_buttons.addWidget(dyndns_button)

        dmz_button = QtWidgets.QPushButton(lx("DMZ..."), objectName="dmz")
        dmz_button.clicked.connect(self.dmz_button_click)
        dmz_button.setMinimumWidth(BUTTON_WIDTH)
        network_buttons.addWidget(dmz_button)

        routing_button = QtWidgets.QPushButton(lx("Routing Table..."), objectName="routingTable")
        routing_button.clicked.connect(self.routing_button_click)
        routing_button.setMinimumWidth(BUTTON_WIDTH)
        network_buttons.addWidget(routing_button)
        if not self._livebox_pro:
            routing_button.setEnabled(False)

        network_group_box = QtWidgets.QGroupBox(lx("Network"), objectName="networkGroup")
        network_group_box.setLayout(network_buttons)
        middle_zone.addWidget(network_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # About, preferences, debug and quit column
        right_zone = QtWidgets.QVBoxLayout()

        # About box
        about_widgets = QtWidgets.QVBoxLayout()
        about_widgets.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        about_widgets.setSpacing(15)

        app_icon = QtWidgets.QLabel(objectName="appIcon")
        app_icon.setPixmap(LmIcon.AppIconPixmap)
        app_icon.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        app_icon.setMaximumWidth(64)
        app_icon.setMinimumWidth(64)
        about_widgets.addWidget(app_icon, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

        app_name = QtWidgets.QLabel(self._application_name, objectName="appName")
        app_name.setFont(LmQtTools.BOLD_FONT)
        about_widgets.addWidget(app_name, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

        about_widgets.addWidget(QtWidgets.QLabel(lx("An Open Source project")), 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

        open_source_url = QtWidgets.QLabel(__url__, objectName="openSourceURL")
        open_source_url.setStyleSheet(LmTheme.text_style("link"))
        open_source_url.mousePressEvent = self.open_source_button_click
        about_widgets.addWidget(open_source_url, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

        about_widgets.addWidget(QtWidgets.QLabel(__copyright__), 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

        about_group_box = QtWidgets.QGroupBox(lx("About"), objectName="aboutGroup")
        about_group_box.setLayout(about_widgets)

        right_zone.addWidget(about_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Setup box
        setup_buttons = QtWidgets.QVBoxLayout()
        setup_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        setup_buttons.setSpacing(15)

        prefs_button = QtWidgets.QPushButton(lx("Preferences..."), objectName="prefs")
        prefs_button.clicked.connect(self.prefs_button_click)
        setup_buttons.addWidget(prefs_button)

        change_profile_button = QtWidgets.QPushButton(lx("Change Profile..."), objectName="changeProfile")
        change_profile_button.clicked.connect(self.change_profile_button_click)
        setup_buttons.addWidget(change_profile_button)

        email_setup_button = QtWidgets.QPushButton(lx("Email Setup..."), objectName="emailSetup")
        email_setup_button.clicked.connect(self.email_setup_button_click)
        setup_buttons.addWidget(email_setup_button)

        setup_group_box = QtWidgets.QGroupBox(lx("Setup"), objectName="setupGroup")
        setup_group_box.setLayout(setup_buttons)

        right_zone.addWidget(setup_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Debug box
        debug_buttons = QtWidgets.QVBoxLayout()
        debug_buttons.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        debug_buttons.setSpacing(10)

        set_log_level_button = QtWidgets.QPushButton(lx("Set Log Level..."), objectName="setLogLevel")
        set_log_level_button.clicked.connect(self.set_log_level_button_click)
        debug_buttons.addWidget(set_log_level_button)
        call_api_button = QtWidgets.QPushButton(lx("Call APIs..."), objectName="callApis")
        call_api_button.clicked.connect(self.call_api_button_click)
        debug_buttons.addWidget(call_api_button)
        gen_doc_button = QtWidgets.QPushButton(lx("Generate API Documentation..."), objectName="getApiDoc")
        gen_doc_button.clicked.connect(self.get_doc_button_click)
        debug_buttons.addWidget(gen_doc_button)

        debug_group_box = QtWidgets.QGroupBox(lx("Debug"), objectName="debugGroup")
        debug_group_box.setLayout(debug_buttons)

        right_zone.addWidget(debug_group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        # Quit button
        quit_button = QtWidgets.QPushButton(lx("Quit Application"), objectName="quit")
        quit_button.clicked.connect(self.quit_button_click)
        quit_button.setMinimumWidth(BUTTON_WIDTH)
        right_zone.addWidget(quit_button, 1, QtCore.Qt.AlignmentFlag.AlignBottom)

        # Layout
        hbox = QtWidgets.QHBoxLayout()
        hbox.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        hbox.setSpacing(40)
        hbox.addLayout(left_zone, 1)
        hbox.addLayout(middle_zone, 1)
        hbox.addLayout(right_zone, 1)
        self._actions_tab.setLayout(hbox)

        LmConfig.set_tooltips(self._actions_tab, "actions")
        self._tab_widget.addTab(self._actions_tab, lx("Actions"))


    ### Click on Actions tab
    def actions_tab_click(self):
        self.load_wifi_switches()


    ### Load the real states of the Wifi switches, potentially with the state expected for one of them after a change
    def load_wifi_switches(self, changed_switch=None, expected=None):
        if self._wifi_switches_loading or not self.is_signed():     # Avoid reentrency during tab drag&drop
            return

        self._wifi_switches_loading = True
        self._task.start(lx("Getting Wifi Status..."))
        try:
            switches = [(self._wifi_switch, self._api._wifi.get_enable),
                        (self._guest_wifi_switch, self._api._wifi.get_guest_enable),
                        (self._scheduler_switch, self._api._wifi.get_scheduler_enable)]
            switches.sort(key=lambda s: s[0] is not changed_switch)     # Changed one first
            reachable = True
            for s, get_function in switches:
                if reachable:
                    loaded = s.load_state(get_function, expected if s is changed_switch else None)
                    if s is self._wifi_switch:
                        reachable = loaded
                else:   # Livebox most likely unreachable, don't wait for a timeout for each switch
                    s.set_state(None)
        finally:
            self._task.end()
            self._wifi_switches_loading = False


    ### Click on Wifi config button
    def wifi_config_button_click(self):
        self.configure_wifi(self._api._wifi, lambda expected: self.load_wifi_switches(self._wifi_switch, expected))


    ### Click on Wifi guest config button
    def wifi_guest_config_button_click(self):
        self.configure_wifi(self._api._wifi, lambda expected: self.load_wifi_switches(self._guest_wifi_switch, expected), guest=True)


    ### Configure Wifi of the Livebox, its guest Wifi, or Wifi of a repeater
    ### load_switches is called once the setup is sent, with the expected enable state or None if it failed
    ### selection is the radio and the channel to preselect if any
    def configure_wifi(self, wifi_api, load_switches, guest=False, repeater=False, selection=None):
        self._task.start(lx("Getting Guest Wifi Configuration...") if guest else lx("Getting Wifi Configuration..."))
        try:
            c = wifi_api.get_guest_config() if guest else wifi_api.get_config()
        except Exception as e:
            LmTools.error(str(e))
            c = None
        finally:
            self._task.end()
        if (c is None) or (not len(c["Intf"])):
            self.display_error(mx("Something failed while trying to get wifi configuration.", "wifiGetConfErr"))
            return

        wifi_config_dialog = WifiConfigDialog(self, c, guest=guest, repeater=repeater)
        if selection:
            wifi_config_dialog.select_channel(*selection)
        if wifi_config_dialog.exec():
            self._task.start(lx("Setting Guest Wifi Configuration...") if guest else lx("Setting Wifi Configuration..."))
            expected = None
            try:
                n = wifi_config_dialog.get_config()
                if wifi_api.set_guest_config(c, n) if guest else wifi_api.set_config(c, n):
                    expected = n["Enable"]
                else:
                    self.display_error(mx("Something failed while trying to set wifi configuration.", "wifiSetConfErr"))
            except Exception as e:
                LmTools.error(str(e))
            finally:
                self._task.end()
            load_switches(expected)


    ### Click on Wifi scheduler config button
    def scheduler_config_button_click(self):
        self._task.start(lx("Getting Wifi Scheduler Configuration..."))
        try:
            schedule = self._api._wifi.get_schedule()
        except Exception as e:
            self.display_error(str(e))
            schedule = None
        finally:
            self._task.end()
        scheduler_dialog = SchedulerDialog(self, Mode.LBWifi, schedule)
        if scheduler_dialog.exec():
            self._task.start(lx("Setting Wifi Scheduler Configuration..."))
            try:
                schedule = scheduler_dialog.get_schedule()
                self._api._wifi.set_schedule(schedule)

                # Sync repeater's schedules if asked
                if scheduler_dialog.get_sync_repeaters_option():
                    schedule = scheduler_dialog.get_repeater_schedule()
                    for r in self._repeaters:
                        try:
                            if r.is_signed() and r.has_scheduler():
                                r._api._wifi.set_schedule(schedule)
                        except Exception as e:
                            self.display_error(str(e))

            except Exception as e:
                self.display_error(str(e))
            finally:
                self._task.end()
            self.load_wifi_switches()


    ### Click on Wifi switch
    def wifi_switch_click(self, enable):
        if enable:
            self.set_wifi_switch(self._wifi_switch, True, self._api._wifi.set_enable,
                                 lx("Activating Wifi..."))
        else:
            self.set_wifi_switch(self._wifi_switch, False, self._api._wifi.set_enable,
                                 lx("Deactivating Wifi..."))


    ### Click on guest Wifi switch
    def guest_wifi_switch_click(self, enable):
        if enable:
            self.set_wifi_switch(self._guest_wifi_switch, True, self._api._wifi.set_guest_enable,
                                 lx("Activating Guest Wifi..."))
        else:
            self.set_wifi_switch(self._guest_wifi_switch, False, self._api._wifi.set_guest_enable,
                                 lx("Deactivating Guest Wifi..."))


    ### Click on Scheduler switch
    def scheduler_switch_click(self, enable):
        if enable:
            self.set_wifi_switch(self._scheduler_switch, True, self._api._wifi.set_scheduler_enable,
                                 lx("Activating Wifi Scheduler..."))
        else:
            self.set_wifi_switch(self._scheduler_switch, False, self._api._wifi.set_scheduler_enable,
                                 lx("Deactivating Wifi Scheduler..."))


    ### Apply the state requested by a Wifi switch
    def set_wifi_switch(self, switch, enable, set_function, task):
        expected = None
        self._task.start(task)
        try:
            set_function(enable)
            expected = enable
        except Exception as e:
            self.display_error(str(e))
        finally:
            self._task.end()

        # Load all states as settings depend on each other, e.g. deactivating the scheduler activates the Wifi
        self.load_wifi_switches(switch, expected)


    ### Click on Global Wifi Status button
    def wifi_global_status_button_click(self):
        self._task.start(lx("Getting Wifi Global Status..."))
        try:
            # Getting Livebox status
            livebox_status = self._api._wifi.get_global_wifi_status()

            # Getting Repeater statuses
            global_status = self.get_repeaters_wifi_status()
            global_status.insert(0, livebox_status)
        finally:
            self._task.end()

        status_dialog = WifiGlobalStatusDialog(self, global_status)
        status_dialog.exec()


    ### Click on Wifi analysis button
    def wifi_analysis_button_click(self):
        selection = self.analyse_wifi()
        if selection:
            self.configure_wifi(self._api._wifi, lambda expected: self.load_wifi_switches(self._wifi_switch, expected), selection=selection)


    ### Analyse Wifi networks around the Livebox, or a repeater if given
    ### Returns the radio and the channel to configure if requested, otherwise None
    def analyse_wifi(self, repeater=None):
        access_points = [("Livebox", self._api, "")]
        access_points += [(r._name, r._api if r.is_signed() and (r.is_active() or (r is repeater)) else None, r._mac_addr)
                          for r in self._repeaters]
        if repeater:    # Device to analyse must be first
            access_points.insert(0, access_points.pop(self._repeaters.index(repeater) + 1))
        linked = [r._name for r in self._repeaters if self.is_wifi_device(r._key)]

        analysis_dialog = WifiAnalysisDialog(self, access_points, linked)
        return analysis_dialog.get_selection() if analysis_dialog.exec() else None


    ### Click on the Backup & Restore button
    def backup_restore_button_click(self):
        backup_restore_dialog = BackupRestoreDialog(self)
        backup_restore_dialog.exec()


    ### Click on LEDs & Screen setup button
    def screen_button_click(self):
        try:
            orange_led_level = self._api._screen.get_orange_led_level()
            show_wifi_password = self._api._screen.get_show_wifi_password()
        except Exception as e:
            self.display_error(str(e))
            return

        screen_dialog = ScreenDialog(orange_led_level, show_wifi_password, self)
        if screen_dialog.exec():
            self._task.start(lx("Setting LEDs & Screen Setup..."))

            try:
                # Set orange LED level if changed
                new_orange_led_level = screen_dialog.get_orange_led_level()
                if new_orange_led_level != orange_led_level:
                    try:
                        self._api._screen.set_orange_led_level(new_orange_led_level)
                    except Exception as e:
                        self.display_error(str(e))

                # Set show wifi password if changed
                new_show_wifi_password = screen_dialog.get_show_wifi_password()
                if new_show_wifi_password != show_wifi_password:
                    try:
                        self._api._screen.set_show_wifi_password(new_show_wifi_password)
                    except Exception as e:
                        self.display_error(str(e))
            finally:
                self._task.end()


    ### Click on Reboot Livebox button
    def reboot_livebox_button_click(self):
        if self.ask_question(mx("Are you sure you want to reboot the Livebox?", "lbReboot")):
            self._task.start(lx("Rebooting Livebox..."))
            try:
                self._api._reboot.reboot_device()
            except Exception as e:
                self.display_error(str(e))
                return
            finally:
                self._task.end()
            self.display_status(mx("Application will now quit.", "appQuit"))
            self.close()


    ### Click on Factory Reset Livebox button
    def reset_livebox_button_click(self):
        if self.ask_question(mx("Are you sure you want to reset the Livebox to factory settings?", "lbReset")):
            # Warn in case auto restore is enabled
            try:
                d = self._api._backup.get_status()
            except Exception as e:
                LmTools.error(str(e))
                auto_restore_enabled = False
            else:
                auto_restore_enabled = d.get("Enable", False)
            if auto_restore_enabled:
                if self.ask_question(mx("Do you want to disable automatic restoration of your configuration?", "autoRestore")):
                    try:
                        self._api._backup.set_auto_backup_enable(False)
                    except Exception as e:
                        self._app.display_error(str(e))

            # Apply reset
            self._task.start(lx("Resetting Livebox..."))
            try:
                self._api._reboot.factory_reset()
            except Exception as e:
                self.display_error(str(e))
                return
            finally:
                self._task.end()
            self.display_status(mx("Application will now quit.", "appQuit"))
            self.close()


    ### Click on Reboot History button
    def reboot_history_button_click(self):
        self._task.start(lx("Getting Reboot History..."))
        try:
            d = self._api._reboot.get_history()
        except Exception as e:
            self.display_error(str(e))
            return
        finally:
            self._task.end()

        history_dialog = RebootHistoryDialog("Livebox", self)
        history_dialog.load_history(d)
        history_dialog.exec()


    ### Click on Speed Tests button
    def speedtests_button_click(self):
        self._autodiag_dialog = SpeedTestsDialog(self)
        try:
            self._autodiag_dialog.exec()
        finally:
            self._autodiag_dialog = None


    ### Click on DynDNS button
    def dyndns_button_click(self):
        dyndns_setup_dialog = DynDnsSetupDialog(self)
        dyndns_setup_dialog.exec()


    ### Click on DMZ button
    def dmz_button_click(self):
        dmz_setup_dialog = DmzSetupDialog(self)
        dmz_setup_dialog.exec()


    ### Click on Routing button
    def routing_button_click(self):
        routing_setup_dialog = RoutingSetupDialog(self)
        routing_setup_dialog.exec()


    ### Open Source project web button
    def open_source_button_click(self, event):
        webbrowser.open_new_tab(__url__)


    ### Click on preferences button
    def prefs_button_click(self):
        prefs_dialog = PrefsDialog(self)
        if prefs_dialog.exec():
            LmConf.assign_profile()
            LmConf.save()
            LmConf.apply()
            set_application_style()
            self.reset_ui()


    ### Change the current profile in use
    def change_profile_button_click(self):
        r = LmConf.ask_profile()
        if r == 1:
            LmConf.assign_profile()
            self.reset_ui()
        elif r == 2:
            self.prefs_button_click()


    ### Click on email setup button
    def email_setup_button_click(self):
        email_setup_dialog = EmailSetupDialog(self)
        if email_setup_dialog.exec():
            LmConf.set_email_setup(email_setup_dialog.get_setup())
            LmConf.save()


    ### Click on set log level button
    def set_log_level_button_click(self):
        levels = ["0 - None", "1 - Infos", "2 - Transactions", "3 - Events"]
        level, ok = QtWidgets.QInputDialog.getItem(self, lx("Log level selection"),
                                                   lx("Please select a log level:"),
                                                   levels, LmConf.LogLevel, False)
        if ok:
            LmConf.set_log_level(int(level[0]))


    ### Click on call APIs button
    def call_api_button_click(self):
        dialog = CallApiDialog(self._api, self)
        dialog.exec()


    ### Click on generate API documentation button
    def get_doc_button_click(self):
        # Check Ctlr key to switch to filtering mode
        modifiers = QtGui.QGuiApplication.queryKeyboardModifiers()
        filter_values = modifiers == QtCore.Qt.KeyboardModifier.ControlModifier

        folder = QtWidgets.QFileDialog.getExistingDirectory(self, lx("Select Export Folder"))
        if len(folder):
            folder = QtCore.QDir.toNativeSeparators(folder)

            # Check Ctlr key again to possibly switch to filtering mode
            if not filter_values:
                modifiers = QtGui.QGuiApplication.queryKeyboardModifiers()
                filter_values = modifiers == QtCore.Qt.KeyboardModifier.ControlModifier

            self._task.start(lx("Generating API document files..."))
            errors = 0
            try:
                g = LmGenApiDocumentation.LmGenApiDoc(self, folder, filter_values)
                errors += g.gen_service_files()
                errors += g.gen_full_file()
                errors += g.gen_process_list_file()
            finally:
                self._task.end()

            if errors:
                self.display_error(mx("Some files ({}) couldn't be generated. Check the logs to get more information.",
                                      "docGenErr").format(errors))


    ### Click on Quit Application button
    def quit_button_click(self):
        self.close()
