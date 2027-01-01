### Livebox Monitor dashboard tab module ###

import datetime
import math
import time

from PyQt6 import QtCore, QtGui, QtWidgets
import pyqtgraph as pg

from LiveboxMonitor.app import LmConfig, LmNotif, LmQtTools
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.app.LmThread import LmThread
from LiveboxMonitor.tabs.LmDeviceListTab import DevCol
from LiveboxMonitor.tabs.LmGraphTab import DCFG_STAT_FREQUENCY, UNIT_FACTOR_BITS, UNIT_FACTOR_BYTES
from LiveboxMonitor.tabs.LmPhoneTab import LmPhone
from LiveboxMonitor.tabs.LmRepeaterTab import LmRepeater
from LiveboxMonitor.lang.LmLanguages import get_dashboard_label as lx
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Tab name
TAB_NAME = "dashboardTab"

# Static Config
CHECK_FREQUENCY = 60000     # 1mn - frequency of the checks for all what is not notified by Livebox events, in ms
UPDATE_DELAY = 200          # Delay to update the screen once for a series of changes, in ms
FULL_CHECK_AGE = 600        # Reload everything when coming back to the tab after that time, in seconds
SLEEP_DETECTION = 180       # Time without check after which the computer is considered to have slept, in seconds
TRAFFIC_WINDOW = 3600       # Time window of the traffic graph, in seconds
TRAFFIC_MAX_GAP = 300       # Ignore the rate computed between two samples if too far from each other, in seconds
RATE_MAX_AGE = 90           # Time after which the last known rate of a device is no longer relevant, in seconds
NEW_DEVICE_DAYS = 7         # Nb of days during which a device is considered as new
FIRMWARE_CHANGE_DAYS = 7    # Nb of days during which a firmware change is signaled, from its first display
SAME_DEVICE_GAP = 3600      # Livebox & computer clocks max difference to consider same first connection, in seconds
MAX_JOURNAL = 200           # Max nb of events to remember
MAX_EVENTS = 50             # Max nb of events to display
MAX_ACTIVE_DEVICES = 4      # Nb of most active devices to display

# Journal event type for missed calls, in addition to the notification ones
TYPE_CALL = "Call"

# Row cells sizes
ROW_ICON_SIZE = 18
ROW_SPACING = 5


# ################################ Text cell ################################
# Single line text shortened if too long, with optional second line and badge style
class DashboardText(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = ""
        self._details = ""
        self._color = "text"
        self._badge = None          # Theme color name of the badge background, None if no badge
        self._align = QtCore.Qt.AlignmentFlag.AlignLeft
        self._shrinkable = False
        self._details_font = QtGui.QFont(self.font())
        self._details_font.setPointSizeF(max(self.font().pointSizeF() * 0.88, 6))


    ### Set content
    def set_content(self, text, details="", color="text", badge=None):
        if (text, details, color, badge) != (self._text, self._details, self._color, self._badge):
            self._text = text
            self._details = details
            self._color = color
            self._badge = badge
            self.updateGeometry()
            self.update()


    ### Compute sizes
    def sizeHint(self):
        metrics = self.fontMetrics()
        width = metrics.horizontalAdvance(self._text)
        height = metrics.height()
        if self._badge:
            width += height
            height += 2
        if self._details:
            details_metrics = QtGui.QFontMetrics(self._details_font)
            width = max(width, details_metrics.horizontalAdvance(self._details))
            height += details_metrics.height()
        return QtCore.QSize(width + 2, height)


    def minimumSizeHint(self):
        size = self.sizeHint()
        if self._shrinkable:
            size.setWidth(min(size.width(), 40))
        return size


    ### Display the full text as a tooltip if it is shortened
    def event(self, event):
        if (event.type() == QtCore.QEvent.Type.ToolTip) and (self.sizeHint().width() > self.width()):
            text = f"{self._text}\n{self._details}" if self._details else self._text
            QtWidgets.QToolTip.showText(event.globalPos(), text, self)
            return True
        return super().event(event)


    ### Draw content
    def paintEvent(self, event):
        if not self._text:
            return

        painter = QtGui.QPainter(self)
        metrics = self.fontMetrics()
        elide = QtCore.Qt.TextElideMode.ElideRight
        align = self._align | QtCore.Qt.AlignmentFlag.AlignVCenter
        rect = self.rect()
        color = LmTheme.color(self._color)

        if self._badge:
            height = metrics.height() + 2
            width = min(metrics.horizontalAdvance(self._text) + metrics.height(), rect.width())
            badge = QtCore.QRectF(0, (rect.height() - height) / 2, width, height)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(LmTheme.color(self._badge))
            painter.drawRoundedRect(badge, height / 2, height / 2)
            painter.setPen(color)
            painter.drawText(badge, QtCore.Qt.AlignmentFlag.AlignCenter, self._text)
        elif self._details:
            details_metrics = QtGui.QFontMetrics(self._details_font)
            top = (rect.height() - metrics.height() - details_metrics.height()) // 2
            line = QtCore.QRect(0, top, rect.width(), metrics.height())
            painter.setPen(color)
            painter.drawText(line, align, metrics.elidedText(self._text, elide, rect.width()))
            line = QtCore.QRect(0, top + metrics.height(), rect.width(), details_metrics.height())
            painter.setFont(self._details_font)
            painter.setPen(LmTheme.color("muted"))
            painter.drawText(line, align, details_metrics.elidedText(self._details, elide, rect.width()))
        else:
            painter.setPen(color)
            painter.drawText(rect, align, metrics.elidedText(self._text, elide, rect.width()))
        painter.end()


# ################################ Rows of cells ################################
# Widgets are reused when the content changes, so the scroll position is kept and there is no blinking
class DashboardRows(QtWidgets.QWidget):
    _row_double_clicked = QtCore.pyqtSignal(str)    # Key of the row

    # Columns is a string with one character per column: I=Icon, T=Text taking all the space, L=Left text, R=Right text
    def __init__(self, columns, spacing=ROW_SPACING, parent=None):
        super().__init__(parent)
        self._columns = columns
        self._rows = []
        self._keys = []             # Row keys, None if a row has no double click action
        self._pressed_key = None
        self._empty_label = QtWidgets.QLabel()
        self._empty_label.setStyleSheet(LmTheme.text_style("muted"))
        self._empty_label.hide()

        self._grid = QtWidgets.QGridLayout()
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(10)
        self._grid.setVerticalSpacing(spacing)
        for i, c in enumerate(columns):
            self._grid.setColumnStretch(i, 1 if c == "T" else 0)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)
        vbox.addWidget(self._empty_label)
        vbox.addLayout(self._grid)
        vbox.addStretch(1)


    ### Add a row of empty cells
    def add_row(self):
        row = []
        for i, c in enumerate(self._columns):
            if c == "I":
                cell = QtWidgets.QLabel()
                cell.setFixedSize(ROW_ICON_SIZE, ROW_ICON_SIZE)
                cell.setScaledContents(True)
            else:
                cell = DashboardText()
                cell._shrinkable = c == "T"
                if c == "R":
                    cell._align = QtCore.Qt.AlignmentFlag.AlignRight
            self._grid.addWidget(cell, len(self._rows), i)
            row.append(cell)
        self._rows.append(row)


    ### Set all rows, each one being a list of pixmaps and texts, or tuples with DashboardText.set_content() parameters
    # Keys is the list of keys to send when double clicking on each row, None for no action
    def set_rows(self, rows, empty_text="", keys=None):
        self._keys = keys or []
        while len(self._rows) < len(rows):
            self.add_row()
        for cells, row in zip(self._rows, rows):
            for cell, content in zip(cells, row):
                if isinstance(cell, DashboardText):
                    cell.set_content(*(content if isinstance(content, tuple) else (content,)))
                elif (content is not None) and (cell.pixmap().cacheKey() != content.cacheKey()):
                    cell.setPixmap(content)
        for i, cells in enumerate(self._rows):
            for cell in cells:
                cell.setVisible(i < len(rows))
        self._empty_label.setText(empty_text)
        self._empty_label.setVisible(not rows)


    ### Find the key of the row at a vertical position, None if no row or no key
    def find_key(self, y):
        margin = self._grid.verticalSpacing() / 2
        for i, key in enumerate(self._keys):
            rect = self._grid.cellRect(i, 0)
            if (rect.top() - margin) <= y <= (rect.bottom() + margin):
                return key
        return None


    ### Mouse events - rows can move between both clicks when a new one is added, the first click decides
    def mousePressEvent(self, event):
        self._pressed_key = self.find_key(event.position().y())
        super().mousePressEvent(event)


    def mouseDoubleClickEvent(self, event):
        if (event.button() == QtCore.Qt.MouseButton.LeftButton) and (self._pressed_key is not None):
            self._row_double_clicked.emit(self._pressed_key)


