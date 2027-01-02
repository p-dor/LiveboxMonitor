### Livebox Monitor Wifi Repeater info tab module ###

import datetime
import re

from enum import IntEnum

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmSwitch import LmSwitch
from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.app.LmThread import LmThread
from LiveboxMonitor.app.LmIcons import LmIcon
from LiveboxMonitor.app.LmTableWidget import LmTableWidget, NumericSortItem, CenteredIconsDelegate
from LiveboxMonitor.api.LmSession import LmSession
from LiveboxMonitor.api.LmApiRegistry import ApiRegistry
from LiveboxMonitor.dlg.LmScheduler import SchedulerDialog, Mode
from LiveboxMonitor.dlg.LmRebootHistory import RebootHistoryDialog
from LiveboxMonitor.dlg.LmCallApi import CallApiDialog
from LiveboxMonitor.tabs.LmInfoTab import InfoCol, StatsCol
from LiveboxMonitor.lang.LmLanguages import get_repeater_label as lx, get_repeater_message as mx
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Tab name
TAB_NAME = "repeaterTab"    # 'Key' dynamic property indicates the MAC addr

# Static Config
WIFI_REPEATER_5 = "WIFIREPARCFR"
WIFI_REPEATER_6 = "WIFI6REPSERCOMM"
WIFI_REPEATER_7 = "WIFI7REPSERCOMM"
WIFI_REPEATER_PRODUCT_CLASSES = [WIFI_REPEATER_5, WIFI_REPEATER_6, WIFI_REPEATER_7]
WIFI_REPEATER_MODEL_MAP = {WIFI_REPEATER_5: 5, WIFI_REPEATER_6: 6, WIFI_REPEATER_7: 7}
WIFI_REPEATER_DEFAULT_MODEL = 6
DEFAULT_REPEATER_NAME = "RW #"
DEVICES_UPDATE_DELAY = 200      # Delay to update the connected devices once for a series of changes, in ms
DEVICES_MIN_LINES = 3           # Minimum number of visible lines in the connected devices list

# Connected devices list columns
class RepDevCol(IntEnum):
    Key = 0     # Must be the same as DevCol.Key
    Name = 1
    IP = 2
    Interface = 3
    Wifi = 4

#  Wifi Repeater 5 Interfaces
NET_INTF_WR5 = [
    {"Key": "bridge",     "Name": "LAN",          "Type": "lan", "SwapStats": True},
    {"Key": "eth1_0",     "Name": "Ethernet 1",   "Type": "eth", "SwapStats": True},
    {"Key": "eth1_1",     "Name": "Ethernet 2",   "Type": "eth", "SwapStats": True},
    {"Key": "wl0",        "Name": "Wifi 2.4GHz",  "Type": "wif", "SwapStats": True},
    {"Key": "vap5g0priv", "Name": "Wifi 5GHz",    "Type": "wif", "SwapStats": True}
]

# Wifi Repeater 6 Interfaces
NET_INTF_WR6 = [
    {"Key": "bridge",     "Name": "LAN",          "Type": "lan", "SwapStats": True},
    {"Key": "eth0",       "Name": "Ethernet 1",   "Type": "eth", "SwapStats": True},
    {"Key": "eth1",       "Name": "Ethernet 2",   "Type": "eth", "SwapStats": True},
    {"Key": "vap2g0priv", "Name": "Wifi 2.4GHz",  "Type": "wif", "SwapStats": True},
    {"Key": "vap5g0priv", "Name": "Wifi 5GHz",    "Type": "wif", "SwapStats": True}
]

# Interface name mapping
INTF_NAME_MAP_WR = {"Eth0": "Eth1", "Eth1": "Eth2",
                    "Eth0-1": "Eth1", "Eth1-1": "Eth2",
                    "Eth1_0": "Eth1", "Eth1_1": "Eth2"}


