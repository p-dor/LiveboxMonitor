### Livebox Monitor Wifi Configuration setup dialog ###

import copy

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.lang.LmLanguages import get_wifi_config_label as lx
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Wifi MAC Filtering modes
MAC_FILTERING_MODES = ["Off", "WhiteList", "BlackList"]


# ################################ Wifi Configuration dialog ################################
class WifiConfigDialog(QtWidgets.QDialog):
    def __init__(self, parent, config, guest=False, repeater=False):
        super().__init__(parent)

        self._app = parent
        self._guest = guest
        self._repeater = repeater       # Repeaters get most of their setup from the Livebox
        if self._guest or self._repeater:
            self.resize(390, 350)
        else:
            self.resize(390, 420)

        self._enable_checkbox = QtWidgets.QCheckBox(lx("Enabled"), objectName="enableCheckbox")
        self._enable_checkbox.clicked.connect(self.enable_click)

        self._mlo = config.get("MLO") is not None
        if self._mlo:
            self._mlo_checkbox = QtWidgets.QCheckBox(lx("MLO"), objectName="mloCheckbox")

        if self._guest:
            duration_label = QtWidgets.QLabel(lx("Duration"), objectName="durationLabel")
            int_validator = QtGui.QIntValidator()
            int_validator.setRange(0, 999)
            self._duration_edit = QtWidgets.QLineEdit(objectName="durationEdit")
            self._duration_edit.setValidator(int_validator)
            duration_unit = QtWidgets.QLabel(lx("hours (0 = unlimited)."), objectName="durationUnit")

        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)

        freq_label = QtWidgets.QLabel(lx("Radio Band"), objectName="freqLabel")
        self._freq_combo = QtWidgets.QComboBox(objectName="freqCombo")
        self._freq_combo.activated.connect(self.freq_selected)

        ssid_label = QtWidgets.QLabel(lx("SSID"), objectName="ssidLabel")
        self._ssid_edit = QtWidgets.QLineEdit(objectName="ssidEdit")

        options_label = QtWidgets.QLabel(lx("Options"), objectName="optionsLabel")
        self._freq_enabled_checkbox = QtWidgets.QCheckBox(lx("Enabled"), objectName="freqEnabledCheckbox")
        self._broadcast_checkbox = QtWidgets.QCheckBox(lx("SSID Broadcast"), objectName="broadcastCheckbox")
        self._wps_checkbox = QtWidgets.QCheckBox(lx("WPS"), objectName="wpsCheckbox")
        self._eco_checkbox = QtWidgets.QCheckBox(lx("Eco"), objectName="ecoCheckbox")
        options_box = QtWidgets.QHBoxLayout()
        options_box.setSpacing(10)
        options_box.addWidget(self._freq_enabled_checkbox, 0, QtCore.Qt.AlignmentFlag.AlignLeft)
        options_box.addWidget(self._broadcast_checkbox, 0, QtCore.Qt.AlignmentFlag.AlignLeft)
        options_box.addWidget(self._wps_checkbox, 0, QtCore.Qt.AlignmentFlag.AlignLeft)
        options_box.addWidget(self._eco_checkbox, 1, QtCore.Qt.AlignmentFlag.AlignLeft)

        mac_filtering_label = QtWidgets.QLabel(lx("MAC Filtering"), objectName="macFilteringLabel")
        self._mac_filtering_combo = QtWidgets.QComboBox(objectName="macFilteringCombo")
        self._mac_filtering_combo.addItems(MAC_FILTERING_MODES)

        if not self._guest:
            self._mac_filtering_entries_combo = LmQtTools.CheckableComboBox(objectName="macFilteringEntriesCombo")
            self._mac_filtering_entries_combo.setPlaceholderText(lx("Devices"))

        secu_label = QtWidgets.QLabel(lx("Security"), objectName="secuLabel")
        self._secu_combo = QtWidgets.QComboBox(objectName="secuCombo")
        self._secu_combo.activated.connect(self.secu_selected)

        pass_label = QtWidgets.QLabel(lx("Password"), objectName="passLabel")
        self._pass_edit = QtWidgets.QLineEdit(objectName="passEdit")
        self._pass_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        pass_show_button = QtWidgets.QPushButton("👁️", objectName="passShow")
        pass_show_button.setCheckable(True)
        pass_show_button.setMaximumWidth(30)
        pass_show_button.toggled.connect(self.pass_show_toggle)
        self._pass_edit.textChanged.connect(self.pass_typed)
        pass_box = QtWidgets.QHBoxLayout()
        pass_box.setSpacing(5)
        pass_box.addWidget(self._pass_edit, 1)
        pass_box.addWidget(pass_show_button, 0)

        if not self._guest:
            chan_label = QtWidgets.QLabel(lx("Channel"), objectName="chanLabel")
            self._chan_combo = QtWidgets.QComboBox(objectName="chanCombo")

            mode_label = QtWidgets.QLabel(lx("Mode"), objectName="modeLabel")
            self._mode_combo = QtWidgets.QComboBox(objectName="modeCombo")

            bandwidth_label = QtWidgets.QLabel(lx("Bandwidth"), objectName="bandwidthLabel")
            self._bandwidth_combo = QtWidgets.QComboBox(objectName="bandwidthCombo")

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(10)

        if self._guest:
            grid.addWidget(self._enable_checkbox, 0, 0, 1, 4)
            grid.addWidget(duration_label, 1, 0)
            grid.addWidget(self._duration_edit, 1, 1)
            grid.addWidget(duration_unit, 1, 2, 1, 3)
            grid.addWidget(separator, 2, 0, 1, 5)
            grid.addWidget(freq_label, 3, 0)
            grid.addWidget(self._freq_combo, 3, 1, 1, 4)
            grid.addWidget(ssid_label, 4, 0)
            grid.addWidget(self._ssid_edit, 4, 1, 1, 4)
            grid.addWidget(options_label, 5, 0)
            grid.addLayout(options_box, 5, 1, 1, 4)
            grid.addWidget(mac_filtering_label, 6, 0)
            grid.addWidget(self._mac_filtering_combo, 6, 1, 1, 4)            
            grid.addWidget(secu_label, 7, 0)
            grid.addWidget(self._secu_combo, 7, 1, 1, 4)
            grid.addWidget(pass_label, 8, 0)
            grid.addLayout(pass_box, 8, 1, 1, 4)

            # Cannot be changed on guest interfaces
            self._broadcast_checkbox.setEnabled(False)
            self._wps_checkbox.setEnabled(False)
            self._eco_checkbox.setEnabled(False)
            self._mac_filtering_combo.setEnabled(False)
        else:
            grid.addWidget(self._enable_checkbox, 0, 0, 1, 1)
            if self._mlo:
                grid.addWidget(self._mlo_checkbox, 0, 1)
            grid.addWidget(separator, 1, 0, 1, 2)
            grid.addWidget(freq_label, 2, 0)
            grid.addWidget(self._freq_combo, 2, 1)
            grid.addWidget(ssid_label, 3, 0)
            grid.addWidget(self._ssid_edit, 3, 1)
            grid.addWidget(options_label, 4, 0)
            grid.addLayout(options_box, 4, 1)
            filtering_box = QtWidgets.QHBoxLayout()
            filtering_box.setSpacing(10)
            filtering_box.addWidget(self._mac_filtering_combo, 0)
            filtering_box.addWidget(self._mac_filtering_entries_combo, 1)
            grid.addWidget(mac_filtering_label, 5, 0)
            grid.addLayout(filtering_box, 5, 1)          
            grid.addWidget(secu_label, 6, 0)
            grid.addWidget(self._secu_combo, 6, 1)
            grid.addWidget(pass_label, 7, 0)
            grid.addLayout(pass_box, 7, 1)
            grid.addWidget(chan_label, 8, 0)
            grid.addWidget(self._chan_combo, 8, 1)
            grid.addWidget(mode_label, 9, 0)
            grid.addWidget(self._mode_combo, 9, 1)
            grid.addWidget(bandwidth_label, 10, 0)
            grid.addWidget(self._bandwidth_combo, 10, 1)

            if self._repeater:
                # Setup which cannot be changed on a repeater, display only
                self._ssid_edit.setEnabled(False)
                self._freq_enabled_checkbox.setEnabled(False)   # Repeaters ignore both VAP & radio activation changes
                self._broadcast_checkbox.setEnabled(False)
                self._secu_combo.setEnabled(False)
                self._pass_edit.setEnabled(False)

                # Not relevant for a repeater
                self._wps_checkbox.hide()
                self._eco_checkbox.hide()
                mac_filtering_label.hide()
                self._mac_filtering_combo.hide()
                self._mac_filtering_entries_combo.hide()

        self._ok_button = QtWidgets.QPushButton(lx("OK"), objectName="ok")
        self._ok_button.clicked.connect(self.accept)
        self._ok_button.setDefault(True)
        cancel_button = QtWidgets.QPushButton(lx("Cancel"), objectName="cancel")
        cancel_button.clicked.connect(self.reject)
        hbox = QtWidgets.QHBoxLayout()
        hbox.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        hbox.setSpacing(10)
        hbox.addWidget(self._ok_button, 0, QtCore.Qt.AlignmentFlag.AlignRight)
        hbox.addWidget(cancel_button, 0, QtCore.Qt.AlignmentFlag.AlignRight)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.addLayout(grid, 0)
        vbox.addLayout(hbox, 1)

        LmConfig.set_tooltips(self, "wconfig")

        if self._guest:
            self.setWindowTitle(lx("Guest Wifi Configuration"))
        else:
            self.setWindowTitle(lx("Wifi Configuration"))

        self.set_config(config)

        if self._repeater:
            self._freq_combo.setFocus()
        else:
            self._ssid_edit.setFocus()
        self.setModal(True)
        self.show()


    def set_config(self, config):
        self._config = copy.deepcopy(config)
        self._current_freq = None

        self._enable_checkbox.setChecked(self._config["Enable"])
        if self._mlo:
            self._mlo_checkbox.setChecked(self._config["MLO"])

        if self._guest:
            self._duration_edit.setText(str(self._config["Duration"] // 3600))
            timer = self._config["Timer"]
            if timer:
                self._enable_checkbox.setText(lx(f"Enabled for {LmTools.fmt_time(timer, True)}"))
        elif not self._repeater:
            self.load_filtering_entries_combo()

        self.enable_click()      
        self.load_freq_combo()
        self.freq_selected(0)


    ### Select a radio band by its low level interface name, and a channel if any
    def select_channel(self, radio, channel=None):
        index = next((n for n, i in enumerate(self._config["Intf"]) if i["LLIntf"] == radio), -1)
        if index < 0:
            return
        self._freq_combo.setCurrentIndex(index)
        self.freq_selected(index)
        if channel is not None:
            index = self._chan_combo.findText(str(channel))
            if index >= 0:
                self._chan_combo.setCurrentIndex(index)
        self._chan_combo.setFocus()


    def enable_click(self):
        if self._guest:
            if self._enable_checkbox.isChecked():
                self._duration_edit.setText(str(self._config["Duration"] // 3600))
                self._duration_edit.setEnabled(True)
            else:
                self._duration_edit.setText("0")
                self._duration_edit.setEnabled(False)


    def load_filtering_entries_combo(self):
        # Add device action first
        self._mac_filtering_entries_combo.addSelectableItem(lx("Add..."), self.add_filtering_mac)

        # Put known wifi devices first
        device_list = self._app.get_device_list()
        device_names = []
        device_macs = []
        for d in device_list:
            mac = d["MAC"]
            if self._app.is_wifi_device(mac):
                try:
                    name = LmConf.MacAddrTable[mac]
                except KeyError:
                    name = d["LBName"]
                    if not name:
                        name = mac
                device_names.append(name)
                device_macs.append(mac)

        # Add all listed MACs not known
        for i in self._config["Intf"]:
            entries = i["MACFilteringEntries"]
            if entries:
                for mac in entries:
                    if mac not in device_macs:
                        try:
                            name = LmConf.MacAddrTable[mac]
                        except KeyError:
                            name = mac
                        device_names.append(name)
                        device_macs.append(mac)

        self._mac_filtering_entries_combo.addItems(device_names, device_macs)


    def add_filtering_mac(self):
        mac, ok = QtWidgets.QInputDialog.getText(self._app, lx("MAC Filtering"), lx("Enter MAC address to filter:"))
        if ok and mac:
            if LmTools.is_mac_addr(mac):
                # Search if mac address is not already in the list
                index = self._mac_filtering_entries_combo.findData(mac)
                if index >= 0:
                    name = self._mac_filtering_entries_combo.itemText(index)
                    self._app.display_status(lx("Already in the list: {}").format(name))
                else:
                    try:
                        name = LmConf.MacAddrTable[mac]
                    except KeyError:
                        name = mac
                    self._mac_filtering_entries_combo.addItem(name, mac, selected=True)
            else:
                self._app.display_error(lx("Invalid MAC address: {}").format(mac))


    def load_freq_combo(self):
        c = self._config["Intf"]
        for f in c:
            self._freq_combo.addItem(f["Name"], userData=f["Key"])


    def freq_selected(self, index):
        # First save config of previously selected freq
        self.save_freq_config()

        # Retrieve interface in config according to selection
        key, i = self.get_current_key_intf()
        if i is None:
            return
        self._current_freq = key

        self._ssid_edit.setText(i["SSID"])
        self._pass_edit.setText(i["KeyPass"])
        self._freq_enabled_checkbox.setChecked(i["Enable"])
        self._broadcast_checkbox.setChecked(i["Broadcast"])

        if not self._repeater:
            self._wps_checkbox.setChecked(i["WPS"])

            try:
                new_index = MAC_FILTERING_MODES.index(i["MACFiltering"])
            except ValueError:
                MAC_FILTERING_MODES.append(i["MACFiltering"])
                self._mac_filtering_combo.addItem(i["MACFiltering"])
                new_index = self._mac_filtering_combo.count() - 1
            self._mac_filtering_combo.setCurrentIndex(new_index)

        self.load_secu_combo()

        if not (self._guest or self._repeater):
            if i["Eco"] is None:
                self._eco_checkbox.setEnabled(False)
                self._eco_checkbox.setChecked(False)
            else:
                self._eco_checkbox.setEnabled(True)
                self._eco_checkbox.setChecked(i["Eco"])

            self._mac_filtering_entries_combo.setDataSelection(i["MACFilteringEntries"])

        if not self._guest:
            self.load_chan_combo()
            self.load_mode_combo()
            self.load_bandwidth_combo()


    def save_freq_config(self):
        if self._current_freq is not None:
            i = next((i for i in self._config["Intf"] if i["Key"] == self._current_freq), None)
            if i is None:
                LmTools.error("Internal error, unconsistent configuration - intf not found")
                self.reject()
                return
            if not self._repeater:      # Never touch what cannot be changed on a repeater
                i["Enable"] = self._freq_enabled_checkbox.isChecked()
                i["SSID"] = self._ssid_edit.text()
                i["Broadcast"] = self._broadcast_checkbox.isChecked()
                i["WPS"] = self._wps_checkbox.isChecked()
                if self._eco_checkbox.isEnabled():
                    i["Eco"] = self._eco_checkbox.isChecked()
                else:
                    i["Eco"] = None
                i["MACFiltering"] = self._mac_filtering_combo.currentText()
                i["Secu"] = self._secu_combo.currentText()
                if i["Secu"] != "None":
                    i["KeyPass"] = self._pass_edit.text()
                if not self._guest:
                    i["MACFilteringEntries"] = self._mac_filtering_entries_combo.currentData()

            if not self._guest:
                chan = self._chan_combo.currentText()
                if chan == "Auto":
                    i["ChannelAuto"] = True
                else:
                    i["ChannelAuto"] = False
                    i["Channel"] = int(chan)
                i["Mode"] = self._mode_combo.currentText()
                i["Bandwidth"] = self._bandwidth_combo.currentText()


    def pass_show_toggle(self, checked):
        if checked:
            self._pass_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal)
        else:
            self._pass_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)


    def pass_typed(self, text):
        self.set_ok_button_state()


    def load_secu_combo(self):
        key, i = self.get_current_key_intf()
        if i is None:
            return
        secu = i["Secu"]
        secu_list = i["SecuAvail"]
        if secu_list is None:
            LmTools.error("Internal error, unconsistent configuration - no security list")
            self.reject()
        secu_list = secu_list.split(",")
        self._secu_combo.clear()
        n = 0
        selection = -1
        for s in secu_list:
            if not "WEP" in s:
                if s == secu:
                    selection = n
                self._secu_combo.addItem(s)
                n += 1

        if selection == -1:
            if secu is not None:
                self._secu_combo.addItem(secu)
                selection = n
                LmTools.log_debug(1, f"Warning - security {secu} not in list")
            elif n == 0:
                LmTools.error("Internal error, unconsistent configuration - no security")
                self.reject()
            else:
                LmTools.log_debug(1, "Warning - no security, defaulting to first")
                selection = 0

        if selection >= 0:
            self._secu_combo.setCurrentIndex(selection)
            self.secu_selected(selection)


    def secu_selected(self, index):
        if self._repeater:      # Display only
            return

        key, i = self.get_current_key_intf()
        if i is None:
            return

        secu = self._secu_combo.currentText()
        if secu == "None":
            # Save pass key in case secu is reselected
            i["KeyPass"] = self._pass_edit.text()
            self._pass_edit.setEnabled(False)
            self._pass_edit.setText("")
        else:
            self._pass_edit.setEnabled(True)
            if len(self._pass_edit.text()) == 0:
                self._pass_edit.setText(i["KeyPass"])

        self.set_ok_button_state()


    def load_chan_combo(self):
        key, i = self.get_current_key_intf()
        if i is None:
            return
        intf = i["LLIntf"]

        modes = self._config["Modes"].get(intf)
        if modes is not None:
            channels = modes.get("Channels")
            channels_in_use = modes.get("ChannelsInUse")
        else:
            channels = None
            channels_in_use = None
        if channels is None:
            LmTools.error("Internal error, unconsistent configuration - no channel list")
            self.reject()
            return
        channels = channels.split(",")
        if channels_in_use is None:
            channels_in_use = []
        else:
            channels_in_use = channels_in_use.split(",")

        current_channel = str(i["Channel"])

        self._chan_combo.clear()
        n = 0
        selection = -1
        if i["ChannelAutoSupport"]:
            self._chan_combo.addItem("Auto")
            if i["ChannelAuto"]:
                selection = n
            n += 1
        for c in channels:
            if (not c in channels_in_use) or (c == current_channel):
                self._chan_combo.addItem(c)
                if (c == current_channel) and (selection == -1):
                    selection = n
                n += 1

        if selection == -1:
            if current_channel != "None":
                self._chan_combo.addItem(current_channel)
                selection = n
                LmTools.log_debug(1, f"Warning - channel {current_channel} not in list")
            elif n == 0:
                LmTools.error("Internal error, unconsistent configuration - no channel")
                self.reject()
            else:
                LmTools.log_debug(1, "Warning - no channel, defaulting to first")
                selection = 0

        if selection >= 0:
            self._chan_combo.setCurrentIndex(selection)


    def load_mode_combo(self):
        key, i = self.get_current_key_intf()
        if i is None:
            return
        intf = i["LLIntf"]

        modes = self._config["Modes"].get(intf)
        if modes is not None:
            modes = modes.get("Modes")
        if modes is None:
            LmTools.error("Internal error, unconsistent configuration - no mode list")
            self.reject()
            return
        modes = modes.split(",")

        current_mode = i["Mode"]

        self._mode_combo.clear()
        selection = -1
        for n, m in enumerate(modes):
            self._mode_combo.addItem(m)
            if m == current_mode:
                selection = n

        if selection == -1:
            if current_mode is not None:
                self._mode_combo.addItem(current_mode)
                selection = self._mode_combo.count() - 1
                LmTools.log_debug(1, f"Warning - mode {current_mode} not in list")
            elif n == 0:
                LmTools.error("Internal error, unconsistent configuration - no mode")
                self.reject()
            else:
                LmTools.log_debug(1, "Warning - no mode, defaulting to first")
                selection = 0

        if selection >= 0:
            self._mode_combo.setCurrentIndex(selection)


    def load_bandwidth_combo(self):
        key, i = self.get_current_key_intf()
        if i is None:
            return
        intf = i["LLIntf"]

        modes = self._config["Modes"].get(intf)
        if modes is not None:
            bandwidths = modes.get("Bandwidths")
        else:
            bandwidths = None

        self._bandwidth_combo.clear()
        selection = -1
        current_bandwidth = i["Bandwidth"]

        if bandwidths is None:
            self._bandwidth_combo.setEnabled(False)
        else:
            self._bandwidth_combo.setEnabled(True)
            bandwidths = bandwidths.split(",")
            for n, b in enumerate(bandwidths):
                self._bandwidth_combo.addItem(b)
                if b == current_bandwidth:
                    selection = n

        if selection == -1:
            if current_bandwidth is not None:
                self._bandwidth_combo.addItem(current_bandwidth)
                selection = self._bandwidth_combo.count() - 1
                if bandwidths:
                    LmTools.log_debug(1, f"Warning - bandwidth {current_bandwidth} not in list")
            else:
                LmTools.log_debug(1, "Warning - no bandwidth set, defaulting to first")
                selection = 0

        if selection >= 0:
            self._bandwidth_combo.setCurrentIndex(selection)


    def get_current_key_intf(self):
        key = self._freq_combo.currentData()
        i = next((i for i in self._config["Intf"] if i["Key"] == key), None)
        if i is None:
            LmTools.error(f"Internal error, unconsistent configuration - intf {key} not found")
            self.reject()
        return key, i


    def get_config(self):
        self._config["Enable"] = self._enable_checkbox.isChecked()
        if self._mlo:
            self._config["MLO"] = self._mlo_checkbox.isChecked()
        if self._guest:
            self._config["Duration"] = int(self._duration_edit.text()) * 3600
        self.save_freq_config()
        return self._config


    def set_ok_button_state(self):
        if self._repeater:      # Password cannot be changed
            return

        # Check if another frequency is in background with no passkey
        disable = False
        for i in self._config["Intf"]:
            if i["Key"] == self._current_freq:
                continue
            if (i["Secu"] != "None") and (len(i["KeyPass"]) == 0):
                disable = True
                break

        # Check current frequency
        if not disable:
            if (self._secu_combo.currentText() != "None") and (len(self._pass_edit.text()) == 0):
                disable = True

        self._ok_button.setDisabled(disable)