# ################################ Card ################################
class DashboardCard(QtWidgets.QFrame):
    def __init__(self, title, name, parent=None):
        super().__init__(parent, objectName=name)
        if not LmTheme.Modern:
            self.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        self._title = QtWidgets.QLabel(title)
        self._header = QtWidgets.QHBoxLayout()
        self._header.setSpacing(6)
        self._header.addWidget(self._title, 1)
        self._box = QtWidgets.QVBoxLayout(self)
        self._box.setContentsMargins(14, 9, 14, 10)
        self._box.setSpacing(7)
        self._box.addLayout(self._header)


    ### Use a bold title
    def set_bold_title(self):
        font = self._title.font()
        font.setWeight(QtGui.QFont.Weight.DemiBold)
        self._title.setFont(font)


    ### Add a link button in the top right corner
    def add_link(self, text, action):
        button = QtWidgets.QPushButton(f"{text}  \u203A", objectName="dashboardLink")
        button.setFlat(True)
        button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        if not LmTheme.Modern:
            button.setStyleSheet(LmTheme.text_style("link"))
        button.clicked.connect(lambda: action())
        self._header.addWidget(button)


    ### Add a scrollable content
    def add_scroll_area(self, content, min_height):
        area = QtWidgets.QScrollArea()
        area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setMinimumHeight(min_height)
        area.setWidget(content)
        area.viewport().setAutoFillBackground(False)
        if not LmTheme.Modern:      # Scroll bar has no margin
            content.layout().setContentsMargins(0, 0, 8, 0)
        content.setAutoFillBackground(False)
        self._box.addWidget(area, 1)


# ################################ Key figure card ################################
class DashboardFigure(DashboardCard):
    def __init__(self, title, name, icon, parent=None):
        super().__init__(title, name, parent)
        self._svg_icon = icon
        self._action = None
        self._icon = QtWidgets.QLabel()
        self._title.setStyleSheet(LmTheme.text_style("muted"))
        self._header.addWidget(self._icon)

        self._value = QtWidgets.QLabel()
        font = self._value.font()
        font.setPointSizeF(font.pointSizeF() * 1.75)
        font.setWeight(QtGui.QFont.Weight.DemiBold)
        self._value.setFont(font)
        self._details = DashboardText()
        self._details._shrinkable = True
        self._details._align = QtCore.Qt.AlignmentFlag.AlignRight
        hbox = QtWidgets.QHBoxLayout()
        hbox.setSpacing(8)
        hbox.addWidget(self._value, 0)
        hbox.addWidget(self._details, 1)
        self._box.setSpacing(0)
        self._box.addLayout(hbox)
        self.set_figure("...", "")


    ### Set content, color is a theme color name for the icon
    def set_figure(self, value, details, color="muted", details_color="muted"):
        self._value.setText(str(value))
        self._details.set_content(details, color=details_color)
        self._icon.setPixmap(LmTheme.svg_pixmap(self._svg_icon, color, 20))


    ### Set the action to run when clicking anywhere on the card
    def set_action(self, action):
        self._action = action
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)


    ### Mouse events
    def mousePressEvent(self, event):
        if (self._action is None) or (event.button() != QtCore.Qt.MouseButton.LeftButton):
            super().mousePressEvent(event)


    def mouseReleaseEvent(self, event):
        if (self._action is not None) and (event.button() == QtCore.Qt.MouseButton.LeftButton) and \
           self.rect().contains(event.position().toPoint()):
            self._action()
        else:
            super().mouseReleaseEvent(event)