# ################################ LmRepeater class ################################
class LmRepeater:

    ### Create Repeater tab
    def create_repeater_tab(self, repeater):
        repeater._tab = QtWidgets.QWidget(objectName=TAB_NAME)
        repeater._tab.setProperty("Key", repeater._key)

        # Statistics list
        stats_list = LmTableWidget(objectName="statsList")
        stats_list.set_columns({StatsCol.Key: ["Key", 0, None],
                                StatsCol.Name: [lx("Name"), 100, "stats_Name"],
                                StatsCol.Down: [lx("Rx"), 65, "stats_Rx"],
                                StatsCol.Up: [lx("Tx"), 65, "stats_Tx"],
                                StatsCol.DownRate: [lx("RxRate"), 65, "stats_RxRate"],
                                StatsCol.UpRate: [lx("TxRate"), 65, "stats_TxRate"]})
        stats_list.set_header_resize([StatsCol.Down, StatsCol.Up, StatsCol.DownRate, StatsCol.UpRate])
        stats_list.set_standard_setup(self, allow_sel=False, allow_sort=False)
        stats_list.setMinimumWidth(450)

        for i, s in enumerate(repeater._netIntf):
            stats_list.insertRow(i)
            stats_list.setItem(i, StatsCol.Key, QtWidgets.QTableWidgetItem(s["Key"]))
            stats_list.setItem(i, StatsCol.Name, QtWidgets.QTableWidgetItem(s["Name"]))
        stats_list_size = LmConfig.table_height(len(repeater._netIntf))
        stats_list.setMinimumHeight(stats_list_size)
        stats_list.setMaximumHeight(stats_list_size)

        repeater._stats_list = stats_list

        # 1st action buttons line
        buttons_set1 = QtWidgets.QHBoxLayout()
        buttons_set1.setSpacing(20)

        wifi_config_button = QtWidgets.QPushButton(lx("Wifi Configuration..."), objectName="wifiConfig")
        wifi_config_button.clicked.connect(repeater.wifi_config_button_click)
        buttons_set1.addWidget(wifi_config_button, 1)

        repeater._wifi_switch = LmSwitch(lx("ON"), lx("OFF"), objectName="wifiSwitch")
        repeater._wifi_switch._state_requested.connect(repeater.wifi_switch_click)
        buttons_set1.addWidget(repeater._wifi_switch)

        # 2nd action buttons line, if scheduler is supported
        if repeater.has_scheduler():
            buttons_set2 = QtWidgets.QHBoxLayout()
            buttons_set2.setSpacing(20)

            scheduler_config_button = QtWidgets.QPushButton(lx("Wifi Scheduler..."), objectName="schedulerConfig")
            scheduler_config_button.clicked.connect(repeater.scheduler_config_button_click)
            buttons_set2.addWidget(scheduler_config_button, 1)

            repeater._scheduler_switch = LmSwitch(lx("ON"), lx("OFF"), objectName="schedulerSwitch")
            repeater._scheduler_switch._state_requested.connect(repeater.scheduler_switch_click)
            buttons_set2.addWidget(repeater._scheduler_switch)

        # 3nd action buttons line
        buttons_set3 = QtWidgets.QHBoxLayout()
        buttons_set3.setSpacing(20)

        reboot_repeater_button = QtWidgets.QPushButton(lx("Reboot Repeater..."), objectName="rebootRepeater")
        reboot_repeater_button.clicked.connect(repeater.reboot_repeater_button_click)
        buttons_set3.addWidget(reboot_repeater_button)

        reset_repeater_button = QtWidgets.QPushButton(lx("Reset Repeater..."), objectName="resetRepeater")
        reset_repeater_button.clicked.connect(repeater.reset_repeater_button_click)
        buttons_set3.addWidget(reset_repeater_button)

        # 4nd action buttons line
        buttons_set4 = QtWidgets.QHBoxLayout()
        buttons_set4.setSpacing(20)

        wifi_analysis_button = QtWidgets.QPushButton(lx("Wifi Analysis..."), objectName="wifiAnalysis")
        wifi_analysis_button.clicked.connect(repeater.wifi_analysis_button_click)
        buttons_set4.addWidget(wifi_analysis_button)

        if repeater.has_reboot_history():
            reboot_history_button = QtWidgets.QPushButton(lx("Reboot History..."), objectName="rebootHistory")
            reboot_history_button.clicked.connect(repeater.reboot_history_button_click)
            buttons_set4.addWidget(reboot_history_button)

        # 5th action buttons line
        buttons_set5 = QtWidgets.QHBoxLayout()
        buttons_set5.setSpacing(20)

        call_api_button = QtWidgets.QPushButton(lx("Call APIs..."), objectName="callApis")
        call_api_button.clicked.connect(repeater.call_api_button_click)
        buttons_set5.addWidget(call_api_button)

        resign_button = QtWidgets.QPushButton(lx("Resign..."), objectName="resign")
        resign_button.clicked.connect(repeater.resign_button_click)
        buttons_set5.addWidget(resign_button)

        # Action buttons group box
        group_box = QtWidgets.QGroupBox(lx("Actions"), objectName="actionsGroup")
        group_box_layout = QtWidgets.QVBoxLayout()
        group_box_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        group_box_layout.setSpacing(20)
        group_box_layout.addLayout(buttons_set1, 0)
        if repeater.has_scheduler():
            group_box_layout.addLayout(buttons_set2, 0)
        group_box_layout.addLayout(buttons_set3, 0)
        group_box_layout.addLayout(buttons_set4, 0)
        group_box_layout.addLayout(buttons_set5, 0)
        group_box.setLayout(group_box_layout)

        # Connected devices list
        devices_list = LmTableWidget(objectName="devicesList")
        devices_list.set_columns({RepDevCol.Key: ["Key", 0, None],
                                  RepDevCol.Name: [lx("Connected Device"), 150, "devices_Name"],
                                  RepDevCol.IP: [lx("IP"), 125 if LmTheme.Modern else 105, "devices_IP"],
                                  RepDevCol.Interface: [lx("Interface"), 95, "devices_Interface"],
                                  RepDevCol.Wifi: [lx("Wifi"), 50, "devices_Wifi"]})
        devices_list.set_header_resize([RepDevCol.Name])
        devices_list.set_standard_setup(self)
        devices_list.setItemDelegate(CenteredIconsDelegate(self, [RepDevCol.Wifi]))
        devices_list.sortItems(RepDevCol.Name, QtCore.Qt.SortOrder.AscendingOrder)
        devices_list.setMinimumHeight(LmConfig.table_height(DEVICES_MIN_LINES))
        devices_list.doubleClicked.connect(repeater.device_double_click)
        repeater._devices_list = devices_list

        # Stats, actions & connected devices box
        left_box = QtWidgets.QVBoxLayout()
        left_box.setSpacing(20)
        left_box.addWidget(repeater._stats_list, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        left_box.addWidget(group_box, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        left_box.addWidget(repeater._devices_list, 1)

        # Attribute list
        alist = LmTableWidget(objectName="repeaterAList")
        alist.set_columns({InfoCol.Attribute: [lx("Attribute"), 200, "alist_Attribute"],
                           InfoCol.Value: [lx("Value"), 600, "alist_Value"]})
        alist.set_header_resize([InfoCol.Value])
        alist.set_standard_setup(self, allow_sel=False, allow_sort=False)
        repeater._alist = alist

        # Lists layout
        list_box = QtWidgets.QHBoxLayout()
        list_box.setSpacing(10)
        list_box.addLayout(left_box, 0)
        list_box.addWidget(repeater._alist, 1)

        # Button bar
        buttons_box = QtWidgets.QHBoxLayout()
        buttons_box.setSpacing(10)

        repeater_info_button = QtWidgets.QPushButton(lx("Repeater Infos"), objectName="repeaterInfo")
        repeater_info_button.clicked.connect(repeater.repeater_info_button_click)
        buttons_box.addWidget(repeater_info_button)

        wifi_info_button = QtWidgets.QPushButton(lx("Wifi Infos"), objectName="wifiInfo")
        wifi_info_button.clicked.connect(repeater.wifi_info_button_click)
        buttons_box.addWidget(wifi_info_button)

        lan_info_button = QtWidgets.QPushButton(lx("LAN Infos"), objectName="lanInfo")
        lan_info_button.clicked.connect(repeater.lan_info_button_click)
        buttons_box.addWidget(lan_info_button)

        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.Shape.VLine)
        separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        buttons_box.addWidget(separator)

        export_info_button = QtWidgets.QPushButton(lx("Export..."), objectName="exportInfo")
        export_info_button.clicked.connect(repeater.export_info_button_click)
        buttons_box.addWidget(export_info_button)

        # Layout
        vbox = QtWidgets.QVBoxLayout()
        vbox.setSpacing(10)
        vbox.addLayout(list_box, 0)
        vbox.addLayout(buttons_box, 1)
        repeater._tab.setLayout(vbox)

        LmConfig.set_tooltips(repeater._tab, "repeater")
        self._tab_widget.insertTab(repeater.tab_index_from_config(), repeater._tab, repeater._name)
        repeater.set_tab_icon()
        repeater.update_devices_list()


    ### Check if a device is automatically detected as a Wifi Repeater
    # PowerManagement:getElements() method returns a "REPEATER_DEVICES" entry that suggests that a generic way to
    # identify repeaters is to check the tags with the expression "ssw and (wifi or eth)"
    @staticmethod
    def is_detected_repeater(device):
        device_tags = set(device.get("Tags", "").split())
        return ("ssw" in device_tags) and (("wifi" in device_tags) or ("eth" in device_tags))


    ### Identify potential Wifi Repeater device & add it to the list
    # A device is a repeater if automatically detected or if declared as such in the configuration
    def identify_repeater(self, device):
        mac_addr = device.get("PhysAddress", "")
        if self.is_detected_repeater(device) or LmConf.is_declared_repeater(mac_addr):
            key = device.get("Key", "")

            # Check if not already there
            for r in self._repeaters:
                if r._key == key:
                    return None

            index = len(self._repeaters)

            # Assign name by key or mac addr
            name = LmConf.MacAddrTable.get(key)
            if not name:
                name = LmConf.MacAddrTable.get(mac_addr)
            if not name:
                name = f"{DEFAULT_REPEATER_NAME}{index + 1}"

            # Determine model
            model_name = None
            ssw = device.get("SSW")

            if isinstance(ssw, dict):
                model_name = ssw.get("ModelName")
            if model_name is None:
                model_name = device.get("ProductClass", "")     # In some cases the model name is indicated in product class
            try:
                model = WIFI_REPEATER_MODEL_MAP[model_name]
            except KeyError:
                model = WIFI_REPEATER_DEFAULT_MODEL

            # Wifi7 repeaters not supported for now - requires support of prplOS devices
            if model >= 7:
                return None

            ip_struct = LmTools.determine_ip(device)
            ip_address = ip_struct.get("Address") if ip_struct else None

            active = device.get("Active", False)

            repeater = LmRepHandler(self, index, key, mac_addr, name, model, model_name, ip_address, active)
            self._repeaters.append(repeater)

            return repeater

        return None


    ### Add and setup a potential new Wifi Repeater device
    def add_potential_repeater(self, device):
        repeater = self.identify_repeater(device)
        if repeater:
            self.create_repeater_tab(repeater)
            repeater.signin()


    ### Find a repeater in the list from device key
    def find_repeater(self, device_key):
        return next((r for r in self._repeaters if r._key == device_key), None)


    ### Remove a potential Wifi Repeater device - not really remove, rather desactivate
    def remove_potential_repeater(self, device_key):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.process_active_event(False)


    ### Init repeater tabs & sessions
    def init_repeaters(self):
        for r in self._repeaters:
            self.create_repeater_tab(r)

        # Update the connected devices once for a series of changes, all device changes being reflected in the device list
        self._repeater_devices_timer = QtCore.QTimer(self)
        self._repeater_devices_timer.setSingleShot(True)
        self._repeater_devices_timer.setInterval(DEVICES_UPDATE_DELAY)
        self._repeater_devices_timer.timeout.connect(self.update_repeater_devices)
        model = self._device_list.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.dataChanged, model.modelReset):
            signal.connect(lambda *_: self.repeater_devices_changed())

        self.signin_repeaters()


    ### Something changed in the device list, update the connected devices soon
    # Must do nothing once the application is closing, as the device list still sends signals while the window is being destroyed
    def repeater_devices_changed(self):
        if self._app_ready and not self._repeater_devices_timer.isActive():
            self._repeater_devices_timer.start()


    ### Update the connected devices of all repeaters
    def update_repeater_devices(self):
        # Wait if the device list is being changed
        if not self._device_list.isSortingEnabled():
            self.repeater_devices_changed()
            return

        for r in self._repeaters:
            r.update_devices_list()


    ### Sign in to all repeaters
    def signin_repeaters(self):
        self._task.start(lx("Signing in to repeaters..."))
        try:
            for r in self._repeaters:
                r.signin()
        finally:
            self._task.end()


    ### Sign out for all repeaters
    def signout_repeaters(self):
        for r in self._repeaters:
            r.signout()


    ### React to device a name update
    def repeater_update_device_name(self, device_key):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.process_update_device_name()


    ### Click on a repeater tab
    def repeater_tab_click(self, device_key):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.load_wifi_switches()


    ### React to device updated event
    def repeater_device_updated_event(self, device_key, event):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.process_device_updated_event(event)


    ### React to active status change event
    def repeater_active_event(self, device_key, is_active):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.process_active_event(is_active)


    ### React to IP Address change event
    def repeater_ip_address_event(self, device_key, ipv4):
        repeater = self.find_repeater(device_key)
        if repeater:
            repeater.process_ip_address_event(ipv4)


    ### Get Repeaters Wifi statuses (used by ActionsTab)
    def get_repeaters_wifi_status(self):
        return [r.get_wifi_status() for r in self._repeaters]


    ### Init the Repeater stats collector thread
    def init_repeater_stats_loop(self):
        self._repeater_stats_loop = None


    ### Start the Repeater stats collector thread
    def start_repeater_stats_loop(self):
        self._repeater_stats_loop = RepeaterStatsThread(self._repeaters)
        self._repeater_stats_loop.connect_processor(self.process_repeater_stats)


    ### Suspend the Repeater stats collector thread
    def suspend_repeater_stats_loop(self):
        if self._repeater_stats_loop:
            self._repeater_stats_loop.stop()


    ### Resume the Repeater stats collector thread
    def resume_repeater_stats_loop(self):
        if self._repeater_stats_loop:
            self._repeater_stats_loop._resume.emit()
        else:
            self.start_repeater_stats_loop()


    ### Stop the Repeater stats collector thread
    def stop_repeater_stats_loop(self):
        if self._repeater_stats_loop:
            self._repeater_stats_loop.quit()
            self._repeater_stats_loop = None


    ### Process a new Repeater stats
    def process_repeater_stats(self, stats):
        # Get stats data
        r = stats["Repeater"]
        key = stats["Key"]
        timestamp = stats["Timestamp"]
        down_bytes = stats["RxBytes"]
        up_bytes = stats["TxBytes"]
        down_errors = stats["RxErrors"]
        up_errors = stats["TxErrors"]
        down_rate_bytes = 0
        up_rate_bytes = 0
        down_delta_errors = 0
        up_delta_errors = 0

        # Try to find a previously received statistic record
        prev_stats = r._stats_map.get(key)
        if prev_stats:
            prev_timestamp = prev_stats["Timestamp"]
            prev_down_bytes = prev_stats["RxBytes"]
            prev_up_bytes = prev_stats["TxBytes"]
            elapsed = int((timestamp - prev_timestamp).total_seconds())
            if elapsed > 0:
                if down_bytes > prev_down_bytes:
                    down_rate_bytes = int((down_bytes - prev_down_bytes) / elapsed)
                if up_bytes > prev_up_bytes:
                    up_rate_bytes = int((up_bytes - prev_up_bytes) / elapsed)
            down_delta_errors = down_errors - prev_stats["RxErrors"]
            up_delta_errors = up_errors - prev_stats["TxErrors"]

        # Remember current stats
        r._stats_map[key] = stats

        # Update UI
        list_line = r.find_stats_line(key)
        if list_line >= 0:
            down = QtWidgets.QTableWidgetItem(LmTools.fmt_bytes(down_bytes))
            down.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
            if down_errors:
                down.setForeground(LmTheme.color("error"))
            r._stats_list.setItem(list_line, StatsCol.Down, down)

            up = QtWidgets.QTableWidgetItem(LmTools.fmt_bytes(up_bytes))
            up.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
            if up_errors:
                up.setForeground(LmTheme.color("error"))
            r._stats_list.setItem(list_line, StatsCol.Up, up)

            if down_rate_bytes:
                down_rate = QtWidgets.QTableWidgetItem(LmTools.fmt_rate(down_rate_bytes, LmConf.RateInBits))
                if down_delta_errors:
                    down_rate.setForeground(LmTheme.color("error"))
                down_rate.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
            else:
                down_rate = QtWidgets.QTableWidgetItem("")
            r._stats_list.setItem(list_line, StatsCol.DownRate, down_rate)

            if up_rate_bytes:
                up_rate = QtWidgets.QTableWidgetItem(LmTools.fmt_rate(up_rate_bytes, LmConf.RateInBits))
                if up_delta_errors:
                    up_rate.setForeground(LmTheme.color("error"))
                up_rate.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
            else:
                up_rate = QtWidgets.QTableWidgetItem("")
            r._stats_list.setItem(list_line, StatsCol.UpRate, up_rate)

        # Load Wifi switches if a new session has been opened while the tab is displayed
        if r._new_session and (self._tab_widget.currentWidget() is r._tab):
            r.load_wifi_switches()



