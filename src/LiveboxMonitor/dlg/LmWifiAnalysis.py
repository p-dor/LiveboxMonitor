### Livebox Monitor Wifi Analysis dialog ###

from enum import IntEnum

import pyqtgraph as pg

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmConfig, LmWifiAdvisor
from LiveboxMonitor.app.LmTableWidget import LmTableWidget, NumericSortItem
from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.app.LmWifiAdvisor import Advice
from LiveboxMonitor.lang.LmLanguages import get_wifi_analysis_label as lx, get_wifi_analysis_message as mx
from LiveboxMonitor.tools import LmTools

from LiveboxMonitor.__init__ import __version__


# ################################ VARS & DEFS ################################

# Networks list columns
class NetCol(IntEnum):
    SSID = 0
    AccessPoint = 1
    Channel = 2
    Bandwidth = 3
    Signal = 4
    Security = 5
    BSSID = 6

# Channels list columns
class ChanCol(IntEnum):
    Channel = 0
    Networks = 1
    Free = 2
    Score = 3
    Note = 4

# Progress setup
WAIT_ICON_SIZE = 72
WAIT_BAR_WIDTH = 340
PROGRESS_BAR_WIDTH = 110
PROGRESS_BAR_HEIGHT = 8

# Graph setup
GRAPH_MIN_SIGNAL = -100         # In dBm
GRAPH_MAX_SIGNAL = -10
GRAPH_MAX_LABELS = 12
GRAPH_LABEL_HEIGHT = 7          # Space used by a label, in dBm
GRAPH_LABEL_MAX_MOVE = 14       # Maximum distance between a label and its network, in dBm
GRAPH_5G_GAP = 28               # Unused channel numbers between 64 and 100, minus a margin
OWNER_COLORS = ["tx", "rx", "muted"]    # This device, other own access points, neighbours

# Sort value of own access points which are not received
NOT_RECEIVED = -999


# ################################ Scan task ################################
class WifiScanSignals(QtCore.QObject):
    _progress = QtCore.pyqtSignal(str)
    _completed = QtCore.pyqtSignal(dict)
    _failed = QtCore.pyqtSignal(str)


### Task scanning all radio bands of a device, as it takes several seconds per band
class WifiScanTask(QtCore.QRunnable):
    ### access_points is a list of (name, API registry or None if not signed, MAC address), starting with the device to analyse
    def __init__(self, signals, access_points):
        super().__init__()
        self._signals = signals
        self._access_points = access_points


    def run(self):
        result = None
        try:
            result = self.scan()
        except Exception as e:      # Whatever happens the dialog must not wait forever
            LmTools.error(str(e))
            error = str(e)
        try:
            if result:
                self._signals._completed.emit(result)
            else:
                self._signals._failed.emit(error)
        except RuntimeError as e:   # Dialog deleted meanwhile, application is closing
            LmTools.error(str(e))


    ### Scan all radio bands
    def scan(self):
        api = self._access_points[0][1]
        networks = {}
        errors = {}
        radios = [r for r in api._wifiscan.get_radios()[0] if r["Enable"]]
        for i, r in enumerate(radios, start=1):
            self._signals._progress.emit(lx("Scanning {0} band ({1}/{2})...").format(r["Name"], i, len(radios)))
            try:
                networks[r["Key"]], error = api._wifiscan.scan(r["Key"])
            except Exception as e:
                error = str(e)
            if error:
                errors[r["Key"]] = error

        # Setups must be read after the scan as channels & scores can change meanwhile
        self._signals._progress.emit(lx("Reading channels of your access points..."))
        access_points = self.load_access_points()
        radios = access_points[0]["Radios"]
        free_time = {}
        for r in radios:
            if r["Enable"] and not any(s["Score"] for s in r["Scores"]):
                try:
                    free_time[r["Key"]] = api._wifiscan.get_free_time(r["Key"])
                except Exception as e:
                    LmTools.error(str(e))

        return {"Radios": radios, "Networks": networks, "Errors": errors, "FreeTime": free_time, "AccessPoints": access_points}


    ### Get radios and networks of all own access points, the first one is mandatory
    def load_access_points(self):
        access_points = []
        for name, api, _ in self._access_points:
            if api is None:
                continue
            try:
                radios, networks = api._wifiscan.get_radios()
            except Exception as e:
                if not access_points:
                    raise
                LmTools.error(str(e))
                continue
            if not api._is_repeater:
                try:
                    networks += api._wifiscan.get_guest_networks()
                except Exception as e:
                    LmTools.error(str(e))
            access_points.append({"Name": name, "Radios": radios, "Networks": networks})
        return access_points