# ################################ LmDashboard class ################################
class LmDashboard:

    ### Create dashboard tab
    def create_dashboard_tab(self):
        self.dashboard_tab_init()
        self._dashboard_tab = QtWidgets.QWidget(objectName=TAB_NAME)

        # Refresh button - moved to the page header with modern style
        self._dashboard_refresh_button = QtWidgets.QPushButton(lx("Refresh"), self._dashboard_tab, objectName="refresh")
        self._dashboard_refresh_button.clicked.connect(self.dashboard_refresh_button_click)

        # Key figures
        self._dashboard_internet = DashboardFigure(lx("Internet"), "internetCard", "globe")
        if self._fiber_link:
            self._dashboard_internet.set_action(self.dashboard_internet_click)
        self._dashboard_active = DashboardFigure(lx("Active devices"), "activeCard", "monitor")
        self._dashboard_unknown = DashboardFigure(lx("Unknown devices"), "unknownCard", "circle-help")
        self._dashboard_missed = DashboardFigure(lx("Missed calls"), "missedCard", "phone")
        figures_box = QtWidgets.QHBoxLayout()
        figures_box.setSpacing(12)
        for figure in (self._dashboard_internet, self._dashboard_active, self._dashboard_unknown, self._dashboard_missed):
            figures_box.addWidget(figure, 1)

        # Traffic
        unit = "Mbps" if LmConf.RateInBits else "MB/s"
        traffic_card = DashboardCard(f"{lx('Internet traffic, last hour')} ({unit})", "trafficCard")
        traffic_card.set_bold_title()
        self._dashboard_traffic_labels = []
        for color in ("rx", "tx"):
            mark = QtWidgets.QLabel()
            mark.setFixedSize(14, 3)
            mark.setStyleSheet(f"background: {LmTheme.Colors[color]};")
            label = QtWidgets.QLabel()
            label.setStyleSheet(LmTheme.text_style("muted"))
            traffic_card._header.addWidget(mark)
            traffic_card._header.addWidget(label)
            self._dashboard_traffic_labels.append(label)
        self.create_dashboard_graph()
        traffic_card._box.addWidget(self._dashboard_graph, 1)

        # New devices
        self._dashboard_new_card = DashboardCard("", "newCard")
        self._dashboard_new_card.set_bold_title()
        self._dashboard_new_card.add_link(lx("Devices"), self.switch_to_device_list_tab)
        self._dashboard_new_rows = DashboardRows("ITLLRI")
        self._dashboard_new_rows._row_double_clicked.connect(self.dashboard_device_double_click)
        self._dashboard_dots = {True: LmTheme.dot_pixmap("good"), False: LmTheme.dot_pixmap("muted", False)}
        self._dashboard_new_card.add_scroll_area(self._dashboard_new_rows, 3 * (ROW_ICON_SIZE + ROW_SPACING))

        # Wifi
        wifi_card = DashboardCard(lx("Wifi"), "wifiCard")
        wifi_card.set_bold_title()
        wifi_card.add_link(lx("Actions"), self.switch_to_actions_tab)
        self._dashboard_wifi_rows = DashboardRows("ITR")
        wifi_card._box.addWidget(self._dashboard_wifi_rows, 1)

        # Most active devices
        top_card = DashboardCard(lx("Most active devices"), "topCard")
        top_card.set_bold_title()
        top_card.add_link(lx("Graph"), self.switch_to_graph_tab)
        self._dashboard_top_rows = DashboardRows("ITRR")
        top_card._box.addWidget(self._dashboard_top_rows, 1)

        # Latest events
        events_card = DashboardCard(lx("Latest events"), "eventsCard")
        events_card.set_bold_title()
        events_card.add_link(lx("Events"), self.switch_to_device_events_tab)
        self._dashboard_event_rows = DashboardRows("ITR", 9)
        self._dashboard_event_rows._row_double_clicked.connect(self.dashboard_device_double_click)
        events_card.add_scroll_area(self._dashboard_event_rows, 100)

        # Firmware versions
        firmware_card = DashboardCard(lx("Firmware versions"), "firmwareCard")
        firmware_card.set_bold_title()
        self._dashboard_firmware_rows = DashboardRows("ITR")
        firmware_card.add_scroll_area(self._dashboard_firmware_rows, 115)   # Livebox & two repeaters

        # Layout
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(12)
        for i in range(3):
            grid.setColumnStretch(i, 1)
            grid.setColumnMinimumWidth(i, 200)
        grid.addWidget(traffic_card, 0, 0, 1, 2)
        grid.addWidget(self._dashboard_new_card, 1, 0, 1, 2)
        grid.addWidget(wifi_card, 2, 0)
        grid.addWidget(top_card, 2, 1)
        grid.addWidget(events_card, 0, 2, 2, 1)
        grid.addWidget(firmware_card, 2, 2)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 2)

        vbox = QtWidgets.QVBoxLayout()
        vbox.setSpacing(12)
        if not LmTheme.Modern:
            self._dashboard_subtitle = QtWidgets.QLabel()
            header_box = QtWidgets.QHBoxLayout()
            header_box.addWidget(self._dashboard_subtitle, 1)
            header_box.addWidget(self._dashboard_refresh_button, 0)
            vbox.addLayout(header_box, 0)
        vbox.addLayout(figures_box, 0)
        vbox.addLayout(grid, 1)
        self._dashboard_tab.setLayout(vbox)

        LmConfig.set_tooltips(self._dashboard_tab, "dashboard")
        self._dashboard_internet_tooltip = self._dashboard_internet.toolTip()
        self._tab_widget.addTab(self._dashboard_tab, lx("Dashboard"))


    ### Create the traffic graph
    def create_dashboard_graph(self):
        self._dashboard_graph = pg.PlotWidget()
        self._dashboard_graph.setMinimumHeight(90)
        self._dashboard_graph.setBackground(None)       # Use the card one
        self._dashboard_graph.setStyleSheet("background: transparent;")
        self._dashboard_graph.setAxisItems({"bottom": pg.DateAxisItem()})
        self._dashboard_graph.setMouseEnabled(False, False)
        self._dashboard_graph.setMenuEnabled(False)
        self._dashboard_graph.hideButtons()
        self._dashboard_graph.showGrid(y=True, alpha=0.2)
        # To inhibit useless "skipping QEventPoint" logs on MacOS when moving the mouse on graphs
        self._dashboard_graph.viewport().setAttribute(QtCore.Qt.WidgetAttribute.WA_AcceptTouchEvents, False)
        for name in ("left", "bottom"):
            axis = self._dashboard_graph.getAxis(name)
            axis.enableAutoSIPrefix(False)
            axis.setPen(LmTheme.color("muted"))
            axis.setTextPen(LmTheme.color("muted"))
        self._dashboard_graph.getAxis("left").setWidth(38)
        self._dashboard_lines = [self._dashboard_graph.plot([], [], pen=pg.mkPen(LmTheme.color(c), width=2), antialias=True)
                                 for c in ("rx", "tx")]


    ### Init tab context
    def dashboard_tab_init(self):
        self._dashboard_subtitle = None         # Only for classic & native styles
        self._dashboard_journal = []            # Latest events, most recent first
        self._dashboard_first_seen = {}         # First connection time by device key, None if unknown
        self._dashboard_rates = {}              # Last rates by device MAC: (Rx, Tx, time)
        self._dashboard_wan = None              # Key of the WAN interface
        self._dashboard_counters = [None, None] # Last WAN counters: (time, bytes)
        self._dashboard_traffic = [[], []]      # WAN rates in bytes/s: (time, rate)
        self._dashboard_status = None           # Last checked data
        self._dashboard_missed_calls = None     # Time of all missed calls, None if unknown
        self._dashboard_boot_time = None        # Livebox boot time
        self._dashboard_firmwares = []          # Keys of devices having a firmware version, Livebox first
        self._dashboard_pending = False         # A check is running
        self._dashboard_next = None             # Next check to run, None if none, True if full
        self._dashboard_need_full = True        # Everything must be reloaded
        self._dashboard_offline = False         # Last check completely failed
        self._dashboard_last_full = 0
        self._dashboard_last_tick = time.time()
        self._dashboard_known_keys = set()      # Devices known when starting a check
        self._dashboard_changed_keys = set()    # Devices changed by events since the start of a check


    ### Click on refresh button - events already displayed are kept
    def dashboard_refresh_button_click(self):
        if self._dashboard_loop is not None:
            self._dashboard_refresh_button.setEnabled(False)    # Until data are received
            self.request_dashboard_data(True)


    ### Click on dashboard tab
    def dashboard_tab_click(self):
        self.update_dashboard()
        self.request_dashboard_data((time.time() - self._dashboard_last_full) > FULL_CHECK_AGE)


    ### Click on the Internet figure - show the ONT information, only if fiber link
    def dashboard_internet_click(self):
        self.switch_to_livebox_infos_tab()
        self.ont_info_button_click()


    ### Double click on a device - open its information
    def dashboard_device_double_click(self, device_key):
        line = self.find_device_line(self._info_dlist, device_key)
        if line >= 0:
            self._info_dlist.selectRow(line)
            self.switch_to_device_infos_tab()


    ### Is the dashboard the current tab
    def is_dashboard_displayed(self):
        return self._tab_widget.currentWidget() is self._dashboard_tab


    # ################################ Data collection ################################

    ### Init the dashboard data collector thread
    def init_dashboard_loop(self):
        self._dashboard_loop = None
        self._dashboard_timer = None
        self._dashboard_update_timer = None


    ### Start the dashboard data collector thread
    def start_dashboard_loop(self):
        # WAN interface is always the first one if any
        intf = next((i for i in self._api._intf.get_list() if i["Type"] in ("wan", "ont")), None)
        if intf is not None:
            self._dashboard_wan = intf["Key"]

        # Update the screen once for a series of changes, all device changes being reflected in the device list
        self._dashboard_update_timer = QtCore.QTimer(self)
        self._dashboard_update_timer.setSingleShot(True)
        self._dashboard_update_timer.setInterval(UPDATE_DELAY)
        self._dashboard_update_timer.timeout.connect(self.update_dashboard)
        model = self._device_list.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.dataChanged, model.modelReset):
            signal.connect(lambda *_: self.dashboard_changed())

        self._dashboard_loop = DashboardThread(self._api, intf, self._repeaters, self._fiber_link)
        self._dashboard_loop.connect_processor(self.process_dashboard_data)
        self._dashboard_last_tick = time.time()
        self._dashboard_timer = QtCore.QTimer(self)
        self._dashboard_timer.timeout.connect(self.dashboard_tick)
        self._dashboard_timer.start(CHECK_FREQUENCY)


    ### Stop the dashboard data collector thread
    def stop_dashboard_loop(self):
        if self._dashboard_loop is not None:
            self._dashboard_timer.stop()
            self._dashboard_update_timer.stop()
            self._dashboard_loop.quit()
            self._dashboard_loop = None


    ### Regular check, useful also to update all what depends on current time
    def dashboard_tick(self):
        now = time.time()
        if abs(now - self._dashboard_last_tick) > SLEEP_DETECTION:
            LmTools.log_debug(1, "Computer sleep detected, reloading dashboard")
            self._dashboard_need_full = True
        self._dashboard_last_tick = now
        self.dashboard_changed()

        if self._dashboard_need_full or self.is_dashboard_displayed():
            self.request_dashboard_data(False)


    ### Request data to the collector thread, a full request reloads also the devices & the traffic history
    def request_dashboard_data(self, full):
        if self._dashboard_loop is None:
            return
        full = full or self._dashboard_need_full
        if self._dashboard_pending:
            if full or (self._dashboard_next is None):
                self._dashboard_next = full
            return
        self._dashboard_pending = True
        self._dashboard_known_keys = {self._device_list.item(i, DevCol.Key).text() for i in range(self._device_list.rowCount())}
        self._dashboard_changed_keys = set()
        self._dashboard_loop._request.emit(full)


    ### Process data coming from the collector thread, each one is None if it cannot be read
    def process_dashboard_data(self, data):
        if self._dashboard_loop is None:    # Application is closing
            return
        self._dashboard_pending = False
        self._dashboard_status = data

        # Phone calls
        calls = data["Calls"]
        if calls is None:
            self._dashboard_missed_calls = None
        else:
            self.merge_dashboard_calls(calls)

        # Livebox boot time
        if data["UpTime"] is not None:
            self._dashboard_boot_time = time.time() - data["UpTime"]

        # Full reload
        if data["Traffic"] is not None:
            self.merge_dashboard_traffic(data["Traffic"], data["TrafficFrequency"])
        if data["Devices"] is not None:
            self._dashboard_need_full = False
            self._dashboard_last_full = time.time()
            self.sync_dashboard_devices(data["Devices"])
            self.merge_dashboard_devices(data["Devices"])
        if data["Firmwares"] is not None:
            self.merge_dashboard_firmwares(data["Firmwares"], data["Devices"] is None)

        # Reload everything if the Livebox is back
        offline = all(data[k] is None for k in ("Wan", "Wifi", "UpTime", "Calls"))
        if self._dashboard_offline and not offline and not data["Full"]:
            self._dashboard_need_full = True
            self._dashboard_next = True
        self._dashboard_offline = offline

        # Proceed with next request if any
        next_request = self._dashboard_next
        self._dashboard_next = None
        if next_request is not None:
            self.request_dashboard_data(next_request)
        else:
            self._dashboard_refresh_button.setEnabled(True)
        self.dashboard_changed()


    ### Align the device list with the devices read from the Livebox, in case some events have been missed
    def sync_dashboard_devices(self, devices):
        self._device_list.setSortingEnabled(False)
        try:
            for d in devices:
                key = d.get("Key", "")
                line = self.find_device_line(self._device_list, key)
                if (line < 0) or (key in self._dashboard_changed_keys):
                    continue
                links = d.get("ULinks")
                if links and isinstance(links, list):
                    self.update_device_link_interface(key, links[0])
                self.update_device_line(line, d, False)
                self.repeater_device_updated_event(key, d)
                self.tvdecoder_device_updated_event(key, d)
        finally:
            self._device_list.setSortingEnabled(True)
        self._device_ip_name_map_dirty = True

        # New devices - known ones not in the list are not displayable, and nothing is known if initial load failed
        known_keys = set(self._dashboard_first_seen)
        for d in devices if known_keys else []:
            key = d.get("Key", "")
            if key and (key not in known_keys) and (key not in self._dashboard_changed_keys):
                self.merge_dashboard_devices([d])       # First, to have the real first connection time in the journal
                self.process_device_added_event(key, d)

        # Deleted devices
        keys = {d.get("Key", "") for d in devices}
        for key in self._dashboard_known_keys - keys - self._dashboard_changed_keys:
            if self.find_device_line(self._device_list, key) >= 0:
                self.process_device_deleted_event(key)


    ### Remember the first connection time of devices and add the recent ones to the journal
    def merge_dashboard_devices(self, devices):
        limit = self.dashboard_new_device_limit()
        for d in devices:
            key = d.get("Key", "")
            if key in self._dashboard_changed_keys and key not in self._dashboard_first_seen:
                continue    # Just deleted
            first_seen = LmTools.livebox_timestamp(d.get("FirstSeen", ""))
            if (first_seen is None) and self._dashboard_first_seen.get(key):
                continue
            self._dashboard_first_seen[key] = first_seen
            if (first_seen is not None) and (first_seen >= limit):
                same = next((e for e in self._dashboard_journal if (e["Type"] == LmNotif.TYPE_ADD) and (e["Key"] == key) and
                             (abs((e["Time"] - first_seen).total_seconds()) < SAME_DEVICE_GAP)), None)
                if same is None:
                    self._dashboard_journal.append({"Key": key, "Time": first_seen, "Type": LmNotif.TYPE_ADD, "Name": d.get("Name")})
        self.sort_dashboard_journal()


    ### Time after which a device is considered as new
    @staticmethod
    def dashboard_new_device_limit():
        return datetime.datetime.now().astimezone() - datetime.timedelta(days=NEW_DEVICE_DAYS)


    ### Replace missed calls of the journal, as some could have been deleted
    def merge_dashboard_calls(self, calls):
        self._dashboard_missed_calls = []
        self._dashboard_journal = [e for e in self._dashboard_journal if e["Type"] != TYPE_CALL]
        for c in calls:
            if (c.get("callType") == "succeeded") or (c.get("callOrigin") == "local"):
                continue
            timestamp = LmTools.livebox_timestamp(c.get("startTime"))
            if timestamp is not None:
                self._dashboard_missed_calls.append(timestamp)
                self._dashboard_journal.append({"Key": c.get("remoteNumber") or "", "Time": timestamp, "Type": TYPE_CALL,
                                                "Name": c.get("remoteName")})
        self.sort_dashboard_journal()


    ### Replace traffic by the history, keeping the more recent values received from events
    def merge_dashboard_traffic(self, traffic, frequency):
        history = [[], []]
        for e in traffic:
            timestamp = e.get("Timestamp")
            if timestamp is not None:
                for i, k in enumerate(("Rx_Counter", "Tx_Counter")):
                    history[i].append((timestamp, (e.get(k) or 0) / 8 / frequency))
        for i, values in enumerate(history):
            if values:
                values.sort()
                last = values[-1][0]
                self._dashboard_traffic[i] = values + [v for v in self._dashboard_traffic[i] if v[0] > last]


    ### Remember the firmware versions, a version is None if it cannot be read
    def merge_dashboard_firmwares(self, firmwares, partial):
        keys = list(firmwares)
        if partial:     # Repeaters could not be read, keep the known ones
            keys += [k for k in self._dashboard_firmwares if k not in firmwares]
        self._dashboard_firmwares = keys

        changes = [LmConf.set_firmware_version(k, v) for k, v in firmwares.items() if v]
        if any(changes):
            LmConf.save()


    ### Sort the journal and limit its size
    def sort_dashboard_journal(self):
        self._dashboard_journal.sort(key=lambda e: e["Time"], reverse=True)
        del self._dashboard_journal[MAX_JOURNAL:]


    # ################################ Livebox events ################################

    ### Process a device notification event, micro-cuts & micro-changes are merged as for user notifications
    def dashboard_notification_event(self, event):
        key = event["Key"]
        event_type = event["Type"]
        entry = {"Key": key, "Time": event["Timestamp"].astimezone(), "Type": event_type, "Name": self.get_dashboard_device_name(key)}
        recent = [e for e in self._dashboard_journal if (e["Key"] == key) and
                  ((entry["Time"] - e["Time"]).total_seconds() <= LmConf.NotificationFlushFrequency)]

        match event_type:
            case LmNotif.TYPE_ADD:
                if key in self._dashboard_first_seen:   # Can be a device which was not displayable
                    return
                self._dashboard_first_seen[key] = entry["Time"]

            case LmNotif.TYPE_DELETE:
                self._dashboard_first_seen.pop(key, None)
                if any(e["Type"] == LmNotif.TYPE_DELETE for e in recent):
                    return
                for e in self._dashboard_journal:       # Name will no longer be available
                    if e["Key"] == key:
                        e["Name"] = entry["Name"]

            case LmNotif.TYPE_ACTIVE:
                cut = next((e for e in recent if e["Type"] == LmNotif.TYPE_INACTIVE), None)
                if cut is not None:
                    self._dashboard_journal.remove(cut)
                    self.dashboard_changed()
                    return

            case LmNotif.TYPE_LINK_CHANGE:
                entry["OldLink"] = event["OldLink"]
                entry["NewLink"] = event["NewLink"]
                if not entry["OldLink"]:                # Device has just been added
                    return
                for e in recent:
                    if e["Type"] == LmNotif.TYPE_LINK_CHANGE:
                        if e["OldLink"] == entry["NewLink"]:
                            self._dashboard_journal.remove(e)
                            self.dashboard_changed()
                            return
                        if e["NewLink"] == entry["OldLink"]:
                            entry["OldLink"] = e["OldLink"]
                            self._dashboard_journal.remove(e)
                            break

        self._dashboard_journal.append(entry)
        self.sort_dashboard_journal()
        self.dashboard_changed()


    ### Process any device event which is not a statistic
    def dashboard_device_event(self, device_key):
        self._dashboard_changed_keys.add(device_key)


    ### Process rates computed from a device statistics event
    def dashboard_device_rate_event(self, device_key, down_rate, up_rate):
        self._dashboard_rates[device_key] = (max(down_rate, 0), max(up_rate, 0), time.time())


    ### Process an interface statistics event, bytes are None if not part of the event
    def dashboard_traffic_event(self, intf_key, timestamp, down_bytes, up_bytes):
        if intf_key != self._dashboard_wan:
            return

        now = timestamp.timestamp()
        for i, counter in enumerate((down_bytes, up_bytes)):
            if counter is None:
                continue
            last = self._dashboard_counters[i]
            if (last is not None) and (0 <= (now - last[0]) < 1):
                continue
            self._dashboard_counters[i] = (now, counter)
            if (last is not None) and (counter >= last[1]) and (0 < (now - last[0]) <= TRAFFIC_MAX_GAP):
                self._dashboard_traffic[i].append((now, (counter - last[1]) / (now - last[0])))
        self.trim_dashboard_traffic()
        self.dashboard_changed()


    ### Remove traffic values out of the time window
    def trim_dashboard_traffic(self):
        limit = time.time() - TRAFFIC_WINDOW
        for i, values in enumerate(self._dashboard_traffic):
            if values and (values[0][0] < limit):
                self._dashboard_traffic[i] = [v for v in values if v[0] >= limit]


    # ################################ Display ################################

    ### Something has changed, the screen is updated only if displayed
    def dashboard_changed(self):
        if (self._dashboard_loop is not None) and self.is_dashboard_displayed() and not self._dashboard_update_timer.isActive():
            self._dashboard_update_timer.start()


    ### Get the best known name of a device, None if unknown
    def get_dashboard_device_name(self, device_key):
        name = LmConf.MacAddrTable.get(device_key)
        if not name:
            line = self.find_device_line(self._device_list, device_key)
            if line >= 0:
                name = self._device_list.item(line, DevCol.LBName).text()
        return name or None


    ### Update the whole screen
    def update_dashboard(self):
        # Read devices from the device list, always up to date
        devices = {}
        for i in range(self._device_list.rowCount()):
            items = {c: self._device_list.item(i, c) for c in (DevCol.Key, DevCol.Type, DevCol.LBName, DevCol.MAC, DevCol.Link, DevCol.Active)}
            if any(item is None for item in items.values()):    # Line being created
                continue
            key = items[DevCol.Key].text()
            name = LmConf.MacAddrTable.get(key)
            devices[key] = {"Known": bool(name),
                            "Name": name or items[DevCol.LBName].text() or key,
                            "MAC": items[DevCol.MAC].text(),
                            "Icon": items[DevCol.Type].icon().pixmap(QtCore.QSize(ROW_ICON_SIZE, ROW_ICON_SIZE), self.devicePixelRatioF()),
                            "Link": items[DevCol.Link].text(),
                            "Active": items[DevCol.Active].data(QtCore.Qt.ItemDataRole.UserRole) == 1}

        self.update_dashboard_figures(devices)
        self.update_dashboard_traffic()
        self.update_dashboard_new_devices(devices)
        self.update_dashboard_wifi()
        self.update_dashboard_top_devices(devices)
        self.update_dashboard_events(devices)
        self.update_dashboard_firmwares(devices)


    ### Update title and key figures
    def update_dashboard_figures(self, devices):
        # Livebox model & up time
        text = self._api._info.get_model_name()
        if self._dashboard_boot_time is not None:
            minutes = max(int(time.time() - self._dashboard_boot_time), 0) // 60
            if minutes >= 2880:
                up_time = lx("{} days").format(minutes // 1440)
            else:
                up_time = f"{minutes // 60:02d}h {minutes % 60:02d}m"
            text = lx("{}, up for {}").format(text, up_time)
        if self._dashboard_subtitle is not None:
            self._dashboard_subtitle.setText(text)
        elif self._sidebar is not None:
            self._page_header.set_subtitle(self._dashboard_tab, text)

        # Internet
        if self._dashboard_status is not None:
            self.update_dashboard_internet()

        # Devices
        active = sum(d["Active"] for d in devices.values())
        unknown = sum(not d["Known"] for d in devices.values())
        self._dashboard_active.set_figure(active, lx("out of {}").format(len(devices)))
        self._dashboard_unknown.set_figure(unknown, lx("to identify") if unknown else "", "warn" if unknown else "muted")

        # Missed calls
        if self._dashboard_status is not None:
            if self._dashboard_missed_calls is None:
                self._dashboard_missed.set_figure("?", lx("today"))
            else:
                today = datetime.date.today()
                missed = sum(t.date() == today for t in self._dashboard_missed_calls)
                self._dashboard_missed.set_figure(missed, lx("today"), "error" if missed else "muted")


    ### Update Internet status, the details being replaced by the ONT link quality if it is not good
    def update_dashboard_internet(self):
        wan = self._dashboard_status["Wan"]
        details = ""
        if wan is None:
            value, color = "?", "warn"
        elif str(wan.get("WanState", "")).lower() == "up":
            value, color = lx("Connected"), "good"
            details = [lx("Fiber") if self._fiber_link else "ADSL"]
            details += [n for n, k in (("IPv4", "IPAddress"), ("IPv6", "IPv6Address")) if wan.get(k)]
            details = ", ".join(details)
        else:
            value, color = lx("Disconnected"), "error"
        details_color = "muted"
        tooltip = self._dashboard_internet_tooltip

        ont = self._dashboard_status["Ont"]
        issues = [m for m in self.get_ont_measures(ont) if m[2] != LmQtTools.ValQual.Good] if ont else []
        if issues:
            if any(m[2] == LmQtTools.ValQual.Error for m in issues):
                details, details_color = lx("ONT link issue"), "error"
            else:
                details, details_color = lx("ONT link to watch"), "warn"
            if color != "error":
                color = details_color
            details += "  \u203A"
            tooltip = "\n".join([f"{name}: {v}" for name, v, _ in issues] + ([tooltip] if tooltip else []))
        self._dashboard_internet.set_figure(value, details, color, details_color)
        self._dashboard_internet.setToolTip(tooltip)


    ### Update traffic graph
    def update_dashboard_traffic(self):
        self.trim_dashboard_traffic()
        now = time.time()
        factor = UNIT_FACTOR_BITS if LmConf.RateInBits else UNIT_FACTOR_BYTES
        max_value = 0
        for name, label, line, values in zip(("Rx", "Tx"), self._dashboard_traffic_labels, self._dashboard_lines, self._dashboard_traffic):
            rates = [v[1] * factor for v in values]
            line.setData([v[0] for v in values], rates)
            max_value = max([max_value] + rates)
            if values and ((now - values[-1][0]) <= TRAFFIC_MAX_GAP):
                label.setText(f"{name} {LmTools.fmt_rate(int(values[-1][1]), LmConf.RateInBits)}")
            else:
                label.setText(name)
        self._dashboard_graph.setXRange(now - TRAFFIC_WINDOW, now, padding=0)
        self._dashboard_graph.setYRange(0, max(max_value * 1.05, 0.1), padding=0)


    ### Update new devices
    def update_dashboard_new_devices(self, devices):
        limit = self.dashboard_new_device_limit()
        new_devices = [(first_seen, devices[key], key) for key, first_seen in self._dashboard_first_seen.items()
                       if (first_seen is not None) and (first_seen >= limit) and (key in devices)]
        new_devices.sort(key=lambda d: d[0], reverse=True)

        rows = [[d["Icon"],
                 d["Name"],
                 "" if d["Known"] else self.dashboard_badge(lx("Unknown")),
                 (d["Link"], "", "muted"),
                 (self.dashboard_time(first_seen, True), "", "muted"),
                 self._dashboard_dots[d["Active"]]]
                for first_seen, d, _ in new_devices]
        title = lx("New devices, last {} days").format(NEW_DEVICE_DAYS)
        self._dashboard_new_card._title.setText(f"{title} ({len(rows)})")
        self._dashboard_new_rows.set_rows(rows, lx("No new device"), [d[2] for d in new_devices])


    ### Build a badge content
    @staticmethod
    def dashboard_badge(text, color="error", background="unknown_bg"):
        return (text, "", color if LmTheme.Modern else "text", background)


    ### Update Wifi status
    def update_dashboard_wifi(self):
        if self._dashboard_status is None:
            return
        rows = []
        for name, status in (self._dashboard_status["Wifi"] or [("Wifi", None)]):
            icon = "users" if name == "Guest" else "wifi"
            text = "?" if status is None else lx("Active") if status else lx("Inactive")
            rows.append([LmTheme.svg_pixmap(icon, "good" if status else "muted", ROW_ICON_SIZE),
                         lx("Guest") if name == "Guest" else name,
                         (text, "", "muted")])
        self._dashboard_wifi_rows.set_rows(rows)


    ### Update most active devices
    def update_dashboard_top_devices(self, devices):
        limit = time.time() - RATE_MAX_AGE
        self._dashboard_rates = {k: r for k, r in self._dashboard_rates.items() if r[2] >= limit}
        devices_by_mac = {d["MAC"]: d for d in devices.values()}
        rates = [(down, up, devices_by_mac[mac]) for mac, (down, up, _) in self._dashboard_rates.items()
                 if (down or up) and (mac in devices_by_mac)]
        rates.sort(key=lambda r: r[0] + r[1], reverse=True)

        fmt_rate = lambda mark, rate: (f"{mark} {LmTools.fmt_rate(rate, LmConf.RateInBits)}" if rate else "", "", "muted")
        rows = [[d["Icon"], d["Name"], fmt_rate("\u2193", down), fmt_rate("\u2191", up)]
                for down, up, d in rates[:MAX_ACTIVE_DEVICES]]
        self._dashboard_top_rows.set_rows(rows, lx("No activity"))


    ### Update latest events
    def update_dashboard_events(self, devices):
        rows = []
        keys = []
        for e in self._dashboard_journal[:MAX_EVENTS]:
            key = e["Key"]
            device = devices.get(key)
            name = LmConf.MacAddrTable.get(key) or (device["Name"] if device else e["Name"]) or key
            wifi = (device is None) or ("wifi" in device["Link"].lower())
            match e["Type"]:
                case LmNotif.TYPE_ADD:
                    icon, color, text = "circle-plus", "warn", lx("New device")
                case LmNotif.TYPE_DELETE:
                    icon, color, text = "trash-2", "muted", lx("Device deleted")
                case LmNotif.TYPE_ACTIVE:
                    icon, color, text = "wifi" if wifi else "network", "good", lx("Connected")
                case LmNotif.TYPE_INACTIVE:
                    icon, color, text = "wifi-off" if wifi else "unlink", "muted", lx("Disconnected")
                case LmNotif.TYPE_LINK_CHANGE:
                    icon, color, text = "route", "muted", f"{lx('Access change')} \u2192 {e['NewLink']}"
                case _:
                    icon, color, text = "phone-missed", "error", lx("Missed call")
                    name = e["Name"] or self.find_matching_contact(LmPhone.intl_phone_number(key)) or key or lx("Unknown number")
            keys.append(key if device else None)        # Calls and deleted devices have no information to display
            rows.append([LmTheme.svg_pixmap(icon, color, ROW_ICON_SIZE), (name, text), (self.dashboard_time(e["Time"]), "", "muted")])
        self._dashboard_event_rows.set_rows(rows, lx("No event"), keys)


    ### Update firmware versions
    def update_dashboard_firmwares(self, devices):
        rows = []
        tooltips = []
        changes = {k: self.get_dashboard_firmware_change(LmConf.Firmwares.get(k, {})) for k in self._dashboard_firmwares}
        for key in sorted(changes, key=lambda k: changes[k] is None):       # Changed ones first, to be always visible
            if key == LmConf.LiveboxMAC:
                icon, name = "house", self._api._info.get_model_name()
            elif key in devices:
                icon, name = "router", devices[key]["Name"]
            else:       # Repeater has been deleted
                continue
            firmware = LmConf.Firmwares.get(key, {})
            change_time = changes[key]
            changed = change_time is not None
            rows.append([LmTheme.svg_pixmap(icon, "warn" if changed else "muted", ROW_ICON_SIZE),
                         (name, firmware.get("Version", "?")),
                         self.dashboard_badge(lx("Updated"), "warn", "changed_bg") if changed else ""])
            tooltips.append(lx("Previous version: {0}\nChange displayed since: {1}").format(
                firmware["Previous"], self.dashboard_time(change_time, True)) if changed else "")
        self._dashboard_firmware_rows.set_rows(rows)
        for cells, tooltip in zip(self._dashboard_firmware_rows._rows, tooltips):
            cells[2].setToolTip(tooltip)


    ### Get the time of the first display of a firmware change, None if there is no change to signal
    @staticmethod
    def get_dashboard_firmware_change(firmware):
        if not firmware.get("Previous"):
            return None
        now = datetime.datetime.now().astimezone()
        try:
            displayed = datetime.datetime.fromisoformat(firmware["Displayed"]).astimezone()
        except (KeyError, TypeError, ValueError):
            displayed = None
        if (displayed is None) or (displayed > now):    # First display, or computer clock was wrong
            displayed = now
            firmware["Displayed"] = now.isoformat(timespec="seconds")
            LmConf.save()
        if (now - displayed) >= datetime.timedelta(days=FIRMWARE_CHANGE_DAYS):
            return None
        return displayed


    ### Format a time, relative to current day
    @staticmethod
    def dashboard_time(timestamp, with_day=False):
        today = datetime.date.today()
        day = timestamp.date()
        hour = timestamp.strftime("%H:%M")
        if day == today:
            return f"{lx('Today')} {hour}" if with_day else hour
        if day == (today - datetime.timedelta(days=1)):
            return f"{lx('Yesterday')} {hour}"
        if (today - day).days > 180:     # Year is useful only for old events
            return timestamp.strftime("%d/%m/%Y")
        if with_day:
            return timestamp.strftime("%a %d/%m %H:%M").capitalize()
        return timestamp.strftime("%d/%m %H:%M")


# ############# Dashboard data collector thread #############
# Works only on request, results are always sent even if everything has failed
class DashboardThread(LmThread):
    _data_received = QtCore.pyqtSignal(dict)
    _request = QtCore.pyqtSignal(bool)
    _resume = QtCore.pyqtSignal()

    def __init__(self, api, wan_intf, repeaters, fiber_link):
        self._wan_intf = wan_intf
        self._repeaters = repeaters
        self._has_ont = fiber_link and (api._info.get_model() != 4)     # No quality limits for the Livebox 4 SFP module
        self._failed = set()        # Queries in error, to log them only once
        self._closing = False
        super().__init__(api)
        self._request.connect(self.collect)


    def connect_processor(self, processor):
        self._data_received.connect(processor)


    ### No regular task, wait for requests
    def run(self):
        pass


    ### Don't wait for all the queries when closing
    def quit(self):
        self._closing = True
        super().quit()


    ### Collect all data
    def collect(self, full):
        info = self.query("DeviceInfo", self._api._info.get_device_info)
        data = {"Full": full,
                "Wan": self.query("Wan", self._api._info.get_wan_status),
                "Ont": self.query("Ont", self._api._intf.get_ont_mibs) if self._has_ont else None,
                "UpTime": None if info is None else self.query("UpTime", lambda: int(info["UpTime"])),
                "Wifi": self.query("Wifi", self.get_wifi_status),
                "Calls": self.query("Calls", self._api._voip.get_call_list),
                "Devices": None,
                "Firmwares": None,
                "Traffic": None,
                "TrafficFrequency": DCFG_STAT_FREQUENCY}
        if full:
            data["Devices"] = self.query("Devices", self._api._device.get_list)
            data["Firmwares"] = {LmConf.LiveboxMAC: info.get("SoftwareVersion") if info else None}
            data["Firmwares"].update(self.get_repeater_firmwares(data["Devices"] or []))
            if self._wan_intf is not None:
                data["TrafficFrequency"] = self.query("TrafficFrequency", self._api._stats.get_intf_frequency) or DCFG_STAT_FREQUENCY
                data["Traffic"] = self.query("Traffic", self.get_traffic)
        if not self._closing:
            self._data_received.emit(data)


    ### Run a query, returns None if failed
    def query(self, name, function):
        if self._closing:
            return None
        try:
            result = function()
        except Exception as e:
            if name not in self._failed:
                self._failed.add(name)
                LmTools.error(f"Dashboard: {e}")
            return None
        self._failed.discard(name)
        return result


    ### Get Wifi status - list of (band, status), status is None if unknown
    def get_wifi_status(self):
        _, _, vap = self._api._wifi.get_intf()
        status = {}
        for i in self._api._intf.get_list():
            if i["Type"] == "wif":
                v = vap.get(i["Key"])
                up = None if v is None else v.get("VAPStatus", "Down") == "Up"
                name = i["Name"].removeprefix("Wifi ")
                status[name] = status.get(name) or up
        bands = [(n, status[n]) for n in sorted(status)]
        return bands + [("Guest", self.query("Guest", self._api._wifi.get_guest_enable))]


    ### Get the firmware version of all repeaters by device key, None if unknown
    # Known by the Livebox for the repeaters it manages, including inactive ones, otherwise must be asked to the repeater
    def get_repeater_firmwares(self, devices):
        firmwares = {}
        for d in devices:
            key = d.get("Key", "")
            if not (LmRepeater.is_detected_repeater(d) or LmConf.is_declared_repeater(d.get("PhysAddress", ""))):
                continue
            ssw = d.get("SSW")
            version = ssw.get("SoftwareVersion") if isinstance(ssw, dict) else None
            if not version:
                api = next((r._api for r in list(self._repeaters) if (r._key == key) and r.is_signed()), None)
                if api is not None:
                    version = self.query(f"Firmware {key}", lambda: api._info.get_device_info().get("SoftwareVersion"))
            firmwares[key] = version or None
        return firmwares


    ### Get WAN traffic history
    def get_traffic(self):
        key = self._wan_intf["Key"]
        intf_id = self._api._stats.get_intf_list().get(key, {}).get("FriendlyName", key)
        end = math.ceil(time.time())
        return self._api._stats.get_intf_results(intf_id, end - TRAFFIC_WINDOW, end)
