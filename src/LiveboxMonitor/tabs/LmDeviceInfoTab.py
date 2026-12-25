### Livebox Monitor device info tab module ###

import requests

from PyQt6 import QtWidgets

from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmTableWidget import LmTableWidget
from LiveboxMonitor.tabs.LmDeviceListTab import DSelCol
from LiveboxMonitor.tabs.LmInfoTab import InfoCol
from LiveboxMonitor.dlg.LmDeviceName import SetDeviceNameDialog
from LiveboxMonitor.dlg.LmDeviceType import SetDeviceTypeDialog
from LiveboxMonitor.dlg.LmScheduler import SchedulerDialog, Mode
from LiveboxMonitor.api.LmDeviceApi import DeviceApi
from LiveboxMonitor.lang.LmLanguages import get_device_info_label as lx, get_device_info_message as mx
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Tab name
TAB_NAME = "deviceInfoTab"

# Static Config
MACVENDORS_URL = "https://api.macvendors.com/{0}"                   # Without API Key - plain text reply
MACVENDORS_KEY_URL = "https://api.macvendors.com/v1/lookup/{0}"     # With API Key - JSON reply
MACVENDORS_TIMEOUT = 2



# ################################ LmDeviceInfo class ################################
class LmDeviceInfo:

    ### Create device info tab
    def create_device_info_tab(self):
        self._device_info_tab = QtWidgets.QWidget(objectName=TAB_NAME)

        # Device list
        self._info_dlist = LmTableWidget(objectName="infoDList")
        self._info_dlist.set_columns({DSelCol.Key: ["Key", 0, None],
                                     DSelCol.Name: [lx("Name"), 200, "dlist_Name"],
                                     DSelCol.MAC: [lx("MAC"), 120, "dlist_MAC"]})
        self._info_dlist.set_header_resize([DSelCol.MAC])
        self._info_dlist.set_standard_setup(self)
        self._info_dlist.setMinimumWidth(350)
        self._info_dlist.itemSelectionChanged.connect(self.info_device_list_click)
        self._info_dlist.currentCellChanged.connect(self.update_device_info_buttons)

        # Attribute list
        self._info_alist = LmTableWidget(objectName="infoAList")
        self._info_alist.set_columns({InfoCol.Attribute: [lx("Attribute"), 200, "alist_Attribute"],
                                     InfoCol.Value: [lx("Value"), 600, "alist_Value"]})
        self._info_alist.set_header_resize([InfoCol.Value])
        self._info_alist.set_standard_setup(self, allow_sel=False, allow_sort=False)

        # Lists layout
        list_box = QtWidgets.QHBoxLayout()
        list_box.setSpacing(10)
        list_box.addWidget(self._info_dlist, 0)
        list_box.addWidget(self._info_alist, 1)

        # Button bar
        buttons_box = QtWidgets.QHBoxLayout()
        buttons_box.setSpacing(30)
        refresh_device_info_button = QtWidgets.QPushButton(lx("Refresh"), objectName="refresh")
        refresh_device_info_button.clicked.connect(self.refresh_device_info_button_click)
        buttons_box.addWidget(refresh_device_info_button)
        self._assign_name_button = QtWidgets.QPushButton(lx("Assign Name..."), objectName="assignName")
        self._assign_name_button.clicked.connect(self.assign_name_button_click)
        buttons_box.addWidget(self._assign_name_button)
        self._assign_type_button = QtWidgets.QPushButton(lx("Assign Type..."), objectName="assignType")
        self._assign_type_button.clicked.connect(self.assign_type_button_click)
        buttons_box.addWidget(self._assign_type_button)
        self._forget_button = QtWidgets.QPushButton(lx("Forget..."), objectName="forget")
        self._forget_button.clicked.connect(self.forget_button_click)
        buttons_box.addWidget(self._forget_button)
        self._wol_button = QtWidgets.QPushButton(lx("WakeOnLAN"), objectName="wol")
        self._wol_button.clicked.connect(self.wol_button_click)
        buttons_box.addWidget(self._wol_button)
        self._scheduler_button = QtWidgets.QPushButton(lx("Scheduler..."), objectName="scheduler")
        self._scheduler_button.clicked.connect(self.scheduler_button_click)
        buttons_box.addWidget(self._scheduler_button)
        self._block_device_button = QtWidgets.QPushButton(lx("Block"), objectName="block")
        self._block_device_button.clicked.connect(self.block_device_button_click)
        buttons_box.addWidget(self._block_device_button)
        self._repeater_checkbox = QtWidgets.QCheckBox(lx("Wifi Repeater"), objectName="repeater")
        self._repeater_checkbox.clicked.connect(self.repeater_checkbox_click)
        buttons_box.addWidget(self._repeater_checkbox)

        # Layout
        vbox = QtWidgets.QVBoxLayout()
        vbox.setSpacing(10)
        vbox.addLayout(list_box, 0)
        vbox.addLayout(buttons_box, 1)
        self._device_info_tab.setLayout(vbox)

        LmConfig.set_tooltips(self._device_info_tab, "dinfo")
        self._tab_widget.addTab(self._device_info_tab, lx("Device Infos"))

        # Init context
        self.init_device_context()
        self.update_device_info_buttons()


    ### Init selected device context
    def init_device_context(self):
        self._info_device_list_refresh = False
        self._current_device_livebox_name = None
        self._current_device_dns_name = None
        self._current_device_type = ""
        self._current_device_blocked = False
        self._current_device_info = None


    ### Enable or disable device action buttons according to selection
    def update_device_info_buttons(self):
        selected = self._info_dlist.currentRow() >= 0
        self._assign_name_button.setEnabled(selected)
        self._assign_type_button.setEnabled(selected)
        self._forget_button.setEnabled(selected)
        self._wol_button.setEnabled(selected)
        self._scheduler_button.setEnabled(selected)
        self._block_device_button.setEnabled(selected)
        if not selected:
            self.update_repeater_checkbox()


    ### Get selected device key - returns None if no selection
    def get_selected_device_key(self):
        current_selection = self._info_dlist.currentRow()
        if current_selection >= 0:
            return self._info_dlist.item(current_selection, DSelCol.Key).text()
        return None


    ### Get selected device key & mac addr - returns None, None if no selection
    def get_selected_device_key_mac(self):
        current_selection = self._info_dlist.currentRow()
        if current_selection >= 0:
            return (self._info_dlist.item(current_selection, DSelCol.Key).text(),
                    self._info_dlist.item(current_selection, DSelCol.MAC).text())
        return None, None


    ### Click on info device list
    def info_device_list_click(self):
        # Avoid re-entrency
        if self._info_device_list_refresh:
            return
        self._info_device_list_refresh = True

        try:
            self._info_alist.clearContents()
            self._info_alist.setRowCount(0)
            self._current_device_info = None
            self.update_repeater_checkbox()

            key = self.get_selected_device_key()
            if key:
                self.update_device_info(key)
        finally:
            self._info_device_list_refresh = False


    ### Click on device infos refresh button
    def refresh_device_info_button_click(self):
        self.info_device_list_click()


    ### Click on assign device name button
    def assign_name_button_click(self):
        key, mac = self.get_selected_device_key_mac()
        if key:
            name = LmConf.MacAddrTable.get(key)

            dialog = SetDeviceNameDialog(key, name, self._current_device_livebox_name, self._current_device_dns_name, self)
            if dialog.exec():
                # Updade local name
                name = dialog.get_name()
                if name is None:
                    self.del_device_name(key)
                else:
                    self.set_device_name(key, name)
                if mac != key:
                    if name is None:
                        self.del_device_name(mac)
                    else:
                        self.set_device_name(mac, name)

                try:
                    # Update Livebox name
                    name = dialog.get_livebox_name()
                    if name is None:
                        self._api._device.del_name(key)
                    else:
                        self._api._device.set_name(key, name)

                    # Update DNS name
                    name = dialog.get_dns_name()
                    if name is None:
                        if self._current_device_dns_name is not None:
                            self._api._device.del_dns_name(key)
                    else:
                        self._api._device.set_dns_name(key, name)
                except Exception as e:
                    self.display_error(str(e))


    ### Refresh device info if the passed key is the selected one
    def refresh_device_if_selected(self, device_key, name=None):
        key = self.get_selected_device_key()
        if key and (key == device_key):
            self.info_device_list_click()
            if name is not None:
                self._current_device_livebox_name = name


    ### Set a device name stored in the MacAddr table
    def set_device_name(self, device_key, device_name):
        current_name = LmConf.MacAddrTable.get(device_key)
        if current_name != device_name:
            LmConf.MacAddrTable[device_key] = device_name
            LmConf.save_mac_addr_table()
            self.update_device_name(device_key)


    ### Delete a device name from the MacAddr table
    def del_device_name(self, device_key):
        try:
            del LmConf.MacAddrTable[device_key]
        except KeyError:
            pass
        else:
            LmConf.save_mac_addr_table()
            self.update_device_name(device_key)


    ### Click on assign device type button
    def assign_type_button_click(self):
        key = self.get_selected_device_key()
        if key:
            self._task.start(lx("Loading device icons..."))
            try:
                LmConf.load_device_icons()
            finally:
                self._task.end()

            dialog = SetDeviceTypeDialog(key, self._current_device_type, self)
            if dialog.exec():
                device_type = dialog.get_type_key()
                try:
                    self._api._device.set_type(key, device_type)
                except Exception as e:
                    self.display_error(str(e))
                else:
                    self.info_device_list_click()
                    self._current_device_type = device_type     # LB device type update is async and refresh screen might be too fast


    ### Click on WakeOnLAN button
    def wol_button_click(self):
        key = self.get_selected_device_key()
        if key:
            try:
                self._api._device.wake_on_lan(key)
            except Exception as e:
                self.display_error(str(e))
            else:
                self.display_status(mx("Wake on LAN signal sent to device [{}].", "devWOL").format(key))


    ### Click on forget device button
    def forget_button_click(self):
        key = self.get_selected_device_key()
        if key:
            if self.ask_question(mx("Are you sure you want to forget device [{}]?", "devForget").format(key)):
                try:
                    self._api._device.delete(key)
                except Exception as e:
                    self.display_error(str(e))
                else:
                    self._info_dlist.setCurrentCell(-1, -1)
                    # Call event handler directly - in some (unknown) cases, the event is not raised
                    self.process_device_deleted_event(key)


    ### Click on scheduler button
    def scheduler_button_click(self):
        key = self.get_selected_device_key()
        if key:
            self._task.start(lx("Getting device scheduler configuration..."))
            try:
                schedule = self._api._device.get_schedule_scheduler(key)
            except Exception as e:
                self.display_error(str(e))
                schedule = None
            finally:
                self._task.end()
            scheduler_dialog = SchedulerDialog(self, Mode.Device, schedule)
            if scheduler_dialog.exec():
                self._task.start(lx("Setting device scheduler configuration..."))
                try:
                    schedule = scheduler_dialog.get_schedule()
                    self._api._device.set_schedule_scheduler(key, schedule)
                except Exception as e:
                    self.display_error(str(e))
                else:
                    # Forcing update as changing schedule doesn't trigger Device event
                    # Scheduler events exist but are useless (no info such as device key)
                    self.info_device_list_click()
                finally:
                    self._task.end()


    ### Handle a blocked status change
    def update_blocked_status(self, blocked):
        if blocked != self._current_device_blocked:
            self._block_device_button.setText(lx("Unblock") if blocked else lx("Block"))
            self._current_device_blocked = blocked


    ### Click on block device button - block or unblock depending on device's status
    def block_device_button_click(self):
        key = self.get_selected_device_key()
        if key:
            if self._current_device_blocked:
                ### Unblock mode
                try:
                    r = self._api._device.unblock(key)
                except Exception as e:
                    self.display_error(str(e))
                else:
                    if r:
                        self.display_status(mx("Device [{}] now unblocked.", "devUnblocked").format(key))
                    else:
                        self.display_status(mx("Device [{}] is not blocked.", "devNotBlocked").format(key))
            else:
                ### Block mode
                try:
                    self._api._device.block(key)
                except Exception as e:
                    self.display_error(str(e))
                else:
                    self.display_status(mx("Device [{}] now blocked.", "devBlocked").format(key))


    ### Click on unblock device button
    def unblock_device_button_click(self):
        key = self.get_selected_device_key()
        if key:
            try:
                r = self._api._device.unblock(key)
            except Exception as e:
                self.display_error(str(e))
            else:
                if r:
                    self.display_status(mx("Device [{}] now unblocked.", "devUnblocked").format(key))
                else:
                    self.display_status(mx("Device [{}] is not blocked.", "devNotBlocked").format(key))


    ### Update Wifi repeater checkbox according to current device
    # Checked & disabled if automatically detected, as unchecking would remove its repeater configuration
    def update_repeater_checkbox(self):
        d = self._current_device_info
        if d is None:
            self._repeater_checkbox.setChecked(False)
            self._repeater_checkbox.setEnabled(False)
        elif self.is_detected_repeater(d):
            self._repeater_checkbox.setChecked(True)
            self._repeater_checkbox.setEnabled(False)
        else:
            mac_addr = d.get("PhysAddress")
            self._repeater_checkbox.setChecked(LmConf.is_declared_repeater(mac_addr))
            self._repeater_checkbox.setEnabled(bool(mac_addr))


    ### Click on Wifi repeater checkbox - declare or undeclare the device as a Wifi repeater
    def repeater_checkbox_click(self):
        d = self._current_device_info
        if d is None:
            return
        key = d.get("Key") or self.get_selected_device_key()
        mac_addr = d.get("PhysAddress")
        if not mac_addr:
            return

        if self._repeater_checkbox.isChecked():
            LmConf.declare_repeater(mac_addr, True)
            if self.find_repeater(key):
                self.display_status(mx("Device [{}] declared as Wifi repeater.", "repDeclared").format(key))
            else:
                repeater = self.identify_repeater(d)
                if repeater:
                    self.create_repeater_tab(repeater)
                    repeater.signin()
                    self.display_status(mx("Device [{}] declared as Wifi repeater.", "repDeclared").format(key))
                else:
                    self.display_error(mx("Device [{}] declared as Wifi repeater, but its model is not supported.", "repUnsupported").format(key))
        else:
            LmConf.declare_repeater(mac_addr, False)
            if self.find_repeater(key):
                self.display_status(mx("Device [{}] no longer declared as Wifi repeater. Its tab will be removed at next restart.", "repUndeclaredTab").format(key))
            else:
                self.display_status(mx("Device [{}] no longer declared as Wifi repeater.", "repUndeclared").format(key))


    ### Query macvendors.com for the manufacturer of a MAC address - returns (manufacturer, qualifier)
    # Uses the authenticated JSON API if an API Key is configured, the free plain text API otherwise
    def query_mac_vendor(self, mac_addr):
        api_key = LmConf.MacAddrApiKey
        try:
            if api_key:
                resp = requests.get(MACVENDORS_KEY_URL.format(mac_addr),
                                    headers={"Authorization": f"Bearer {api_key}"},
                                    timeout=MACVENDORS_TIMEOUT)
            else:
                resp = requests.get(MACVENDORS_URL.format(mac_addr), timeout=MACVENDORS_TIMEOUT)

            match resp.status_code:
                case 200:
                    if api_key:
                        data = resp.json().get("data") or {}
                        return data.get("organization_name", ""), LmQtTools.ValQual.Default
                    return resp.text.strip(), LmQtTools.ValQual.Default
                case 404:   # Unknown prefix or locally administered (e.g. randomized) address
                    return lx(self.get_mac_vendor_error(resp, "Not Found")), LmQtTools.ValQual.Warn
                case 401:
                    return lx("Invalid API Key"), LmQtTools.ValQual.Error
                case 429:
                    return lx("Too many requests, retry later"), LmQtTools.ValQual.Warn
            resp.raise_for_status()
            raise Exception(f"Unexpected HTTP status {resp.status_code}")
        except Exception as e:
            LmTools.error(f"macvendors.com query error: {e}")
            return "Web query error", LmQtTools.ValQual.Error


    ### Extract error description from a macvendors.com error reply, e.g. {"errors": {"detail": "Not Found"}}
    @staticmethod
    def get_mac_vendor_error(resp, default):
        try:
            errors = resp.json().get("errors")
        except Exception:
            return default
        if isinstance(errors, dict):
            return errors.get("detail") or default
        return default


    ### Update device infos list
    def update_device_info(self, device_key):
        self._task.start(lx("Getting device information..."))
        try:
            try:
                d = self._api._device.get_info(device_key)
            except Exception as e:
                LmTools.error(str(e))
                self._task.end()
                self.display_error(mx("Error getting device information.", "devInfoErr"))
                return

            i = 0
            i = self.add_info_line(self._info_alist, i, lx("Key"), device_key)
            i = self.add_info_line(self._info_alist, i, lx("Active"), LmTools.fmt_bool(d.get("Active")))
            i = self.add_info_line(self._info_alist, i, lx("Authenticated"), LmTools.fmt_bool(d.get("AuthenticationState")))

            blocked = False
            try:
                schedule = self._api._device.get_schedule(device_key)
                blocked = DeviceApi.is_sched_blocked(schedule)
                i = self.add_info_line(self._info_alist, i, lx("Blocked"), LmTools.fmt_bool(blocked))
                scheduler = DeviceApi.is_sched_scheduler_active(schedule)
                i = self.add_info_line(self._info_alist, i, lx("Scheduler"), LmTools.fmt_bool(scheduler))
            except Exception as e:
                LmTools.error(str(e))
                i = self.add_info_line(self._info_alist, i, lx("Blocked"), "Scheduler:getSchedule query error", LmQtTools.ValQual.Error)
                i = self.add_info_line(self._info_alist, i, lx("Scheduler"), "Scheduler:getSchedule query error", LmQtTools.ValQual.Error)
            self.update_blocked_status(blocked)

            i = self.add_info_line(self._info_alist, i, lx("First connection"), LmTools.fmt_livebox_timestamp(d.get("FirstSeen")))
            i = self.add_info_line(self._info_alist, i, lx("Last connection"), LmTools.fmt_livebox_timestamp(d.get("LastConnection")))
            i = self.add_info_line(self._info_alist, i, lx("Last changed"), LmTools.fmt_livebox_timestamp(d.get("LastChanged")))
            i = self.add_info_line(self._info_alist, i, lx("Source"), d.get("DiscoverySource"))

            self._current_device_livebox_name = d.get("Name")
            i = self.add_info_line(self._info_alist, i, lx("Livebox Name"), self._current_device_livebox_name)

            self._current_device_dns_name = None
            name_list = d.get("Names", [])
            for name in name_list:
                name_str = name.get("Name", "")
                source = name.get("Source", "")
                if source == "dns":
                    self._current_device_dns_name = name_str
                i = self.add_info_line(self._info_alist, i, lx("Name"), f"{name_str} ({source})")

            dns_list = d.get("mDNSService", [])
            for dns_name in dns_list:
                i = self.add_info_line(self._info_alist, i, lx("DNS Name"), f"{dns_name.get('Name', '')} ({dns_name.get('ServiceName', '')})")

            self._current_device_type = d.get("DeviceType", "")
            self._current_device_info = d
            self.update_repeater_checkbox()

            type_list = d.get("DeviceTypes", [])
            for type in type_list:
                i = self.add_info_line(self._info_alist, i, lx("Type"), f"{type.get('Type', '')} ({type.get('Source', '')})")

            active_ip_struct = LmTools.determine_ip(d)
            active_ip = active_ip_struct.get("Address", "") if active_ip_struct else ""
            ipv4_list = d.get("IPv4Address", [])
            for ipv4 in ipv4_list:
                ip = ipv4.get("Address", "")
                s = f"{ip} ("
                if (len(active_ip) > 0) and (active_ip == ip):
                    s += "active, "
                s += f"{ipv4.get('Status', '')})"

                if ipv4.get("Reserved", False):
                    s += " - Reserved"
                i = self.add_info_line(self._info_alist, i, lx("IPv4 Address"), s)

            ipv6_list = d.get("IPv6Address", [])
            for ipv6 in ipv6_list:
                i = self.add_info_line(self._info_alist, i, lx("IPv6 Address"),
                                       f"{ipv6.get('Address', '')} [{ipv6.get('Scope', '')}] ({ipv6.get('Status', '')})")

            mac_addr = d.get("PhysAddress")
            if not mac_addr:
                mac_addr = device_key
            if mac_addr:
                manufacturer, qualifier = self.query_mac_vendor(mac_addr)
                i = self.add_info_line(self._info_alist, i, lx("Manufacturer"), manufacturer, qualifier)

            i = self.add_info_line(self._info_alist, i, lx("Vendor ID"), d.get("VendorClassID"))
            i = self.add_info_line(self._info_alist, i, lx("Serial Number"), d.get("SerialNumber"))
            i = self.add_info_line(self._info_alist, i, lx("Product Class"), d.get("ProductClass"))
            i = self.add_info_line(self._info_alist, i, lx("Model Name"), d.get("ModelName"))
            i = self.add_info_line(self._info_alist, i, lx("Software Version"), d.get("SoftwareVersion"))
            i = self.add_info_line(self._info_alist, i, lx("Hardware Version"), d.get("HardwareVersion"))
            i = self.add_info_line(self._info_alist, i, lx("DHCP Option 55"), d.get("DHCPOption55"))

            sys_software = d.get("SSW")
            if sys_software is not None:
                i = self.add_info_line(self._info_alist, i, lx("Full Software Version"), sys_software.get("SoftwareVersion"))
                i = self.add_info_line(self._info_alist, i, lx("State"), sys_software.get("State"))
                i = self.add_info_line(self._info_alist, i, lx("Protocol"), sys_software.get("Protocol"))
                i = self.add_info_line(self._info_alist, i, lx("Current Mode"), sys_software.get("CurrentMode"))
                i = self.add_info_line(self._info_alist, i, lx("Pairing Time"), LmTools.fmt_livebox_timestamp(sys_software.get("PairingTime")))
                i = self.add_info_line(self._info_alist, i, lx("Uplink Type"), sys_software.get("UplinkType"))

            signal_strength = LmTools.fmt_int(d.get("SignalStrength"))
            if len(signal_strength):
                signal_strength += " dBm"
            i = self.add_info_line(self._info_alist, i, lx("Wifi Signal Strength"), signal_strength)
            i = self.add_info_line(self._info_alist, i, lx("Wifi Signal Noise Ratio"), LmTools.fmt_int(d.get("SignalNoiseRatio")))
            i = self.add_info_line(self._info_alist, i, lx("Encryption Mode"), d.get("EncryptionMode"))
            i = self.add_info_line(self._info_alist, i, lx("Security Mode"), d.get("SecurityModeEnabled"))
            i = self.add_info_line(self._info_alist, i, lx("Link Bandwidth"), d.get("LinkBandwidth"))
            i = self.add_info_line(self._info_alist, i, lx("Operating Standard"), d.get("OperatingStandard"))
            i = self.add_info_line(self._info_alist, i, lx("Operating Band"), d.get("OperatingFrequencyBand"))

            sys_software_std = d.get("SSWSta")
            if sys_software_std is not None:
                i = self.add_info_line(self._info_alist, i, lx("Supported Standards"), sys_software_std.get("SupportedStandards"))
                i = self.add_info_line(self._info_alist, i, lx("Supports 2.4GHz"), LmTools.fmt_bool(sys_software_std.get("Supports24GHz")))
                i = self.add_info_line(self._info_alist, i, lx("Supports 5GHz"), LmTools.fmt_bool(sys_software_std.get("Supports5GHz")))
                i = self.add_info_line(self._info_alist, i, lx("Supports 6GHz"), LmTools.fmt_bool(sys_software_std.get("Supports6GHz")))

        finally:
            self._task.end()