# ################################ Wifi Analysis dialog ################################
class WifiAnalysisDialog(QtWidgets.QDialog):
    ### access_points is a list of (name, API registry or None if not signed, MAC address), starting with the device to analyse
    ### linked is the names of the repeaters connected by Wifi
    def __init__(self, parent, access_points, linked):
        super().__init__(parent)
        self.resize(1040, 720)
        self.setMinimumSize(800, 600)

        self._app = parent
        self._access_points = access_points
        self._name = access_points[0][0]
        self._linked = linked
        self._follow = self._name in linked     # The device to analyse is itself connected by Wifi
        self._own_networks = {}                 # Own access point name & radio by BSSID
        self._own_ssids = set()
        self._networks = {}                     # Networks by radio then BSSID, accumulated over the scans
        self._result = None                     # Last scan result
        self._pages = {}                        # Page by radio key
        self._selection = None                  # Radio and channel to configure
        self._scanning = False
        self._signals = WifiScanSignals()
        self._signals._progress.connect(self.scan_progress)
        self._signals._completed.connect(self.scan_completed)
        self._signals._failed.connect(self.scan_failed)

        self._band_tabs = QtWidgets.QTabWidget(objectName="bandTabs")
        self._band_tabs.currentChanged.connect(self.update_buttons)

        # Page displayed until the first results are available
        self._wait_page = QtWidgets.QWidget()
        wait_icon = QtWidgets.QLabel()
        wait_icon.setPixmap(LmTheme.svg_pixmap("radar", "tx", WAIT_ICON_SIZE))
        self._wait_title = QtWidgets.QLabel()
        font = self._wait_title.font()
        font.setBold(True)
        font.setPointSizeF(font.pointSizeF() * 1.3)
        self._wait_title.setFont(font)
        self._wait_text = QtWidgets.QLabel()
        self._wait_text.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self._wait_text.setWordWrap(True)
        self._wait_bar = self.create_progress_bar(WAIT_BAR_WIDTH)
        self._wait_hint = QtWidgets.QLabel(mx("This takes a few seconds per radio band, please wait.\nYour Wifi network remains available.", "waitHint"))
        self._wait_hint.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self._wait_hint.setStyleSheet(LmTheme.text_style("muted"))
        wait_box = QtWidgets.QVBoxLayout(self._wait_page)
        wait_box.setSpacing(16)
        wait_box.addStretch(2)
        for w in (wait_icon, self._wait_title, self._wait_bar):
            wait_box.addWidget(w, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)
        wait_box.addWidget(self._wait_text, 0)
        wait_box.addWidget(self._wait_hint, 0)
        wait_box.addStretch(3)

        self._stack = QtWidgets.QStackedWidget()
        self._stack.addWidget(self._wait_page)
        self._stack.addWidget(self._band_tabs)

        # Progress when results are already displayed
        self._progress_bar = self.create_progress_bar(PROGRESS_BAR_WIDTH)
        self._status = QtWidgets.QLabel("", objectName="status")
        self._status.setWordWrap(True)

        self._scan_button = QtWidgets.QPushButton(lx("Scan Again"), objectName="refresh")
        self._scan_button.clicked.connect(self.start_scan)
        self._export_button = QtWidgets.QPushButton(lx("Export..."), objectName="export")
        self._export_button.clicked.connect(self.export_button_click)
        self._config_button = QtWidgets.QPushButton(lx("Wifi Configuration..."), objectName="wifiConfig")
        self._config_button.clicked.connect(self.config_button_click)
        ok_button = QtWidgets.QPushButton(lx("OK"), objectName="ok")
        ok_button.clicked.connect(self.reject)
        ok_button.setDefault(True)

        button_bar = QtWidgets.QHBoxLayout()
        button_bar.setSpacing(10)
        button_bar.addWidget(self._scan_button)
        button_bar.addWidget(self._export_button)
        button_bar.addWidget(self._progress_bar)
        button_bar.addWidget(self._status, 1)
        button_bar.addWidget(self._config_button)
        button_bar.addWidget(ok_button)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.setSpacing(12)
        vbox.addWidget(self._stack, 1)
        vbox.addLayout(button_bar, 0)

        LmConfig.set_tooltips(self, "wanalysis")

        self.setWindowTitle(lx("Wifi Analysis - {}").format(self._name))
        self.setModal(True)
        self.start_scan()
        self.show()


    ### Get the radio and the channel to configure, channel is None if there is nothing to change, None if not requested
    def get_selection(self):
        return self._selection


    ### Start scanning, in background
    def start_scan(self):
        self.set_scanning(True)
        self._wait_title.setText(lx("Scanning the Wifi networks around {}").format(self._name))
        self.scan_progress("")
        QtCore.QThreadPool.globalInstance().start(WifiScanTask(self._signals, self._access_points))


    ### Create a progress bar without any end
    @staticmethod
    def create_progress_bar(width):
        bar = QtWidgets.QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        bar.setFixedSize(width, PROGRESS_BAR_HEIGHT)
        bar.setStyleSheet(f"QProgressBar {{ background: {LmTheme.Colors['sched_line']}; border: 0; border-radius: 4px; }}"
                          f"QProgressBar::chunk {{ background: {LmTheme.Colors['tx']}; border-radius: 4px; }}")
        return bar


    ### Display or not that a scan is running
    def set_scanning(self, scanning):
        self._scanning = scanning
        self._scan_button.setEnabled(not scanning)
        self._wait_bar.setVisible(scanning)
        self._wait_hint.setVisible(scanning)
        self._progress_bar.setVisible(scanning and (self._result is not None))
        self.update_buttons()


    ### Display a message, in the middle of the dialog if there is no result yet
    def display_message(self, text, style=""):
        label, other = (self._wait_text, self._status) if self._result is None else (self._status, self._wait_text)
        label.setText(text)
        label.setStyleSheet(style)
        other.setText("")


    ### The scan goes to another step
    def scan_progress(self, text):
        self.display_message(text)


    ### Nothing could be read
    def scan_failed(self, error):
        self.set_scanning(False)
        self._wait_title.setText(lx("No result"))
        self.display_message(mx("The scan failed: {}", "scanErr").format(error), LmTheme.text_style("error"))


    ### All radio bands have been scanned
    def scan_completed(self, result):
        self._result = result
        self.display_message("")
        for a in result["AccessPoints"]:
            radios = {r["Key"]: r for r in a["Radios"]}
            for n in a["Networks"]:
                self._own_networks[n["BSSID"]] = (a["Name"], radios.get(n["Radio"]))
                if n["SSID"]:
                    self._own_ssids.add(n["SSID"])

        for radio in result["Radios"]:
            key = radio["Key"]
            networks = self._networks.setdefault(key, {})
            for n in result["Networks"].get(key, []):       # A scan can miss networks found by a previous one
                owner = self.get_owner(n)
                if owner:
                    n["Owner"] = owner
                n["ScanChannel"] = n["Channel"]
                networks[n["BSSID"]] = n
            for n in networks.values():
                self.update_own_channel(n)

            page = self._pages.get(key)
            if page is None:
                page = WifiBandPage(self._app, self._name)
                self._pages[key] = page
                self._band_tabs.addTab(page, radio["Name"])
            error = result["Errors"].get(key)
            received = list(networks.values())
            analysis = LmWifiAdvisor.analyse(radio, received, result["FreeTime"].get(key, {}),
                                             self._linked, self._follow, bool(networks) or not error)
            page.load(radio, received, self.get_not_received(radio, networks) if radio["Enable"] else [], analysis, error)
        self._stack.setCurrentWidget(self._band_tabs)
        self.set_scanning(False)


    ### Get name of the own access point providing a network, None if it is a neighbour
    def get_owner(self, network):
        bssid = network["BSSID"]
        if bssid in self._own_networks:
            return self._own_networks[bssid][0]
        for name, api, mac in self._access_points:      # Repeaters not signed - only first & last bytes differ from the MAC address
            if (api is None) and (mac.upper()[3:14] == bssid[3:14]):
                return name
        return lx("Same network") if network["SSID"] in self._own_ssids else None


    ### Use the current channel of an own access point instead of the scanned one, as it can have changed just after
    def update_own_channel(self, network):
        radio = self._own_networks.get(network["BSSID"], (None, None))[1]
        if radio and radio["Channel"] and (radio["Channel"] != network["Channel"]):
            start, end = LmWifiAdvisor.get_radio_range(radio)
            network.update(Channel=radio["Channel"], Centre=(start + end) / 2, Bandwidth=radio["Bandwidth"])


    ### Get the networks of own access points which are not received from the device on a radio band, one per access point
    def get_not_received(self, radio, networks):
        received = {n.get("Owner") for n in networks.values()}
        not_received = []
        for a in self._result["AccessPoints"][1:]:
            other = next((r for r in a["Radios"] if (r["Band"] == radio["Band"]) and r["Enable"]), None)
            if other and (a["Name"] not in received):
                n = next((n for n in a["Networks"] if n["Radio"] == other["Key"]), None)
                if n:
                    not_received.append({"SSID": n["SSID"], "BSSID": n["BSSID"], "Owner": a["Name"], "Channel": other["Channel"],
                                         "Bandwidth": other["Bandwidth"], "RSSI": None, "Security": ""})
        return not_received


    ### Update buttons state
    def update_buttons(self):
        ready = (not self._scanning) and (self._result is not None)
        self._export_button.setEnabled(ready)
        self._config_button.setEnabled(ready and (self._band_tabs.currentWidget() is not None))


    ### Click on configuration button - the configuration dialog has to be opened by the caller once this one is closed
    def config_button_click(self):
        page = self._band_tabs.currentWidget()
        if page is not None:
            self._selection = (page._radio["Key"], page._analysis["Best"])
            self.accept()


    ### Click on export button
    def export_button_click(self):
        file_name = QtWidgets.QFileDialog.getSaveFileName(self, lx("Save File"), lx("Wifi Analysis - {}").format(self._name) + ".txt", "*.txt")[0]
        if not file_name:
            return

        info = self._access_points[0][1]._info
        try:
            version = info.get_software_version()
        except Exception as e:
            LmTools.error(str(e))
            version = "?"
        lines = [f"LiveboxMonitor {__version__} - {self.windowTitle()}", f"{info.get_model_name()} - {version}"]
        for page in self._pages.values():
            lines += page.get_report()
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except OSError as e:
            LmTools.error(str(e))
            self._app.display_error(mx("Cannot create the file.", "createFileErr"))


