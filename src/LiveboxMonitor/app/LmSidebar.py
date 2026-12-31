### Livebox Monitor sidebar module ###

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmIcons import LmIcon
from LiveboxMonitor.app.LmTheme import LmTheme, ICON_SIZE
from LiveboxMonitor.lang.LmLanguages import get_main_label as lx


# ################################ VARS & DEFS ################################

# Sidebar sizes
SIDEBAR_WIDTH = 200
SIDEBAR_COLLAPSED_WIDTH = 56
BUTTON_HEIGHT = 34
NAV_ICON_SIZE = 18

# Icon for tabs not having a dedicated one
DEFAULT_TAB_ICON = "info"


# ################################ Tab widget notifying its changes ################################
class LmTabWidget(QtWidgets.QTabWidget):
    tabs_changed = QtCore.pyqtSignal()      # A tab has been added, removed, moved or its title, icon, tooltip has changed

    def __init__(self, parent=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.tabBar().tabMoved.connect(self.tabs_changed)
        self.tabBar().hide()


    def tabInserted(self, index):
        super().tabInserted(index)
        self.tabs_changed.emit()


    def tabRemoved(self, index):
        super().tabRemoved(index)
        self.tabs_changed.emit()


    def setTabText(self, index, text):
        super().setTabText(index, text)
        self.tabs_changed.emit()


    def setTabIcon(self, index, icon):
        super().setTabIcon(index, icon)
        self.tabs_changed.emit()


    def setTabToolTip(self, index, text):
        super().setTabToolTip(index, text)
        self.tabs_changed.emit()


# ################################ Sidebar button, linked to a tab ################################
class SidebarButton(QtWidgets.QPushButton):
    def __init__(self, sidebar, tab, svg_icon, group):
        super().__init__(objectName="sidebarButton")
        self._sidebar = sidebar
        self._tab = tab
        self._svg_icon = svg_icon
        self._group = group
        self._name = ""
        self._status_icon = QtGui.QIcon()
        self._press_pos = None
        self._dragging = False
        self.setCheckable(True)
        self.setAutoExclusive(False)
        self.setFixedHeight(BUTTON_HEIGHT)
        self.setIconSize(QtCore.QSize(NAV_ICON_SIZE, NAV_ICON_SIZE))
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.TabFocus)


    ### Refresh from tab information
    def refresh(self, name, status_icon, tooltip, current, collapsed):
        self._name = name
        self._status_icon = status_icon
        self.setChecked(current)
        self.setIcon(QtGui.QIcon(LmTheme.svg_pixmap(self._svg_icon, "accent" if current else "muted", NAV_ICON_SIZE)))
        self.setAccessibleName(name)
        if collapsed:
            self.setText("")
            self.setToolTip(f"{name}\n{tooltip}" if tooltip else name)
        else:
            # Shorten the name if too long, keeping space for icons
            width = SIDEBAR_WIDTH - 72 - (0 if status_icon.isNull() else ICON_SIZE)
            text = self.fontMetrics().elidedText(name, QtCore.Qt.TextElideMode.ElideRight, width)
            self.setText("  " + text.replace("&", "&&"))
            self.setToolTip(tooltip)
        self.update()


    ### Draw the status icon on top of the button, on the right if expanded or in the corner if collapsed
    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._status_icon.isNull():
            if self._sidebar.is_collapsed():
                rect = QtCore.QRect(self.width() - 17, 1, 16, 16)
            else:
                rect = QtCore.QRect(self.width() - ICON_SIZE - 5, (self.height() - ICON_SIZE) // 2, ICON_SIZE, ICON_SIZE)
            painter = QtGui.QPainter(self)
            self._status_icon.paint(painter, rect)
            painter.end()


    ### Mouse events - dragging a button moves the tab inside its group
    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
        super().mousePressEvent(event)


    def mouseMoveEvent(self, event):
        if self._press_pos is not None:
            pos = event.position().toPoint()
            if not self._dragging:
                distance = (pos - self._press_pos).manhattanLength()
                self._dragging = distance >= QtWidgets.QApplication.startDragDistance()
                if self._dragging:
                    self.setCursor(QtCore.Qt.CursorShape.ClosedHandCursor)
            if self._dragging:
                self._sidebar.drag_button(self, self.mapToParent(pos))
                return
        super().mouseMoveEvent(event)


    def mouseReleaseEvent(self, event):
        self._press_pos = None
        if self._dragging:
            self._dragging = False
            self.unsetCursor()
            self.setDown(False)     # Not a click
            return
        super().mouseReleaseEvent(event)


# ################################ Sidebar ################################
class LmSidebar(QtWidgets.QFrame):
    # Groups is a list of (title, dictionary of SVG icons by tab name), unknown tabs are added to the first group.
    # The last group is displayed at the bottom of the sidebar, below a separator.
    def __init__(self, tab_widget, groups, parent=None):
        super().__init__(parent, objectName="sidebar")
        self._tab_widget = tab_widget
        self._groups = groups
        self._buttons = {}      # Buttons by tab

        # Header
        self._app_icon = QtWidgets.QLabel()
        self._app_icon.setPixmap(LmIcon.AppIconPixmap)
        self._app_icon.setScaledContents(True)
        self._app_icon.setFixedSize(28, 28)
        self._app_name = QtWidgets.QLabel("Livebox Monitor", objectName="sidebarTitle")
        self._collapse_button = QtWidgets.QPushButton(objectName="sidebarCollapse")
        self._collapse_button.setFixedSize(28, 28)
        self._collapse_button.setIconSize(QtCore.QSize(NAV_ICON_SIZE, NAV_ICON_SIZE))
        self._collapse_button.setFocusPolicy(QtCore.Qt.FocusPolicy.TabFocus)
        self._collapse_button.clicked.connect(self.collapse_button_click)
        header_box = QtWidgets.QHBoxLayout()
        header_box.setContentsMargins(4, 0, 0, 8)
        header_box.setSpacing(6)
        header_box.addWidget(self._app_icon)
        header_box.addWidget(self._app_name, 1)
        header_box.addWidget(self._collapse_button)

        # Groups, scrollable in case the window is too small to display all tabs, except the last one always visible
        content = QtWidgets.QWidget(objectName="sidebarContent")
        content_box = QtWidgets.QVBoxLayout(content)
        content_box.setContentsMargins(0, 0, 0, 0)
        content_box.setSpacing(2)
        self._group_labels = []
        self._group_boxes = []
        for title, _ in groups:
            label = QtWidgets.QLabel(title, objectName="sidebarGroup")
            box = QtWidgets.QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(2)
            self._group_labels.append(label)
            self._group_boxes.append(box)
        for label, box in zip(self._group_labels[:-1], self._group_boxes[:-1]):
            content_box.addWidget(label)
            content_box.addLayout(box)
        content_box.addStretch(1)
        self._scroll_area = QtWidgets.QScrollArea(objectName="sidebarScroll")
        self._scroll_area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self._scroll_area.setWidget(content)

        # Separator between the last group and the other ones
        separator = QtWidgets.QFrame(objectName="sidebarSeparator")
        separator.setFixedHeight(1)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.setContentsMargins(8, 10, 8, 8)
        vbox.setSpacing(0)
        vbox.addLayout(header_box)
        vbox.addWidget(self._scroll_area, 1)
        vbox.addSpacing(8)
        vbox.addWidget(separator)
        vbox.addSpacing(8)
        vbox.addWidget(self._group_labels[-1])
        vbox.addLayout(self._group_boxes[-1])

        # Refresh is delayed to be done once for a series of changes
        self._refresh_timer = QtCore.QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(0)
        self._refresh_timer.timeout.connect(self.refresh)
        tab_widget.tabs_changed.connect(self._refresh_timer.start)
        tab_widget.currentChanged.connect(self.refresh)
        self.refresh()


    ### Stop following the tabs, must be called when the window is no longer used as the style can then change
    def stop(self):
        self._refresh_timer.stop()
        self._tab_widget.tabs_changed.disconnect(self._refresh_timer.start)
        self._tab_widget.currentChanged.disconnect(self.refresh)


    ### Is the sidebar collapsed?
    @staticmethod
    def is_collapsed():
        return LmConf.SidebarCollapsed


    ### Click on collapse / expand button
    def collapse_button_click(self):
        LmConf.SidebarCollapsed = not LmConf.SidebarCollapsed
        LmConf.save()
        self.refresh()


    ### Get the group index and icon of a tab
    def tab_group(self, tab):
        name = tab.objectName()
        for i, (_, icons) in enumerate(self._groups):
            if name in icons:
                return i, icons[name]
        return 0, DEFAULT_TAB_ICON


    ### Refresh all from tab widget content
    def refresh(self):
        collapsed = self.is_collapsed()
        self.setFixedWidth(SIDEBAR_COLLAPSED_WIDTH if collapsed else SIDEBAR_WIDTH)
        self._app_icon.setVisible(not collapsed)
        self._app_name.setVisible(not collapsed)
        self._collapse_button.setIcon(QtGui.QIcon(
            LmTheme.svg_pixmap("panel-left-open" if collapsed else "panel-left-close", "muted", NAV_ICON_SIZE)))
        self._collapse_button.setToolTip(lx("Expand") if collapsed else lx("Collapse"))

        # Remove buttons of deleted tabs
        tabs = [self._tab_widget.widget(i) for i in range(self._tab_widget.count())]
        for tab in list(self._buttons):
            if tab not in tabs:
                button = self._buttons.pop(tab)
                button.hide()
                button.deleteLater()

        # Create or update buttons, in the order of the tabs inside each group
        positions = [0] * len(self._groups)
        for i, tab in enumerate(tabs):
            button = self._buttons.get(tab)
            if button is None:
                group, svg_icon = self.tab_group(tab)
                button = SidebarButton(self, tab, svg_icon, group)
                button.clicked.connect(lambda _, t=tab: self.button_click(t))
                self._buttons[tab] = button
            group = button._group
            box = self._group_boxes[group]
            if box.indexOf(button) != positions[group]:
                box.removeWidget(button)
                box.insertWidget(positions[group], button)
            positions[group] += 1
            button.refresh(self._tab_widget.tabText(i), self._tab_widget.tabIcon(i), self._tab_widget.tabToolTip(i),
                           i == self._tab_widget.currentIndex(), collapsed)

        # Show title only for groups having tabs
        for i, label in enumerate(self._group_labels):
            label.setVisible(bool(label.text()) and (positions[i] > 0) and not collapsed)


    ### Click on a tab button
    def button_click(self, tab):
        self._tab_widget.setCurrentWidget(tab)
        self.refresh()      # Useful if the tab was already the current one


    ### Drag a button to a position, moves the corresponding tab if over another button of the same group
    def drag_button(self, button, pos):
        for tab, target in self._buttons.items():
            if (target is not button) and (target._group == button._group) and (target.y() <= pos.y() <= target.geometry().bottom()):
                self._tab_widget.tabBar().moveTab(self._tab_widget.indexOf(button._tab), self._tab_widget.indexOf(tab))
                self.refresh()
                self._scroll_area.widget().layout().activate()      # Have right positions for next move
                break


# ################################ Page header ################################
class LmPageHeader(QtWidgets.QWidget):
    def __init__(self, tab_widget, parent=None):
        super().__init__(parent, objectName="pageHeader")
        self._tab_widget = tab_widget
        self._subtitles = {}    # Subtitles by tab
        self._actions = {}      # Action widgets by tab, displayed on the right

        self._title = QtWidgets.QLabel(objectName="pageTitle")
        font = self._title.font()
        font.setPointSizeF(font.pointSizeF() * 1.4)
        font.setWeight(QtGui.QFont.Weight.DemiBold)
        self._title.setFont(font)
        self._subtitle = QtWidgets.QLabel(objectName="pageSubtitle")

        hbox = QtWidgets.QHBoxLayout(self)
        hbox.setContentsMargins(12, 5, 12, 0)
        hbox.setSpacing(16)
        hbox.addWidget(self._title, 0, QtCore.Qt.AlignmentFlag.AlignBottom)
        hbox.addWidget(self._subtitle, 1, QtCore.Qt.AlignmentFlag.AlignBottom)

        tab_widget.tabs_changed.connect(self.refresh)
        tab_widget.currentChanged.connect(self.refresh)
        self.refresh()


    ### Set the subtitle of a tab
    def set_subtitle(self, tab, text):
        self._subtitles[tab] = text
        self.refresh()


    ### Set the action widget of a tab
    def set_action(self, tab, widget):
        self._actions[tab] = widget
        self.layout().addWidget(widget, 0, QtCore.Qt.AlignmentFlag.AlignBottom)
        self.refresh()


    ### Refresh from current tab
    def refresh(self):
        self._title.setText(self._tab_widget.tabText(self._tab_widget.currentIndex()))
        self._subtitle.setText(self._subtitles.get(self._tab_widget.currentWidget(), ""))
        for tab, widget in self._actions.items():
            widget.setVisible(tab is self._tab_widget.currentWidget())