# ################################ LmRepHandler class ################################
class LmRepHandler:

    ### Init handler
    def __init__(self, app, index, key, mac_addr, name, model, model_name, ip_address, active):
        self._app = app
        self._key = key
        self._mac_addr = mac_addr
        self._name = name
        self._model = model
        self._model_name = model_name
        self._ip_addr = ip_address
        self._active = active
        self._api = None
        self._signed = False
        self._tab = None
        self._index = index
        self._stats_list = None
        self._stats_map = {}
        self._alist = None
        self._devices_list = None
        self._wifi_switch = None
        self._scheduler_switch = None
        self._wifi_switches_loading = False
        self._new_session = False       # Session opened since last load of Wifi switches
        self.set_net_intf()


    ### Set Net Interfaces according to Repeater model
    def set_net_intf(self):
        if self._model == 5:
            self._netIntf = NET_INTF_WR5
        elif self._model == 6:
            self._netIntf = NET_INTF_WR6
        else:
            self._netIntf = []


    ### Sign in to repeater
    def signin(self, force=False, silent=False):
        if (not force) and (not self.is_active()):
            return

        self.signout()

        user, password = LmConf.get_repeater_user_password(self._mac_addr)

        while True:
            session = LmSession(f"http://{self._ip_addr}/", self._name)
            try:
                # Need to ignore cookie as sessions opened with >1h cookie generate errors
                r = session.signin(user, password, True)
            except Exception as e:
                LmTools.error(str(e))
                r = -1
            if r > 0:
                self._signed = True
                break

            if r < 0:
                if not silent:
                    self._app.display_error(mx("Cannot connect to repeater {} ({}).", "cnxErr").format(self._name, self._ip_addr))
                session = None
                self._signed = False
                break

            if silent:
                ok = False
            else:
                self._app._task.suspend()
                password, ok = QtWidgets.QInputDialog.getText(self._app, lx("Wrong repeater password"),
                                                              lx("Please enter password for repeater {0} ({1}):").format(self._name, self._ip_addr),
                                                              QtWidgets.QLineEdit.EchoMode.Password,
                                                              text=password)
                self._app._task.resume()
            if ok:
                # Remove unwanted characters from password (can be set via Paste action)
                password = re.sub("[\n\t]", "", password)
                LmConf.set_repeater_password(self._mac_addr, password)
            else:
                session = None
                self._signed = False
                break

        self._api = ApiRegistry(session, is_repeater=True) if session else None
        if self._api:
            self._api._info.set_mac(self._mac_addr)
            self._api._info.set_model(self._model)
            self._api._info.set_model_name(self._model_name)
            self._api._intf.set_list(self._netIntf)
            self._new_session = True    # Can be called from a thread, so Wifi switches cannot be loaded here
        self.set_tab_icon()


    ### Check if signed to repeater
    def is_signed(self):
        return self._signed


    ### Sign out from repeater
    def signout(self):
        if self.is_signed():
            self._signed = False
            if self._api:
                self._api.close()
                self._api = None
            self.set_tab_icon()


    ### Check if active
    def is_active(self):
        return (self._ip_addr is not None) and self._active


    ### Get tab index from configuration at creation time
    def tab_index_from_config(self):
        # If no config, append
        n = self._app._tab_widget.count()
        if LmConf.Tabs is None:
            return n

        # If not in config, append
        entry_name = f"{TAB_NAME}_{self._key}"
        try:
            i = LmConf.Tabs.index(entry_name)
        except ValueError:
            return n

        # Try to find the tab immediately on the left
        for j in range(i - 1, -1, -1):
            t = LmConf.Tabs[j]
            if t.startswith(f"{TAB_NAME}_"):
                k = t[len(TAB_NAME) + 1:]
                t = TAB_NAME
            else:
                k = None

            left_tab_index = self._app.get_tab_index(t, k)
            if left_tab_index != -1:
                return left_tab_index + 1

        # No left tab found, must be the first
        return 0


    ### Get tab index
    def tab_index(self):
        if self._tab:
            return self._app._tab_widget.indexOf(self._tab)
        return -1


    ### Set tab icon according to connection status
    def set_tab_icon(self):
        if self._tab:
            if self.is_signed():
                self._app._tab_widget.setTabIcon(self.tab_index(), QtGui.QIcon(LmIcon.ActivePixmap))
            elif self.is_active():
                self._app._tab_widget.setTabIcon(self.tab_index(), QtGui.QIcon(LmIcon.DenyPixmap))
            else:
                self._app._tab_widget.setTabIcon(self.tab_index(), QtGui.QIcon(LmIcon.InactivePixmap))


    ### Check if has Wifi scheduler feature
    def has_scheduler(self):
        return self._model >= 6     # Scheduler available only starting WR6


    ### Check if has reboot history feature
    def has_reboot_history(self):
        return self._model >= 6     # Reboot history available only starting WR6


    ### Find Repeater stats line from stat key
    def find_stats_line(self, stats_key):
        if self._stats_list and stats_key:
            for i in range(self._stats_list.rowCount()):
                if self._stats_list.item(i, StatsCol.Key).text() == stats_key:
                    return i
        return -1


    ### Update the list of connected devices from the device list
    # Lines are updated in place to keep the selection, and not to lose a double click in progress
    def update_devices_list(self):
        table = self._devices_list
        if table is None:
            return

        devices = self._app.get_connected_devices(self._key)
        keys = {d["Key"] for d in devices}

        # Prevent device lines to change due to sorting
        table.setSortingEnabled(False)

        # Remove devices no longer connected
        for i in reversed(range(table.rowCount())):
            if table.item(i, RepDevCol.Key).text() not in keys:
                table.removeRow(i)

        # Add or update the others
        for d in devices:
            line = self._app.find_device_line(table, d["Key"])
            if line < 0:
                line = table.rowCount()
                table.insertRow(line)
                table.setItem(line, RepDevCol.Key, QtWidgets.QTableWidgetItem(d["Key"]))

            # Copy the items to get the same look as in the device list
            name, ip, wifi = d["NameItem"], d["IPItem"], d["WifiItem"]
            table.setItem(line, RepDevCol.Name, QtWidgets.QTableWidgetItem(name) if name else None)
            table.setItem(line, RepDevCol.IP, NumericSortItem(ip) if ip else None)
            table.setItem(line, RepDevCol.Interface, QtWidgets.QTableWidgetItem(d["Interface"]))
            table.setItem(line, RepDevCol.Wifi, NumericSortItem(wifi) if wifi else None)

        # Restore sorting
        table.setSortingEnabled(True)


    ### Double click on a connected device - open its information
    def device_double_click(self, index):
        device_key = self._devices_list.item(index.row(), RepDevCol.Key).text()
        line = self._app.find_device_line(self._app._info_dlist, device_key)
        if line >= 0:
            self._app._info_dlist.selectRow(line)
            self._app.switch_to_device_infos_tab()


    ### Process an update of the device name
    def process_update_device_name(self):
        new_name = LmConf.MacAddrTable.get(self._key, None)
        if new_name is None:
            new_name = DEFAULT_REPEATER_NAME + str(self._index + 1)
        self._name = new_name
        self._app._tab_widget.setTabText(self.tab_index(), self._name)


    ### Process a device updated event
    def process_device_updated_event(self, event):
        ipv4_struct = LmTools.determine_ip(event)
        ipv4 = ipv4_struct.get("Address") if ipv4_struct else None
        if self._ip_addr != ipv4:
            self.process_ip_address_event(ipv4)

        self.process_active_event(event.get("Active", False))


    ### Process an active status change event
    def process_active_event(self, is_active):
        if self._active != is_active:
            if is_active:
                self._active = True
                self.signin()
            else:
                self._active = False
                self._signed = False
                self._api = None
                self.set_tab_icon()
                self.load_wifi_switches()


    ### Process a IP Address change event
    def process_ip_address_event(self, ipv4):
        self._signed = False
        self._api = None
        self._ip_addr = ipv4
        self.set_tab_icon()
        self.load_wifi_switches()
        self.signin()


    ### Click on Repeater infos button
    def repeater_info_button_click(self):
        if self.is_signed():
            self._app._task.start(lx("Getting repeater information..."))
            try:
                self._alist.clearContents()
                self._alist.setRowCount(0)
                self.load_repeater_info()
            finally:
                self._app._task.end()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Wifi infos button
    def wifi_info_button_click(self):
        if self.is_signed():
            self._app._task.start(lx("Getting Wifi information..."))
            try:
                self._alist.clearContents()
                self._alist.setRowCount(0)
                self.load_wifi_info()
            finally:
                self._app._task.end()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on LAN infos button
    def lan_info_button_click(self):
        if self.is_signed():
            self._app._task.start(lx("Getting LAN information..."))
            try:
                self._alist.clearContents()
                self._alist.setRowCount(0)
                self.load_lan_info()
            finally:
                self._app._task.end()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Export infos button
    def export_info_button_click(self):
        if self.is_signed():
            file_name = QtWidgets.QFileDialog.getSaveFileName(self._app, lx("Save File"), lx("{} Infos.txt").format(self._name), "*.txt")[0]
            if not file_name:
                return

            try:
                self._app._export_file = open(file_name, "w")
            except Exception as e:
                LmTools.error(str(e))
                self._app.display_error(mx("Cannot create the file.", "createFileErr"))
                return

            self._app._task.start(lx("Exporting all information..."))
            try:
                i = 0
                i = self.load_repeater_info(i)
                i = self.load_wifi_info(i)
                i = self.load_lan_info(i)
            finally:
                self._app._task.end()

                try:
                    self._app._export_file.close()
                except Exception as e:
                    LmTools.error(str(e))
                    self._app.display_error(mx("Cannot save the file.", "saveFileErr"))

                self._app._export_file = None
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Load the real states of the Wifi switches, potentially with the state expected for one of them after a change
    def load_wifi_switches(self, changed_switch=None, expected=None):
        if self._wifi_switches_loading or (self._wifi_switch is None):      # Avoid reentrency during tab drag&drop
            return

        switches = [s for s in (self._wifi_switch, self._scheduler_switch) if s is not None]
        if not self.is_signed():
            for s in switches:
                s.set_state(None)
            return

        self._new_session = False
        self._wifi_switches_loading = True
        self._app._task.start(lx("Getting Wifi Status..."))
        try:
            wifi_api = self._api._wifi
            reachable = True
            switches.sort(key=lambda s: s is not changed_switch)        # Changed one first
            for s in switches:
                if reachable:
                    reachable = s.load_state(wifi_api.get_enable if s is self._wifi_switch else wifi_api.get_scheduler_enable,
                                             expected if s is changed_switch else None)
                else:   # Repeater most likely unreachable, don't wait for a timeout for each switch
                    s.set_state(None)
        finally:
            self._app._task.end()
            self._wifi_switches_loading = False


    ### Click on Wifi config button
    def wifi_config_button_click(self):
        if self.is_signed():
            self._app.configure_wifi(self._api._wifi, lambda expected: self.load_wifi_switches(self._wifi_switch, expected), repeater=True)
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Wifi analysis button
    def wifi_analysis_button_click(self):
        if self.is_signed():
            selection = self._app.analyse_wifi(self)
            if selection:
                self._app.configure_wifi(self._api._wifi, lambda expected: self.load_wifi_switches(self._wifi_switch, expected),
                                         repeater=True, selection=selection)
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Wifi switch
    def wifi_switch_click(self, enable):
        if self.is_signed():
            if enable:
                self.set_wifi_switch(self._wifi_switch, True, self._api._wifi.set_enable,
                                     lx("Activating Repeater Wifi..."))
            else:
                self.set_wifi_switch(self._wifi_switch, False, self._api._wifi.set_enable,
                                     lx("Deactivating Repeater Wifi..."))
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Wifi Scheduler switch
    def scheduler_switch_click(self, enable):
        if self.is_signed():
            if enable:
                self.set_wifi_switch(self._scheduler_switch, True, self._api._wifi.set_scheduler_enable,
                                     lx("Activating Repeater Scheduler..."))
            else:
                self.set_wifi_switch(self._scheduler_switch, False, self._api._wifi.set_scheduler_enable,
                                     lx("Deactivating Repeater Scheduler..."))
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Apply the state requested by a Wifi switch
    def set_wifi_switch(self, switch, enable, set_function, task):
        expected = None
        self._app._task.start(task)
        try:
            set_function(enable)
            expected = enable
        except Exception as e:
            self._app.display_error(str(e))
        finally:
            self._app._task.end()
        self.load_wifi_switches(switch, expected)


    ### Click on Wifi scheduler config button
    def scheduler_config_button_click(self):
        if self.is_signed():
            self._app._task.start(lx("Getting Repeater Scheduler Configuration..."))
            try:
                schedule = self._api._wifi.get_schedule()
            except Exception as e:
                self._app.display_error(str(e))
                schedule = None
            finally:
                self._app._task.end()
            scheduler_dialog = SchedulerDialog(self._app, Mode.Repeater, schedule)
            if scheduler_dialog.exec():
                self._app._task.start(lx("Setting Repeater Scheduler Configuration..."))
                try:
                    schedule = scheduler_dialog.get_schedule()

                    # Sync all repeater's schedules if asked
                    if scheduler_dialog.get_sync_repeaters_option():
                        for r in self._app._repeaters:
                            try:
                                if r.is_signed() and r.has_scheduler():
                                    r._api._wifi.set_schedule(schedule)
                            except Exception as e:
                                self._app.display_error(str(e))
                    else:
                        # Otherwise apply to current repeater only
                        self._api._wifi.set_schedule(schedule)
                except Exception as e:
                    self._app.display_error(str(e))
                finally:
                    self._app._task.end()
                self.load_wifi_switches()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Reboot Repeater button
    def reboot_repeater_button_click(self):
        if self.is_signed():
            if self._app.ask_question(mx("Are you sure you want to reboot the Repeater?", "reboot")):
                self._app._task.start(lx("Rebooting Repeater..."))
                try:
                    self._api._reboot.reboot_device(reason="WebUI reboot")
                except Exception as e:
                    self._app.display_error(str(e))
                else:
                    self._app.display_status(mx("Repeater is now restarting.", "rebooting"))
                finally:
                    self._app._task.end()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Reset Repeater button
    def reset_repeater_button_click(self):
        if self.is_signed():
            if self._app.ask_question(mx("Are you sure you want to reset the Repeater?", "reset")):
                self._app._task.start(lx("Resetting Repeater..."))
                try:
                    self._api._reboot.factory_reset(reason="WebUI reset")
                except Exception as e:
                    self._app.display_error(str(e))
                else:
                    self._app.display_status(mx("The repeater is being reset.", "resetting"))
                finally:
                    self._app._task.end()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Reboot History button
    def reboot_history_button_click(self):
        if self.is_signed():
            self._app._task.start(lx("Getting Reboot History..."))
            try:
                d = self._api._reboot.get_history()
            except Exception as e:
                self._app.display_error(str(e))
                return
            finally:
                self._app._task.end()

            history_dialog = RebootHistoryDialog("Repeater", self._app)
            history_dialog.load_history(d)
            history_dialog.exec()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on call APIs button
    def call_api_button_click(self):
        if self.is_signed():
            dialog = CallApiDialog(self._api, self._app)
            dialog.exec()
        else:
            self._app.display_error(mx("Not signed to repeater.", "noSign"))


    ### Click on Resign button
    def resign_button_click(self):
        do_it = False
        force_it = False
        if self.is_active():
            do_it = self._app.ask_question(mx("Are you sure you want to resign to the Repeater?", "resign"))
        else:
            do_it = self._app.ask_question(mx("Repeater is inactive. Do you want to force signin?", "forceResign"))
            force_it = True
        if do_it:
            self._app._task.start(lx("Signing in to repeater..."))
            try:
                self.signin(force_it)
            finally:
                self._app._task.end()

            # Sometimes the active event isn't raised
            if self.is_signed():
                self._active = True


    ### Add a title line in an info attribute/value list
    def add_title_line(self, line, title):
        return self._app.add_title_line(self._alist, line, title)


    ### Add a line in an info attribute/value list
    def add_info_line(self, line, attribute, value, qualifier=LmQtTools.ValQual.Default):
        return self._app.add_info_line(self._alist, line, attribute, value, qualifier)


    ### Load Repeater infos
    def load_repeater_info(self, index=0):
        i = self.add_title_line(index, lx("Repeater Information"))

        try:
            d = self._api._info.get_device_info()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("Repeater Infos"), "DeviceInfo:get query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("Model Name"), d.get("ModelName"))
            i = self.add_info_line(i, lx("Repeater Up Time"), LmTools.fmt_time(d.get("UpTime")))
            i = self.add_info_line(i, lx("Serial Number"), d.get("SerialNumber"))
            i = self.add_info_line(i, lx("Hardware Version"), d.get("HardwareVersion"))
            i = self.add_info_line(i, lx("Software Version"), d.get("SoftwareVersion"))
            i = self.add_info_line(i, lx("Orange Firmware Version"), d.get("AdditionalSoftwareVersion"))
            i = self.add_info_line(i, lx("Country"), LmTools.fmt_str_upper(d.get("Country")))

        try:
            d = self._api._reboot.get_info()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("Repeater Infos"), "NMC.Reboot:get query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("Total Number Of Reboots"), LmTools.fmt_int(d.get("BootCounter")))

        try:
            d = self._api._info.get_time()
        except Exception as e:
            i = self.add_info_line(i, lx("Time"), "Time:getTime query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("Time"), d.get("time"))

        # Unfortunately DeviceInfo.MemoryStatus:get service access is denied.

        return i


    ### Load Wifi infos
    def load_wifi_info(self, index=0):
        i = self.add_title_line(index, lx("Wifi Information"))

        try:
            d = self._api._wifi.get_status()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("Wifi"), "NMC.Wifi:get query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("Enabled"), LmTools.fmt_bool(d.get("Enable")))
            i = self.add_info_line(i, lx("Active"), LmTools.fmt_bool(d.get("Status")))
            i = self.add_info_line(i, lx("Mode"), d.get("EnableTarget"))
            i = self.add_info_line(i, lx("WPS Mode"), d.get("WPSMode"))
            i = self.add_info_line(i, lx("Link Type"), d.get("CurrentBackhaul"))
            i = self.add_info_line(i, lx("Read Only"), LmTools.fmt_bool(d.get("ReadOnlyStatus")))
            i = self.add_info_line(i, lx("Pairing Status"), d.get("PairingStatus"))
            i = self.add_info_line(i, lx("PIN Code"), d.get("PINCode"))

        if self._api._wifi.has_scheduler():
            try:
                d = self._api._wifi.get_scheduler_enable()
            except Exception as e:
                LmTools.error(str(e))
                i = self.add_info_line(i, lx("Scheduler Enabled"), "Scheduler:getCompleteSchedules query error", LmQtTools.ValQual.Error)
            else:
                 i = self.add_info_line(i, lx("Scheduler Enabled"), LmTools.fmt_bool(d))


        try:
            b, w, d = self._api._intf.get_wifi_mibs()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("Wifi"), "NeMo.Intf.lan:getMIBs query error", LmQtTools.ValQual.Error)
        else:
            for s in self._netIntf:
                if s["Type"] != "wif":
                    continue
                i = self.add_title_line(i, s["Name"])

                # Get Wifi interface key in wlanradio list
                intf_key = None
                base = b.get(s["Key"])
                if base is not None:
                    i = self.add_info_line(i, lx("Enabled"), LmTools.fmt_bool(base.get("Enable")))
                    i = self.add_info_line(i, lx("Active"), LmTools.fmt_bool(base.get("Status")))
                    low_level_intf = base.get("LLIntf")
                    if low_level_intf is not None:
                        intf_key = next(iter(low_level_intf))

                q = w.get(intf_key) if intf_key is not None else None
                r = d.get(s["Key"])
                if (q is None) or (r is None):
                    continue

                i = self.add_info_line(i, lx("Radio Status"), q.get("RadioStatus"))
                i = self.add_info_line(i, lx("VAP Status"), r.get("VAPStatus"))
                i = self.add_info_line(i, lx("Vendor Name"), LmTools.fmt_str_upper(q.get("VendorName")))
                i = self.add_info_line(i, lx("MAC Address"), LmTools.fmt_str_upper(r.get("MACAddress")))
                i = self.add_info_line(i, lx("SSID"), r.get("SSID"))
                i = self.add_info_line(i, lx("SSID Advertisement"), LmTools.fmt_bool(r.get("SSIDAdvertisementEnabled")))

                t = r.get("Security")
                if t is not None:
                    i = self.add_info_line(i, lx("Security Mode"), t.get("ModeEnabled"))
                    i = self.add_info_line(i, lx("WEP Key"), t.get("WEPKey"))
                    i = self.add_info_line(i, lx("PreShared Key"), t.get("PreSharedKey"))
                    i = self.add_info_line(i, lx("Key Pass Phrase"), t.get("KeyPassPhrase"))

                t = r.get("WPS")
                if t is not None:
                    i = self.add_info_line(i, lx("WPS Enabled"), LmTools.fmt_bool(t.get("Enable")))
                    i = self.add_info_line(i, lx("WPS Methods"), t.get("ConfigMethodsEnabled"))
                    i = self.add_info_line(i, lx("WPS Self PIN"), t.get("SelfPIN"))
                    i = self.add_info_line(i, lx("WPS Pairing In Progress"), LmTools.fmt_bool(t.get("PairingInProgress")))

                t = r.get("MACFiltering")
                if t is not None:
                    i = self.add_info_line(i, lx("MAC Filtering"), t.get("Mode"))

                i = self.add_info_line(i, lx("Max Bitrate"), LmTools.fmt_int(q.get("MaxBitRate")))
                i = self.add_info_line(i, lx("AP Mode"), LmTools.fmt_bool(q.get("AP_Mode")))
                i = self.add_info_line(i, lx("STA Mode"), LmTools.fmt_bool(q.get("STA_Mode")))
                i = self.add_info_line(i, lx("WDS Mode"), LmTools.fmt_bool(q.get("WDS_Mode")))
                i = self.add_info_line(i, lx("WET Mode"), LmTools.fmt_bool(q.get("WET_Mode")))
                i = self.add_info_line(i, lx("Frequency Band"), q.get("OperatingFrequencyBand"))
                i = self.add_info_line(i, lx("Channel Bandwidth"), q.get("CurrentOperatingChannelBandwidth"))
                i = self.add_info_line(i, lx("Standard"), q.get("OperatingStandards"))
                i = self.add_info_line(i, lx("Channel"), LmTools.fmt_int(q.get("Channel")))
                i = self.add_info_line(i, lx("Auto Channel Supported"), LmTools.fmt_bool(q.get("AutoChannelSupported")))
                i = self.add_info_line(i, lx("Auto Channel Enabled"), LmTools.fmt_bool(q.get("AutoChannelEnable")))
                i = self.add_info_line(i, lx("Channel Change Reason"), q.get("ChannelChangeReason"))
                i = self.add_info_line(i, lx("Max Associated Devices"), LmTools.fmt_int(q.get("MaxAssociatedDevices")))
                i = self.add_info_line(i, lx("Active Associated Devices"), LmTools.fmt_int(q.get("ActiveAssociatedDevices")))
                i = self.add_info_line(i, lx("Noise"), LmTools.fmt_int(q.get("Noise")))
                i = self.add_info_line(i, lx("Antenna Defect"), LmTools.fmt_bool(q.get("AntennaDefect")))

        return i


    ### Load LAN infos
    def load_lan_info(self, index=0):
        i = self.add_title_line(index, lx("LAN Information"))

        try:
            d = self._api._info.get_wan_status()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("LAN Infos"), "NMC:getWANStatus query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("MAC Address"), LmTools.fmt_str_upper(d.get("MACAddress")))
            i = self.add_info_line(i, lx("Link Status"), LmTools.fmt_str_capitalize(d.get("LinkState")))
            i = self.add_info_line(i, lx("Link Type"), LmTools.fmt_str_upper(d.get("LinkType")))
            i = self.add_info_line(i, lx("Protocol"), LmTools.fmt_str_upper(d.get("Protocol")))
            i = self.add_info_line(i, lx("Connection Status"), d.get("ConnectionState"))
            i = self.add_info_line(i, lx("Last Connection Error"), d.get("LastConnectionError"))
            i = self.add_info_line(i, lx("IP Address"), d.get("IPAddress"))
            i = self.add_info_line(i, lx("Remote Gateway"), d.get("RemoteGateway"))
            i = self.add_info_line(i, lx("DNS Servers"), d.get("DNSServers"))
            i = self.add_info_line(i, lx("IPv6 Address"), d.get("IPv6Address"))

        try:
            d = self._api._info.get_mtu()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("MTU"), "NeMo.Intf.data:getFirstParameter query error", LmQtTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("MTU"), LmTools.fmt_int(d))

        i = self.add_title_line(i, lx("Link to the Livebox"))

        try:
            d = self._api._info.get_uplink_info()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("Livebox link Infos"), "UplinkMonitor.DefaultGateway:get query error", LmTools.ValQual.Error)
        else:
            i = self.add_info_line(i, lx("IP Address"), d.get("IPv4Address"))
            i = self.add_info_line(i, lx("MAC Address"), LmTools.fmt_str_upper(d.get("MACAddress")))
            i = self.add_info_line(i, lx("Interface"), LmTools.fmt_str_capitalize(d.get("NeMoIntfName")))

        try:
            b, d = self._api._intf.get_eth_mibs()
        except Exception as e:
            LmTools.error(str(e))
            i = self.add_info_line(i, lx("LAN"), "NeMo.Intf.lan:getMIBs query error", LmTools.ValQual.Error)
        else:
            for s in self._netIntf:
                if s["Type"] != "eth":
                    continue
                i = self.add_title_line(i, s["Name"])

                q = b.get(s["Key"])
                r = d.get(s["Key"])
                if (q is None) or (r is None):
                    continue

                i = self.add_info_line(i, lx("Enabled"), LmTools.fmt_bool(q.get("Enable")))
                i = self.add_info_line(i, lx("Active"), LmTools.fmt_bool(q.get("Status")))
                i = self.add_info_line(i, lx("Current Bit Rate"), LmTools.fmt_int(r.get("CurrentBitRate")))
                i = self.add_info_line(i, lx("Max Bit Rate Supported"), LmTools.fmt_int(r.get("MaxBitRateSupported")))
                i = self.add_info_line(i, lx("Current Duplex Mode"), r.get("CurrentDuplexMode"))
                i = self.add_info_line(i, lx("Power Saving Supported"), LmTools.fmt_bool(q.get("PowerSavingSupported")))
                i = self.add_info_line(i, lx("Power Saving Enabled"), LmTools.fmt_bool(q.get("PowerSavingEnabled")))

        return i


    ### Get Wifi statuses (used by ActionsTab)
    def get_wifi_status(self):
        api = self._api
        if api is None:     # No session, e.g. inactive or not signed, interfaces are still needed to build the status
            api = ApiRegistry(None, is_repeater=True)
            api._intf.set_list(self._netIntf)
        return api._wifi.get_global_wifi_status(self._name, self.is_active(), self.is_signed())