# ################################ Radio band page ################################
class WifiBandPage(QtWidgets.QWidget):
    def __init__(self, app, name):
        super().__init__()

        self._name = name
        self._radio = None
        self._networks = []         # Networks received by the device
        self._not_received = []     # Networks of own access points which are not received
        self._analysis = None
        self._curves = {}           # Graph curves by BSSID

        # Advice
        self._advice = QtWidgets.QLabel(objectName="advice")
        self._advice.setWordWrap(True)
        font = self._advice.font()
        font.setBold(True)
        self._advice.setFont(font)
        self._notes = QtWidgets.QLabel(objectName="notes")
        self._notes.setWordWrap(True)
        self._summary = QtWidgets.QLabel(objectName="summary")
        self._summary.setWordWrap(True)

        # Graph
        self._graph = pg.PlotWidget(objectName="graph")
        self._graph.setMinimumHeight(180)
        self._graph.setBackground(None)
        self._graph.setStyleSheet("background: transparent;")
        self._graph.setMouseEnabled(False, False)
        self._graph.setMenuEnabled(False)
        self._graph.hideButtons()
        self._graph.showGrid(y=True, alpha=0.2)
        # To inhibit useless "skipping QEventPoint" logs on MacOS when moving the mouse on graphs
        self._graph.viewport().setAttribute(QtCore.Qt.WidgetAttribute.WA_AcceptTouchEvents, False)
        for axis_name in ("left", "bottom"):
            axis = self._graph.getAxis(axis_name)
            axis.enableAutoSIPrefix(False)
            axis.setPen(LmTheme.color("muted"))
            axis.setTextPen(LmTheme.color("muted"))
        self._graph.setLabel("left", lx("Signal (dBm)"), color=LmTheme.Colors["muted"])
        self._graph.setLabel("bottom", lx("Channel"), color=LmTheme.Colors["muted"])
        self._graph.scene().sigMouseMoved.connect(self.graph_mouse_move)

        # Legend
        legend = QtWidgets.QHBoxLayout()
        legend.setSpacing(6)
        legend.addStretch(1)
        for color, text in zip(OWNER_COLORS, (lx("Current channel ({})").format(name), lx("Your other access points"), lx("Neighbours"))):
            mark = QtWidgets.QLabel()
            pixmap = QtGui.QPixmap(12, 12)
            pixmap.fill(LmTheme.color(color))
            mark.setPixmap(pixmap)
            legend.addWidget(mark)
            legend.addWidget(QtWidgets.QLabel(text))
            legend.addSpacing(14)
        legend.addStretch(1)

        # Networks list
        self._net_list = LmTableWidget(objectName="networksList")
        self._net_list.set_columns({NetCol.SSID: [lx("Network"), 130, "net_SSID"],
                                    NetCol.AccessPoint: [lx("Access Point"), 110, "net_AccessPoint"],
                                    NetCol.Channel: [lx("Channel"), 55, "net_Channel"],
                                    NetCol.Bandwidth: [lx("Width"), 60, "net_Bandwidth"],
                                    NetCol.Signal: [lx("Signal"), 72, "net_Signal"],
                                    NetCol.Security: [lx("Security"), 110, "net_Security"],
                                    NetCol.BSSID: [lx("BSSID"), 125, "net_BSSID"]})
        self._net_list.set_header_resize([NetCol.SSID])
        self._net_list.set_standard_setup(app)
        self._net_list.sortItems(NetCol.Signal, QtCore.Qt.SortOrder.DescendingOrder)
        self._net_list.itemSelectionChanged.connect(self.network_selected)

        # Channels list
        self._chan_list = LmTableWidget(objectName="channelsList")
        self._chan_list.set_columns({ChanCol.Channel: [lx("Channel"), 55, "chan_Channel"],
                                     ChanCol.Networks: [lx("Networks"), 65, "chan_Networks"],
                                     ChanCol.Free: [lx("Free"), 50, "chan_Free"],
                                     ChanCol.Score: [lx("Score"), 50, "chan_Score"],
                                     ChanCol.Note: [lx("Note"), 80, "chan_Note"]})
        self._chan_list.set_header_resize([ChanCol.Note])
        self._chan_list.set_standard_setup(app, allow_sel=False, allow_sort=False)

        lists_box = QtWidgets.QHBoxLayout()
        lists_box.setSpacing(10)
        lists_box.addWidget(self._net_list, 5)
        lists_box.addWidget(self._chan_list, 3)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.setSpacing(8)
        vbox.addWidget(self._advice, 0)
        vbox.addWidget(self._notes, 0)
        vbox.addWidget(self._summary, 0)
        vbox.addWidget(self._graph, 3)
        vbox.addLayout(legend, 0)
        vbox.addLayout(lists_box, 2)

        LmConfig.set_tooltips(self, "wanalysis")


    ### Load the results of a scan
    def load(self, radio, networks, not_received, analysis, error):
        self._radio = radio
        self._networks = networks
        self._not_received = not_received
        self._analysis = analysis

        text, color = self.get_advice_text()
        self._advice.setText(text)
        self._advice.setStyleSheet(LmTheme.text_style(color))
        notes = self.get_notes(error)
        self._notes.setText("\n".join(notes))
        self._notes.setVisible(bool(notes))
        self._summary.setText(self.get_summary())

        self.load_networks()
        self.load_channels()
        self.load_graph()


    ### Get the advice text and its color
    def get_advice_text(self):
        channel = self._radio["Channel"]
        best = self._analysis["Best"]
        auto = self._radio["Auto"]
        match self._analysis["Advice"]:
            case Advice.OFF:
                return mx("This radio band is disabled.", "off"), "muted"
            case Advice.FOLLOW:
                return mx("This repeater is connected by Wifi: on this band it uses the channel of the Livebox, which is where it has to be changed.",
                          "follow"), "text"
            case Advice.OK if auto:
                return mx("Nothing to change: the channel is selected automatically and channel {} is a good choice.",
                          "okAuto").format(channel), "ok"
            case Advice.OK:
                return mx("Nothing to change: channel {} is a good choice.", "ok").format(channel), "ok"
            case Advice.BETTER if auto:
                return mx("Channel {0} looks clearly better than channel {1}. The channel is selected automatically, so it should change by itself. "
                          "If it does not, you can select channel {0} in the Wifi configuration, but it will no longer adapt to your neighbours.",
                          "betterAuto").format(best, channel), "warn"
            case Advice.BETTER:
                return mx("Channel {0} looks clearly better than channel {1}.", "better").format(best, channel), "warn"
            case Advice.OVERLAP:
                return mx("Channel {1} overlaps its neighbours, only channels 1, 6 and 11 do not overlap each other. Channel {0} looks the best one.",
                          "overlap").format(best, channel), "warn"
        return mx("Not enough information to give an advice.", "unknown"), "muted"


    ### Get additional notes
    def get_notes(self, error):
        notes = []
        if error:
            notes.append(mx("The scan failed, the list of networks can be incomplete or outdated: {}", "scanPartial").format(error))
        if self._analysis["Advice"] in (Advice.OFF, Advice.FOLLOW):
            return notes

        best = next((c for c in self._analysis["Candidates"] if c["Channel"] == self._analysis["Best"]), None)
        if best and best["Radar"]:
            notes.append(mx("Channels 52 to 144 are shared with radars: the band is unavailable for at least one minute when selecting them, "
                            "and the channel changes if a radar is detected.", "radar"))
        if self._analysis["Conflicts"]:
            notes.append(mx("Also using this channel with a strong signal: {}.", "conflicts").format(", ".join(self._analysis["Conflicts"])))
        if (self._radio["Band"] == 2) and (self._radio["Bandwidth"] > 20) and any("Owner" not in n for n in self._networks):
            notes.append(mx("This band is set to {} MHz and disturbs most of the other networks: 20 MHz is recommended.",
                            "wide").format(self._radio["Bandwidth"]))
        if self._analysis["Estimated"] and self._analysis["Candidates"]:
            notes.append(mx("The scores are estimated from the networks found and the measured occupation, as the device does not provide usable ones.",
                            "estimated"))
        return notes


    ### Get the current state of the radio band
    def get_summary(self):
        r = self._radio
        if not r["Enable"]:
            return ""
        items = [lx("Channel {} (automatic)" if r["Auto"] else "Channel {} (fixed)").format(r["Channel"]), f"{r['Bandwidth']} MHz"]
        if r["Load"] is not None:
            items.append(lx("Load: {}%").format(r["Load"]))
        if r["Interference"] is not None:
            items.append(lx("Interference: {}%").format(r["Interference"]))
        if r["Noise"]:
            items.append(lx("Noise: {} dBm").format(r["Noise"]))
        last_change = LmTools.livebox_timestamp(r["LastChange"]) if r["LastChange"] else None
        if r["Auto"] and last_change:
            items.append(lx("Last channel change: {}").format(last_change.strftime(lx("%m/%d %H:%M"))))
        return "   •   ".join(items)


    ### Load the networks list
    def load_networks(self):
        self._net_list.blockSignals(True)
        self._net_list.setSortingEnabled(False)
        self._net_list.setRowCount(0)
        for i, n in enumerate(self._networks + self._not_received):
            self._net_list.insertRow(i)
            self._net_list.setItem(i, NetCol.SSID, QtWidgets.QTableWidgetItem(n["SSID"] or lx("(hidden)")))
            self._net_list.setItem(i, NetCol.AccessPoint, QtWidgets.QTableWidgetItem(n.get("Owner", "")))
            self._net_list.setItem(i, NetCol.Channel, self.numeric_item(str(n["Channel"]), n["Channel"]))
            self._net_list.setItem(i, NetCol.Bandwidth, self.numeric_item(f"{n['Bandwidth']} MHz", n["Bandwidth"]))
            if n["RSSI"] is None:
                item = self.numeric_item(lx("Not received"), NOT_RECEIVED)
                item.setToolTip(mx("This access point is one of yours, but it is not received from {}: it is probably too far away to disturb it.",
                                   "notReceived").format(self._name))
            else:
                item = self.numeric_item(f"{n['RSSI']} dBm", n["RSSI"])
            self._net_list.setItem(i, NetCol.Signal, item)
            self._net_list.setItem(i, NetCol.Security, QtWidgets.QTableWidgetItem(n["Security"]))
            self._net_list.setItem(i, NetCol.BSSID, QtWidgets.QTableWidgetItem(n["BSSID"]))
        self._net_list.setSortingEnabled(True)
        self._net_list.blockSignals(False)


    ### Load the channels list
    def load_channels(self):
        self._chan_list.setRowCount(0)
        for i, c in enumerate(self._analysis["Candidates"]):
            self._chan_list.insertRow(i)
            self._chan_list.setItem(i, ChanCol.Channel, self.numeric_item(str(c["Channel"]), c["Channel"]))
            self._chan_list.setItem(i, ChanCol.Networks, self.numeric_item(str(c["Networks"]), c["Networks"]))
            self._chan_list.setItem(i, ChanCol.Free, self.numeric_item("?" if c["Free"] is None else f"{c['Free']}%", c["Free"]))
            self._chan_list.setItem(i, ChanCol.Score, self.numeric_item(self.get_score_text(c), c["Value"]))
            self._chan_list.setItem(i, ChanCol.Note, QtWidgets.QTableWidgetItem(self.get_channel_note(c)))
            if c["Current"]:
                font = self._chan_list.item(i, ChanCol.Channel).font()
                font.setBold(True)
                for col in ChanCol:
                    self._chan_list.item(i, col).setFont(font)


    ### Create an item for a number, aligned to the right
    @staticmethod
    def numeric_item(text, value):
        item = NumericSortItem(text)
        item.setData(QtCore.Qt.ItemDataRole.UserRole, value)
        item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
        return item


    ### Get the displayed score of a channel
    def get_score_text(self, candidate):
        if not candidate["Usable"] and self._analysis["Estimated"]:
            return "-"
        return f"~{candidate['Value']}" if self._analysis["Estimated"] else str(candidate["Value"])


    ### Get the note of a channel
    @staticmethod
    def get_channel_note(candidate):
        notes = []
        if candidate["Current"]:
            notes.append(lx("Current"))
        if candidate["Weather"]:
            notes.append(lx("Weather radars"))
        elif candidate["Radar"]:
            notes.append(lx("Radars"))
        if not (candidate["Usable"] or candidate["Weather"]):
            notes.append(lx("Not usable"))
        return ", ".join(notes)


    ### Get position of a channel in the graph
    def get_position(self, channel):
        return channel - GRAPH_5G_GAP if (self._radio["Band"] == 5) and (channel > 80) else channel


    ### Draw the graph
    def load_graph(self):
        self._graph.clear()
        self._curves = {}
        radio = self._radio

        # Axis
        channels = radio["Channels"] or [c["Channel"] for c in self._analysis["Candidates"]] or [radio["Channel"]]
        start = self.get_position(min(channels)) - 4
        end = self.get_position(max(channels)) + 4
        step = -(-len(channels) // 24)      # Otherwise labels would overlap
        self._graph.getAxis("bottom").setTicks([[(self.get_position(c), str(c)) for c in channels[::step]]])
        self._graph.setXRange(start, end, padding=0)
        self._graph.setYRange(GRAPH_MIN_SIGNAL, GRAPH_MAX_SIGNAL, padding=0)

        # Channels used by the device
        if radio["Enable"]:
            first, last = LmWifiAdvisor.get_radio_range(radio)
            offset = self.get_position(radio["Channel"]) - radio["Channel"]
            color = LmTheme.color(OWNER_COLORS[0])
            brush = QtGui.QColor(color)
            brush.setAlpha(45)
            region = pg.LinearRegionItem((first + offset, last + offset), movable=False, brush=brush, pen=pg.mkPen(color, width=1))
            region.setZValue(-10)
            self._graph.addItem(region)
            text = pg.TextItem(lx("Channel {}").format(radio["Channel"]), color=LmTheme.color("text"), anchor=(0.5, 0))
            self._graph.addItem(text, ignoreBounds=True)
            text.setPos((first + last) / 2 + offset, GRAPH_MAX_SIGNAL)

        # Networks, strongest last to be on top
        labels = []
        for n in sorted(self._networks, key=lambda n: n["RSSI"]):
            x = self.get_position(n["Centre"])
            half = n["Bandwidth"] / 10
            curve = pg.PlotDataItem([x - half, x - half * 0.85, x + half * 0.85, x + half],
                                    [GRAPH_MIN_SIGNAL, n["RSSI"], n["RSSI"], GRAPH_MIN_SIGNAL],
                                    fillLevel=GRAPH_MIN_SIGNAL, antialias=True)
            self._curves[n["BSSID"]] = (curve, n)
            self.set_curve_style(curve, n, False)
            self._graph.addItem(curve)
            labels.insert(0, (x, n))

        # Labels of the strongest networks, moved up if needed to not overlap
        placed = []
        width = (end - start) / 7
        background = self.palette().color(QtGui.QPalette.ColorRole.Window)
        background.setAlpha(170)
        for x, n in labels[:GRAPH_MAX_LABELS]:
            y = n["RSSI"]
            while any((abs(x - px) < width) and (abs(y - py) < GRAPH_LABEL_HEIGHT) for px, py in placed):
                y += 1
            if (y > GRAPH_MAX_SIGNAL - (2 * GRAPH_LABEL_HEIGHT)) or (y > n["RSSI"] + GRAPH_LABEL_MAX_MOVE):
                continue
            placed.append((x, y))
            text = pg.TextItem(self.get_network_name(n), color=LmTheme.color("text"), anchor=(0.5, 1), fill=background)
            text.setZValue(10)
            self._graph.addItem(text, ignoreBounds=True)
            text.setPos(x, y)


    ### Get the name of a network in the graph, truncated if too long
    @staticmethod
    def get_network_name(network):
        name = network.get("Owner") or network["SSID"] or lx("(hidden)")
        return name if len(name) <= 20 else name[:19] + "…"


    ### Set style of a network in the graph
    @staticmethod
    def set_curve_style(curve, network, selected):
        color = LmTheme.color(OWNER_COLORS[1 if network.get("Owner") else 2])
        brush = QtGui.QColor(color)
        brush.setAlpha(110 if selected else 35)
        curve.setPen(pg.mkPen(color, width=4 if selected else 2))
        curve.setBrush(brush)


    ### Highlight the selected network in the graph
    def network_selected(self):
        row = self._net_list.currentRow() if self._net_list.selectedItems() else -1
        bssid = self._net_list.item(row, NetCol.BSSID).text() if row >= 0 else None
        for key, (curve, network) in self._curves.items():
            self.set_curve_style(curve, network, key == bssid)


    ### Display details of the networks under the mouse
    def graph_mouse_move(self, position):
        if self._radio is None:
            return
        view = self._graph.getPlotItem().getViewBox()
        text = ""
        if view.sceneBoundingRect().contains(position):
            p = view.mapSceneToView(position)
            found = [n for n in self._networks
                     if (abs(p.x() - self.get_position(n["Centre"])) <= n["Bandwidth"] / 10) and (GRAPH_MIN_SIGNAL <= p.y() <= n["RSSI"])]
            found.sort(key=lambda n: -n["RSSI"])
            text = "\n".join(lx("{0}: channel {1}, {2} MHz, {3} dBm").format(
                " - ".join(t for t in (n["SSID"] or lx("(hidden)"), n.get("Owner")) if t), n["Channel"], n["Bandwidth"], n["RSSI"]) for n in found[:8])
        if text:
            QtWidgets.QToolTip.showText(QtGui.QCursor.pos(), text, self._graph)
        else:
            QtWidgets.QToolTip.hideText()


    ### Get a text report
    def get_report(self):
        lines = ["", f"=== {self._radio['Name']} ===", self._advice.text()]
        lines += [t for t in (self._notes.text(), self._summary.text()) if t]
        for table in (self._chan_list, self._net_list):
            cols = range(table.columnCount())
            rows = [[table.horizontalHeaderItem(c).text() for c in cols]]
            rows += [[table.item(r, c).text() for c in cols] for r in range(table.rowCount())]
            widths = [max(len(r[c]) for r in rows) for c in cols]
            lines.append("")
            lines += ["  ".join(t.ljust(w) for t, w in zip(r, widths)).rstrip() for r in rows]
        lines += ["", *(f"{n['Owner']}: scan = {n['ScanChannel']}, device = {n['Channel']}" for n in self._networks if n["ScanChannel"] != n["Channel"])]
        return lines
