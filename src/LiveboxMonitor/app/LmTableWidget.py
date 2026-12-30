### Livebox Monitor custom QTableWidget ###

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmQtTools, LmConfig
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmTheme import LmTheme, ICON_SIZE
from LiveboxMonitor.dlg.LmExportTable import ExportTableDialog

from LiveboxMonitor.lang.LmLanguages import get_main_label as lx


# ################################ LmTableWidget class ################################
class LmTableWidget(QtWidgets.QTableWidget):
    _hover_row = -1             # Row under the mouse, modern style only
    _aligned_columns = ()       # Columns having their header aligned with their content, modern style only

    # Standard column strech setup
    def set_header_resize(self, stretch_headers):
        header = self.horizontalHeader()
        header.setSectionsMovable(False)
        header.setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Interactive)
        for i in stretch_headers:
            header.setSectionResizeMode(i, QtWidgets.QHeaderView.ResizeMode.Stretch)


    # Setup all columns. Dict of list, #1=Title/#2=Width (0 is hidden)/#3=Tooltip tag if any
    def set_columns(self, columns):
        self.setColumnCount(len(columns))
        model = self.horizontalHeader().model()

        for col in columns:
            col_setup = columns[col]
            self.setHorizontalHeaderItem(col, QtWidgets.QTableWidgetItem(col_setup[0]))
            if col_setup[1]:
                self.setColumnWidth(col, col_setup[1])
            else:
                self.setColumnHidden(col, True)
            if col_setup[2]:
                model.setHeaderData(col, QtCore.Qt.Orientation.Horizontal, col_setup[2], QtCore.Qt.ItemDataRole.UserRole)


    # Apply standard setup
    def set_standard_setup(self, app, allow_sel=True, allow_sort=True):
        self._app = app
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.verticalHeader().hide()
        if allow_sel:
            self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        else:
            self.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        self.setSortingEnabled(allow_sort)
        self.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.set_style()
        self.set_context_menu()


    # Apply standard style depending on platform
    def set_style(self):
        self.setGridStyle(QtCore.Qt.PenStyle.SolidLine)
        self.setStyleSheet(LmConfig.LIST_STYLESHEET)
        self.setFont(LmConfig.LIST_LINE_FONT)

        header = self.horizontalHeader()
        header.setStyleSheet(LmConfig.LIST_HEADER_STYLESHEET)
        header.setFont(LmConfig.LIST_HEADER_FONT)
        header.setFixedHeight(LmConfig.header_height())

        header = self.verticalHeader()
        header.setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setDefaultSectionSize(LmConf.ListLineHeight)

        if LmTheme.Modern:
            self.set_modern_style()


    # Apply modern style specific setup
    def set_modern_style(self):
        self.setShowGrid(False)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMouseTracking(True)
        self._aligned_columns = set()
        self.setItemDelegate(LmItemDelegate(self))

        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setMinimumSectionSize(34)
        header.setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)


    # Set delegate - with modern style center the header of columns containing only icons
    def setItemDelegate(self, delegate):
        super().setItemDelegate(delegate)
        if LmTheme.Modern and isinstance(delegate, CenteredIconsDelegate):
            for col in delegate._column_list:
                self.align_header(col, QtCore.Qt.AlignmentFlag.AlignCenter)


    # Set item - with modern style align the column header with its content
    def setItem(self, row, col, item):
        super().setItem(row, col, item)
        if LmTheme.Modern:
            if (item is not None) and (col not in self._aligned_columns):
                alignment = QtCore.Qt.AlignmentFlag(item.textAlignment())
                if alignment & (QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignHCenter):
                    self.align_header(col, alignment)
            self.viewport().update()    # The look of a cell can depend on the content of others


    # Align a column header, only once
    def align_header(self, col, alignment):
        self._aligned_columns.add(col)
        header_item = self.horizontalHeaderItem(col)
        if header_item is not None:
            header_item.setTextAlignment(alignment)


    # Follow the mouse to highlight the row under it
    def viewportEvent(self, event):
        if LmTheme.Modern:
            match event.type():
                case QtCore.QEvent.Type.MouseMove:
                    self.set_hover_row(self.rowAt(event.position().toPoint().y()))
                case QtCore.QEvent.Type.Leave | QtCore.QEvent.Type.Wheel:
                    self.set_hover_row(-1)
        return super().viewportEvent(event)


    # Set the highlighted row
    def set_hover_row(self, row):
        if row != self._hover_row:
            self._hover_row = row
            self.viewport().update()


    # Ignore right click to prevent selection
    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.RightButton:
            return
        super().mousePressEvent(event)


    # Setup context menu
    def set_context_menu(self):
        self.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_table_context_menu)


    # Display context menu
    def show_table_context_menu(self, pos):
        menu = QtWidgets.QMenu(self)
        export_action = menu.addAction(lx("Export..."))
        action = menu.exec(self.mapToGlobal(pos))
        if action == export_action:
            self.export_table()


    # Export table's content to a file
    def export_table(self):
        d = ExportTableDialog(self, self._app, self)
        if d.exec():
            d.do_export_table()


### Sorting columns by numeric
class NumericSortItem(QtWidgets.QTableWidgetItem):
    def __lt__(self, other):
        x =  self.data(QtCore.Qt.ItemDataRole.UserRole)
        y = other.data(QtCore.Qt.ItemDataRole.UserRole)
        return (x or 0) < (y or 0)