# ############# Repeaters global stats collector thread #############
class RepeaterStatsThread(LmThread):
    _stats_received = QtCore.pyqtSignal(dict)
    _resume = QtCore.pyqtSignal()

    def __init__(self, repeaters):
        super().__init__(None, LmConf.StatsFrequency)
        self._repeaters = repeaters


    def connect_processor(self, processor):
        self._stats_received.connect(processor)


    def task(self):
        for r in self._repeaters:
            if r.is_signed():
                for s in r._netIntf:
                    if r._api is not None:
                        try:
                            d = r._api._stats.get_intf(s["Key"])
                        except Exception as e:
                            LmTools.error(str(e))
                            # If session has timed out on Repeater side, resign
                            r.signin(silent=True)
                        else:
                            if isinstance(d, dict):
                                e = {"Repeater": r,
                                     "Key": s["Key"],
                                     "Timestamp": datetime.datetime.now()}
                                if s["SwapStats"]:
                                    e["RxBytes"] = d.get("TxBytes", 0)
                                    e["TxBytes"] = d.get("RxBytes", 0)
                                    e["RxErrors"] = d.get("TxErrors", 0)
                                    e["TxErrors"] = d.get("RxErrors", 0)
                                else:
                                    e["RxBytes"] = d.get("RxBytes", 0)
                                    e["TxBytes"] = d.get("TxBytes", 0)
                                    e["RxErrors"] = d.get("RxErrors", 0)
                                    e["TxErrors"] = d.get("TxErrors", 0)
                                self._stats_received.emit(e)
