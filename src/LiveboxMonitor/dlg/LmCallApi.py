### Livebox Monitor Call API dialog ###

import json

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.api.LmPrplSession import METHOD_GET, METHOD_COMMAND
from LiveboxMonitor.app import LmConfig
from LiveboxMonitor.lang.LmLanguages import call_api_label as lx


# ################################ VARS & DEFS ################################

# Preset calls
PRESET_CALLS = {
    "Device Information":
        {"Serv": "DeviceInfo",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Livebox Configuration":
        {"Serv": "Devices.Device.[MAC]",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Device Model":
        {"Serv": "UPnP-IGD",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Interface List":
        {"Serv": "HomeLan.Interface",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Interface Keys":
        {"Serv": "NeMo.Intf.lo",
         "Meth": "getIntfs",
         "Parm": '{"traverse": "all"}',
         "Lbox": True , "Wrep": False},

    "Device List":
        {"Serv": "Devices",
         "Meth": "get",
         "Parm": '{"expression": "physical and !self and !voice"}',
         "Lbox": True , "Wrep": False},

    "Device Topology":
        {"Serv": "TopologyDiagnostics",
         "Meth": "buildTopology",
         "Parm": '{"SendXmlFile": "false"}',
         "Lbox": True , "Wrep": False},

    "Wifi Status":
        {"Serv": "NMC.Wifi",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Guest Wifi Status":
        {"Serv": "NMC.Guest",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Wifi Scheduler":
        {"Serv": "Scheduler",
         "Meth": "getCompleteSchedules",
         "Parm": '{"type": "WLAN"}',
         "Lbox": True , "Wrep": True},

    "Power Management Profiles":
        {"Serv": "PowerManagement",
         "Meth": "getProfiles",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Memory Status":
        {"Serv": "DeviceInfo.MemoryStatus",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Time":
        {"Serv": "Time",
         "Meth": "getTime",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "WAN Status":
        {"Serv": "NMC",
         "Meth": "getWANStatus",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Connection Status":
        {"Serv": "NMC",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Uplink Information":
        {"Serv": "UplinkMonitor.DefaultGateway",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "MTU":
        {"Serv": "NeMo.Intf.data",
         "Meth": "getFirstParameter",
         "Parm": '{"name": "MTU"}',
         "Lbox": True , "Wrep": True},

    "IPv6 Status":
        {"Serv": "NMC.IPv6",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "IPv6 Mode":
        {"Serv": "NMC.Autodetect",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "CGNat Status":
        {"Serv": "NMC.ServiceEligibility.DSLITE",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "DHCP Setup":
        {"Serv": "NMC",
         "Meth": "getLANIP",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "DHCP MIBs":
        {"Serv": "NeMo.Intf.data",
         "Meth": "getMIBs",
         "Parm": '{"mibs": "dhcp dhcpv6"}',
         "Lbox": True , "Wrep": False},

    "Ethernet MIBs":
        {"Serv": "NeMo.Intf.lan",
         "Meth": "getMIBs",
         "Parm": '{"mibs": "base eth"}',
         "Lbox": True , "Wrep": True},

    "Wifi MIBs":
        {"Serv": "NeMo.Intf.lan",
         "Meth": "getMIBs",
         "Parm": '{"mibs": "base wlanradio wlanvap"}',
         "Lbox": True , "Wrep": True},

    "Guest Wifi MIBs":
        {"Serv": "NeMo.Intf.guest",
         "Meth": "getMIBs",
         "Parm": '{"mibs": "base wlanradio wlanvap"}',
         "Lbox": True , "Wrep": False},

    "Data MIBs":
        {"Serv": "NeMo.Intf.data",
         "Meth": "getMIBs",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "LAN MIBs":
        {"Serv": "NeMo.Intf.lan",
         "Meth": "getMIBs",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Reboot Information":
        {"Serv": "NMC.Reboot",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Reboot History":
        {"Serv": "NMC.Reboot.Reboot",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": True},

    "Backup Status":
        {"Serv": "NMC.NetworkConfig",
         "Meth": "get",
         "Parm": "{}",
         "Lbox": True , "Wrep": False},

    "Start Backup":
        {"Serv": "NMC.NetworkConfig",
         "Meth": "launchNetworkBackup",
         "Parm": '{"delay" : True}',
         "Lbox": True , "Wrep": False}
}

# Preset calls for prplOS devices
PRPL_PRESET_CALLS = {
    "Device Information":
        {"Serv": "Device.DeviceInfo.",
         "Meth": "Get",
         "Parm": "{}"},

    "Memory Status":
        {"Serv": "Device.DeviceInfo.MemoryStatus.",
         "Meth": "Get",
         "Parm": "{}"},

    "Temperature Status":
        {"Serv": "Device.DeviceInfo.TemperatureStatus.",
         "Meth": "Get",
         "Parm": "{}"},

    "Reboot History":
        {"Serv": "Device.DeviceInfo.Reboots.",
         "Meth": "Get",
         "Parm": "{}"},

    "Time":
        {"Serv": "Device.Time.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi Configuration":
        {"Serv": "Device.WiFi.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi Radios":
        {"Serv": "Device.WiFi.Radio.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi SSIDs":
        {"Serv": "Device.WiFi.SSID.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi Access Points":
        {"Serv": "Device.WiFi.AccessPoint.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi Link to the Livebox":
        {"Serv": "Device.WiFi.EndPoint.",
         "Meth": "Get",
         "Parm": "{}"},

    "Wifi Steering":
        {"Serv": "SSW.Steering.",
         "Meth": "Get",
         "Parm": "{}"},

    "Ethernet Interfaces":
        {"Serv": "Device.Ethernet.",
         "Meth": "Get",
         "Parm": "{}"},

    "IP Interfaces":
        {"Serv": "Device.IP.",
         "Meth": "Get",
         "Parm": "{}"},

    "Routing":
        {"Serv": "Device.Routing.",
         "Meth": "Get",
         "Parm": "{}"},

    "Bridging & Statistics":
        {"Serv": "Device.Bridging.",
         "Meth": "Get",
         "Parm": "{}"},

    "Logical Interfaces":
        {"Serv": "Device.Logical.",
         "Meth": "Get",
         "Parm": "{}"},

    "Firewall":
        {"Serv": "Device.Firewall.",
         "Meth": "Get",
         "Parm": "{}"},

    "Repeater Backhaul":
        {"Serv": "WLanManager.Repeater.",
         "Meth": "Get",
         "Parm": "{}"},

    "Pairing Status":
        {"Serv": "SAHPairing.",
         "Meth": "Get",
         "Parm": "{}"}
}


# ################################ IPv6 dialog ################################
class CallApiDialog(QtWidgets.QDialog):
    def __init__(self, api_registry, parent=None):
        super().__init__(parent)
        self.resize(650, 900)
        self._app = parent
        self._api = api_registry

        # Preset combo
        preset_label = QtWidgets.QLabel(lx("Preset"), objectName="presetLabel")
        self._preset_combo = QtWidgets.QComboBox(objectName="presetCombo")
        self.load_presets()
        self._preset_combo.activated.connect(self.preset_selected)

        # Service/Method box
        # prplOS devices have resource paths instead of services, and only a fixed set of methods
        if self._api._is_prpl:
            service_label = QtWidgets.QLabel(lx("Path"), objectName="pathLabel")
            self._service = QtWidgets.QLineEdit(objectName="path")
            method_label = QtWidgets.QLabel(lx("Method"), objectName="methodLabel")
            self._method = QtWidgets.QComboBox(objectName="prplMethod")
            self._method.addItems([METHOD_GET, METHOD_COMMAND])
        else:
            service_label = QtWidgets.QLabel(lx("Service"), objectName="serviceLabel")
            self._service = QtWidgets.QLineEdit(objectName="service")
            method_label = QtWidgets.QLabel(lx("Method"), objectName="methodLabel")
            self._method = QtWidgets.QLineEdit(objectName="method")

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(10)
        grid.addWidget(preset_label, 0, 0)
        grid.addWidget(self._preset_combo, 0, 1, 1, 3)
        grid.addWidget(service_label, 1, 0)
        grid.addWidget(self._service, 1, 1)
        grid.addWidget(method_label, 1, 2)
        grid.addWidget(self._method, 1, 3)

        # Parameters
        parameters_label = QtWidgets.QLabel(lx("Parameters (JSON):"), objectName="parametersLabel")
        self._parameters = QtWidgets.QTextEdit(objectName="parametersEdit")
        text_doc = QtGui.QTextDocument("{}")
        font = QtGui.QFont("Courier New", 9)
        text_doc.setDefaultFont(font)
        self._parameters.setDocument(text_doc)

        # Call button
        call_button = QtWidgets.QPushButton(lx("Call"), objectName="call")
        call_button.clicked.connect(self.call)
        call_button.setDefault(True)

        # Reply
        self._reply = QtWidgets.QTextEdit(objectName="replyEdit")

        # Button bar
        hbox = QtWidgets.QHBoxLayout()
        ok_button = QtWidgets.QPushButton(lx("OK"), objectName="ok")
        ok_button.clicked.connect(self.accept)
        hbox.addWidget(ok_button, 1, QtCore.Qt.AlignmentFlag.AlignRight)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.addLayout(grid, 0)
        vbox.addWidget(parameters_label, 0)
        vbox.addWidget(self._parameters, 1)
        vbox.addWidget(call_button, 1)
        vbox.addWidget(self._reply, 1)
        vbox.addLayout(hbox, 1)

        LmConfig.set_tooltips(self, "callapi")

        self.setWindowTitle(lx("Call APIs"))
        self.setModal(True)
        self.show()


    def load_presets(self):
        if self._api._is_prpl:
            self._presets = PRPL_PRESET_CALLS
        else:
            key = "Wrep" if self._api._is_repeater else "Lbox"
            self._presets = {p: c for p, c in PRESET_CALLS.items() if c[key]}
        preset_items = list(self._presets)
        self._preset_combo.addItems(preset_items)
        self._preset_combo.setCurrentIndex(-1)


    def preset_selected(self, index):
        preset = self._preset_combo.currentText()
        entry = self._presets.get(preset)
        if entry:
            mac = self._api._info.get_mac()
            self._service.setText(entry["Serv"].replace('[MAC]', mac))
            if self._api._is_prpl:
                self._method.setCurrentText(entry["Meth"])
            else:
                self._method.setText(entry["Meth"])
            self.set_parameters(entry["Parm"].replace('[MAC]', mac))


    def call(self):
        # Get service name
        service = self._service.text().strip()
        if not service:
            self.set_reply("You must specify a service name.")
            return

        # Get method name
        method = self._method.currentText() if self._api._is_prpl else self._method.text().strip()

        # Get parameters
        args_text = self._parameters.toPlainText().strip()
        args = None
        if args_text:
            try:
                args = json.loads(args_text)
            except Exception as e:
                self.set_reply("Parameters are not valid JSON.")
                return

        # Trigger the call
        self.set_reply("")
        self._app._task.start()
        try:
            d = self._api._session.request(service, method or None, args or None, timeout=30)
        except Exception as e:
            self.set_reply(str(e))
            return
        finally:
             self._app._task.end()

        # Display the reply
        try:
            reply = json.dumps(d, indent=2)
        except Exception as e:
            reply = f"Bad JSON: {d}."
        self.set_reply(reply)


    def set_parameters(self, text):
        self.set_document_field(self._parameters, text)


    def set_reply(self, text):
        self.set_document_field(self._reply, text)


    def set_document_field(self, field, text):
        text_doc = QtGui.QTextDocument(text)
        font = QtGui.QFont("Courier New", 9)
        text_doc.setDefaultFont(font)
        field.setDocument(text_doc)