### Drawing cells - standard for classic & native styles, custom for modern style
class LmItemDelegate(QtWidgets.QStyledItemDelegate):
    # Check if the row must be displayed as inactive, to be overridden
    def is_inactive(self, index):
        return False


    # Set drawing options, selection & background are drawn by the paint method with modern style
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if LmTheme.Modern:
            state = QtWidgets.QStyle.StateFlag
            option.state &= ~(state.State_Selected | state.State_HasFocus | state.State_MouseOver)
            option.backgroundBrush = QtGui.QBrush()
            if index.data(LmQtTools.ItemDataRole.BadgeRole):
                option.text = ""
            elif self.is_inactive(index) and (index.data(QtCore.Qt.ItemDataRole.ForegroundRole) is None):
                option.palette.setColor(QtGui.QPalette.ColorRole.Text, LmTheme.color("muted"))


    def paint(self, painter, option, index):
        if LmTheme.Modern:
            self.paint_background(painter, option, index)
        super().paint(painter, option, index)
        if LmTheme.Modern:
            if index.data(LmQtTools.ItemDataRole.BadgeRole):
                self.paint_badge(painter, option, index)
            elif index.data(LmQtTools.ItemDataRole.UnreachableRole):
                self.paint_unreachable(painter, option, index)


    # Draw cell background and bottom separator
    def paint_background(self, painter, option, index):
        table = option.widget
        selected = bool(option.state & QtWidgets.QStyle.StateFlag.State_Selected)
        background = index.data(QtCore.Qt.ItemDataRole.BackgroundRole)
        if background is not None:
            painter.fillRect(option.rect, background)
        elif selected:
            painter.fillRect(option.rect, LmTheme.color("accent_bg"))
        elif isinstance(table, LmTableWidget) and (index.row() == table._hover_row):
            painter.fillRect(option.rect, LmTheme.color("hover"))

        # Selection mark on the first visible column
        if selected and isinstance(table, QtWidgets.QTableView) and (table.horizontalHeader().sectionPosition(index.column()) == 0):
            painter.fillRect(option.rect.x(), option.rect.y(), 3, option.rect.height(), LmTheme.color("accent"))

        painter.fillRect(option.rect.x(), option.rect.bottom(), option.rect.width(), 1, LmTheme.color("line"))


    # Draw cell text as a badge
    def paint_badge(self, painter, option, index):
        text = str(index.data()).capitalize()
        metrics = option.fontMetrics
        height = min(metrics.height() + 4, option.rect.height() - 4)
        width = min(metrics.horizontalAdvance(text) + height, option.rect.width() - 6)
        rect = QtCore.QRectF(option.rect.x() + 3, option.rect.center().y() - (height / 2), width, height)

        painter.save()
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(LmTheme.color("unknown_bg"))
        painter.drawRoundedRect(rect, height / 2, height / 2)
        painter.setFont(option.font)
        painter.setPen(LmTheme.color("error"))
        text = metrics.elidedText(text, QtCore.Qt.TextElideMode.ElideRight, int(width - (height / 2)))
        painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()


    # Draw an unreachable icon after the text
    def paint_unreachable(self, painter, option, index):
        text = index.data()
        if text:
            item_option = QtWidgets.QStyleOptionViewItem(option)
            self.initStyleOption(item_option, index)    # To get the font really used
            size = 13
            x = option.rect.x() + 9 + QtGui.QFontMetrics(item_option.font).horizontalAdvance(text)
            if (x + size) <= option.rect.right():
                pixmap = LmTheme.svg_pixmap("unlink", "error", size)
                painter.drawPixmap(x, option.rect.center().y() - (size // 2), pixmap)


### Drawing centered icons, rows are displayed as inactive if a status column is given and its value is false
class CenteredIconsDelegate(LmItemDelegate):
    def __init__(self, parent, column_list, status_column=None):
        super().__init__(parent)
        self._column_list = column_list
        self._status_column = status_column

    def is_inactive(self, index):
        return (self._status_column is not None) and not index.siblingAtColumn(self._status_column).data(QtCore.Qt.ItemDataRole.UserRole)

    def paint(self, painter, option, index):
        if index.column() in self._column_list:
            icon = index.data(QtCore.Qt.ItemDataRole.DecorationRole)
            if icon is not None:
                if LmTheme.Modern:
                    self.paint_background(painter, option, index)
                    painter.save()
                    if self.is_inactive(index):
                        painter.setOpacity(0.5)
                    height = min(ICON_SIZE, option.rect.height() - 4)
                    rect = QtCore.QRect(option.rect.x(), 0, option.rect.width(), height)
                    rect.moveCenter(option.rect.center())
                    icon.paint(painter, rect)
                    painter.restore()
                else:
                    icon.paint(painter, option.rect)
                return
        super().paint(painter, option, index)


### Drawing centered icons in QHeaderView
class CenteredIconHeaderView(QtWidgets.QHeaderView):
    def __init__(self, parent, column_list):
        super().__init__(QtCore.Qt.Orientation.Horizontal, parent)
        self._column_list = column_list

    def paintSection(self, painter, rect, index):
        if index in self._column_list:
            # If icon, first draw the column's normally - ensure title is an empty string during drawing
            model = self.model()
            title = model.headerData(index, QtCore.Qt.Orientation.Horizontal, QtCore.Qt.ItemDataRole.DisplayRole)
            model.setHeaderData(index, QtCore.Qt.Orientation.Horizontal, "", QtCore.Qt.ItemDataRole.DisplayRole)
            painter.save()
            super().paintSection(painter, rect, index)
            painter.restore()
            model.setHeaderData(index, QtCore.Qt.Orientation.Horizontal, title, QtCore.Qt.ItemDataRole.DisplayRole)

            # Then draw the icon stored in DisplayRole on top
            icon = self.model().headerData(index, QtCore.Qt.Orientation.Horizontal, LmQtTools.ItemDataRole.IconRole)
            if icon is not None:
                if LmTheme.Modern:
                    rect = rect.adjusted(0, 4, 0, -4)
                icon.paint(painter, rect)
        else:
            super().paintSection(painter, rect, index)
