### Livebox Monitor network map tab module ###

import math
import time

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app import LmConfig, LmQtTools
from LiveboxMonitor.app.LmConfig import LmConf
from LiveboxMonitor.app.LmTheme import LmTheme, DEVICE_ICONS_MODERN
from LiveboxMonitor.app.LmThread import LmThread
from LiveboxMonitor.app.LmSvgIcons import DEVICE_SVG_ICONS
from LiveboxMonitor.tabs.LmDeviceListTab import LmDeviceList, DevCol
from LiveboxMonitor.lang.LmLanguages import get_map_label as lx
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Tab name
TAB_NAME = "networkMapTab"

# Static Config
CHECK_FREQUENCY = 60000     # 1mn - frequency of topology refresh while the tab is displayed, in ms
UPDATE_DELAY = 250          # Delay to update the map once for a series of changes, in ms
MIN_ZOOM = 0.15
MAX_ZOOM = 3.0
GRID_STEP = 36              # Distance between the dots of the background

# Device types identifying a network switch
SWITCH_TYPES = ["Switch4", "Switch8"]

# Common virtual NIC prefixes, used only as hints. MACs can be overridden or retained after migration.
# References: https://www.wireshark.org/download/automated/data/manuf
# https://libvirt.org/formatdomain.html and https://www.virtualbox.org/manual/ch06.html
# https://github.com/eudev-project/eudev/blob/master/rule_generator/75-persistent-net-generator.rules
# https://www.nutanix.com/content/dam/nutanix/documents/certifications/ahv-admin.pdf
VIRTUAL_MAC_PREFIXES = {
    "BC2411": "Proxmox VE",
    "525400": "QEMU/KVM",
    "545200": "libvirt",     # Older libvirt versions
    "000569": "VMware",
    "000C29": "VMware",
    "001C14": "VMware",
    "005056": "VMware",
    "00155D": "Hyper-V",
    "080027": "VirtualBox",
    "00163E": "Xen",
    "001C42": "Parallels",
    "506B8D": "Nutanix AHV",
    "589CFC": "bhyve / FreeBSD",
    "0021F6": "Oracle VM",
    "0003FF": "Microsoft Virtual PC / Virtual Server",
    "000F4B": "Virtual Iron",
}

# Identifiers of the nodes not corresponding to a Livebox interface or device
ID_LIVEBOX = "#LIVEBOX#"
ID_WIFI = "#WIFI#"
ID_ETHERNET = "#ETHERNET#"
ID_SWITCH = "#SWITCH#"      # Saved position prefix for Ethernet groups and identified switches

# Node kinds
KIND_LIVEBOX = "livebox"
KIND_GROUP = "group"
KIND_INTERFACE = "interface"
KIND_SWITCH = "switch"
KIND_REPEATER = "repeater"
KIND_DEVICE = "device"

# Node radius & distance to parent node per kind
RADIUS = {KIND_LIVEBOX: 50, KIND_GROUP: 25, KIND_INTERFACE: 18, KIND_SWITCH: 25, KIND_REPEATER: 30, KIND_DEVICE: 22}
DISTANCE = {KIND_GROUP: 140, KIND_INTERFACE: 88, KIND_SWITCH: 112, KIND_REPEATER: 125, KIND_DEVICE: 118}

# Link types with their theme color
LINK_NONE = "map_off"
LINK_LIVEBOX = "map_livebox"
LINK_ETHERNET = "map_eth"
LINK_WIFI = "map_wifi"
LINK_BANDS = {"2.4": "map_wifi2", "5": "map_wifi5", "6": "map_wifi6"}
WIFI_LINKS = [LINK_WIFI, *LINK_BANDS.values()]

LABEL_WIDTH = 176           # Max width of node texts


# ################################ Map node data ################################
class MapNode:
    def __init__(self, node_id, kind, name, details="", link=LINK_NONE, icon=None, active=True):
        self._id = node_id
        self._place_id = node_id        # Identifier to remember the position
        self._kind = kind
        self._name = name
        self._details = details
        self._link = link               # Type of the link with the parent
        self._icon = icon               # SVG icon name, or device type key for devices
        self._active = active
        self._rating = None             # Wifi signal quality from 0 to 5
        self._unknown = False           # Device without local name
        self._device_key = None
        self._mac = ""
        self._tooltip = ""
        self._parent = None
        self._children = []


    ### Add a child node
    def add(self, node):
        node._parent = self
        self._children.append(node)
        return node


    ### Move to another parent
    def move_to(self, parent):
        self._parent._children.remove(self)
        parent.add(self)


    ### Iterate on the node and all nodes behind
    def walk(self):
        yield self
        for child in self._children:
            yield from child.walk()


    ### Count end nodes
    def leaves(self):
        return sum(child.leaves() for child in self._children) or 1


    ### All what is displayed, to detect changes
    def look(self):
        return (self._kind, self._name, self._details, self._link, self._icon, self._active, self._rating, self._unknown, self._tooltip)


    ### Virtualization platform suggested by the device MAC, if any
    def virtual_platform(self):
        if self._kind == KIND_DEVICE and len(self._mac) == 12 and all(c in "0123456789ABCDEF" for c in self._mac):
            return VIRTUAL_MAC_PREFIXES.get(self._mac[:6])


# ################################ Map layout ################################
# Positions are stored by node place id as [parent place id, x, y], x & y being relative to the parent
class MapLayout:
    ### Space taken by a node around its center, including its texts: half width, above, below
    @staticmethod
    def extent(node):
        radius = RADIUS[node._kind]
        if node._kind == KIND_LIVEBOX:
            return 84, 84, 125
        width = {KIND_DEVICE: 58, KIND_REPEATER: 58, KIND_SWITCH: 48}.get(node._kind, 34)
        if node._kind == KIND_GROUP and node._icon == "server":
            width = 48
        return width + 7, radius + (17 if node._unknown else 8), radius + (45 if node._details else 27)


    ### Compute the overlap between two nodes at given positions, returns x & y overlaps or None
    @staticmethod
    def overlap(node_a, pos_a, node_b, pos_b):
        width_a, up_a, down_a = MapLayout.extent(node_a)
        width_b, up_b, down_b = MapLayout.extent(node_b)
        x = width_a + width_b - abs(pos_a[0] - pos_b[0])
        if x <= 0:
            return None
        y = (down_a + up_b if pos_b[1] > pos_a[1] else down_b + up_a) - abs(pos_b[1] - pos_a[1])
        return (x, y) if y > 0 else None


    ### Compute the full layout: each branch opens away from the Livebox, returns absolute positions by node id
    @staticmethod
    def compute(root):
        positions = {root._id: [0.0, 0.0]}
        if root._children:
            # Share the space between the Livebox children, first half on the left and second one on the right
            angles = [math.pi, 0.0]
            weights = [child.leaves() for child in root._children]
            for i, child in enumerate(root._children):
                angle = angles[i] if i < 2 else math.pi / 2
                share = 2 * math.pi * weights[i] / sum(weights)
                fan = max(2.2, min(share, 3.4 if i < 2 else 1.5))
                distance = DISTANCE[child._kind] if i < 2 else DISTANCE[child._kind] * (1 + (0.4 * i))
                positions[child._id] = [distance * math.cos(angle), distance * math.sin(angle)]
                MapLayout.place_children(child, angle - (fan / 2), angle + (fan / 2), positions)
        MapLayout.separate(root, positions)
        return positions


    ### Place all nodes behind a node between two angles
    @staticmethod
    def place_children(node, start, end, positions):
        children = node._children
        if not children:
            return
        x, y = positions[node._id]
        weights = [child.leaves() + 0.35 for child in children]
        total = sum(weights)

        # Use several rings if there are too many nodes for a single one
        needed = 95 * len(children) / (end - start)
        angle = start
        for i, child in enumerate(children):
            width = (end - start) * weights[i] / total
            middle = angle + (width / 2)
            distance = DISTANCE[child._kind]
            rings = max(1, min(4, math.ceil(needed / (distance * 1.4))))
            distance = max(distance, needed / rings) * (1 + (0.65 * (i % rings)))
            positions[child._id] = [x + (distance * math.cos(middle) * 1.25), y + (distance * math.sin(middle))]
            if child._children:
                fan = max(min(max(width, 0.8 * len(child._children)), 4.2), 0.4)
                MapLayout.place_children(child, middle - (fan / 2), middle + (fan / 2), positions)
            angle += width


    ### Push the nodes until they don't overlap
    @staticmethod
    def separate(root, positions):
        nodes = list(root.walk())
        home = {i: tuple(p) for i, p in positions.items()}
        for step in range(800):
            nodes.sort(key=lambda n: positions[n._id][0])
            moved = False
            for i, a in enumerate(nodes):
                pos_a = positions[a._id]
                for b in nodes[i + 1:]:
                    pos_b = positions[b._id]
                    if (pos_b[0] - pos_a[0]) > 180:     # Sorted, all next ones are further
                        break
                    overlap = MapLayout.overlap(a, pos_a, b, pos_b)
                    if overlap is None:
                        continue
                    moved = True
                    axis = 0 if overlap[0] < overlap[1] else 1
                    delta = (overlap[axis] * 0.3) + 0.5
                    if pos_b[axis] < pos_a[axis]:
                        delta = -delta
                    if a is not root:
                        pos_a[axis] -= delta
                    if b is not root:
                        pos_b[axis] += delta
            if not moved:
                break
            if step < 120:      # Stay as close as possible to the ideal position
                for n in nodes:
                    if n is not root:
                        p = positions[n._id]
                        p[0] += (home[n._id][0] - p[0]) * 0.02
                        p[1] += (home[n._id][1] - p[1]) * 0.02


    ### Find a free position for a node close to its parent, others don't move, returns the absolute position
    # Branch is the list of (node, x, y) to place with it, itself included, x & y being relative to the node
    @staticmethod
    def find_position(node, branch, positions, nodes):
        parent = node._parent
        x, y = positions[parent._id]
        if parent._parent is None:
            direction = 0.0
        else:
            grand_x, grand_y = positions[parent._parent._id]
            direction = math.atan2(y - grand_y, x - grand_x)

        best = None
        best_overlap = None
        for ring in range(8):
            distance = DISTANCE[node._kind] * (1 + (ring * 0.45))
            for i in range(25):
                angle = direction + (((i + 1) // 2) * (1 if i % 2 else -1) * math.pi / 12)
                pos = [x + (distance * math.cos(angle) * 1.25), y + (distance * math.sin(angle))]
                total = 0
                for n, dx, dy in branch:
                    node_pos = (pos[0] + dx, pos[1] + dy)
                    for other in nodes:
                        overlap = MapLayout.overlap(n, node_pos, other, positions[other._id])
                        if overlap is not None:
                            total += overlap[0] * overlap[1]
                if not total:
                    return pos
                if (best_overlap is None) or (total < best_overlap):
                    best = pos
                    best_overlap = total
        return best


# ################################ Link between two nodes ################################
class MapLinkItem(QtWidgets.QGraphicsItem):
    def __init__(self, parent_item, child_item):
        super().__init__()
        self._parent_item = parent_item
        self._child_item = child_item
        self.setZValue(-1)
        self.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)


    ### Get the line between the borders of both nodes
    def line(self):
        line = QtCore.QLineF(self._parent_item.pos(), self._child_item.pos())
        length = line.length()
        start = RADIUS[self._parent_item._node._kind]
        end = RADIUS[self._child_item._node._kind]
        if length <= (start + end):
            return QtCore.QLineF(line.p1(), line.p1())
        return QtCore.QLineF(line.pointAt(start / length), line.pointAt(1 - (end / length)))


    def boundingRect(self):
        line = self.line()
        return QtCore.QRectF(line.p1(), line.p2()).normalized().adjusted(-8, -8, 8, 8)


    def paint(self, painter, option, widget=None):
        line = self.line()
        if line.isNull():
            return
        node = self._child_item._node
        parent = self._parent_item._node
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        end = LmTheme.color(node._link if node._active else LINK_NONE)
        if not node._active:
            strokes = ((1.2, 140),)
            start = end
        else:
            strokes = ((9, 22), (5, 45), (1.8, 255))    # Glow then line
            start = end if parent._kind == KIND_LIVEBOX else LmTheme.color(parent._link if parent._active else LINK_NONE)
        dashed = (node._link in WIFI_LINKS) and (node._kind in (KIND_DEVICE, KIND_REPEATER, KIND_SWITCH))
        for width, alpha in strokes:
            gradient = QtGui.QLinearGradient(line.p1(), line.p2())
            start.setAlpha(alpha)
            end.setAlpha(alpha)
            gradient.setColorAt(0, start)
            gradient.setColorAt(1, end)
            pen = QtGui.QPen(QtGui.QBrush(gradient), width)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            if dashed and (width < 3):
                pen.setWidthF(width * 1.3)
                pen.setDashPattern([1, 3.2])
            painter.setPen(pen)
            painter.drawLine(line)


# ################################ Node ################################
class MapNodeItem(QtWidgets.QGraphicsItem):
    def __init__(self, view, node):
        super().__init__()
        self._view = view
        self._node = None
        self._links = []
        self._hover = False
        self._icon_cache = None
        self._name_font = QtGui.QFont(view.font())
        self._name_font.setWeight(QtGui.QFont.Weight.DemiBold)
        self._details_font = QtGui.QFont(view.font())
        self._details_font.setPixelSize(12)
        self._badge_font = QtGui.QFont(view.font())
        self._badge_font.setPixelSize(10)
        self.setFlags(self.GraphicsItemFlag.ItemIsMovable | self.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setCacheMode(self.CacheMode.DeviceCoordinateCache)     # Texts & glows are slow to draw
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(QtCore.Qt.MouseButton.LeftButton)
        self.set_node(node)


    ### Set node data, redraw only if something changed
    def set_node(self, node):
        if (self._node is None) or (node.look() != self._node.look()):
            self.prepareGeometryChange()
            self._icon_cache = None
            size = {KIND_LIVEBOX: 19, KIND_INTERFACE: 13, KIND_DEVICE: 13}.get(node._kind, 14)
            self._name_font.setPixelSize(size)
            metrics = QtGui.QFontMetricsF(self._name_font)
            self._name = metrics.elidedText(node._name, QtCore.Qt.TextElideMode.ElideRight, LABEL_WIDTH)
            self._name_width = metrics.horizontalAdvance(self._name)
            metrics = QtGui.QFontMetricsF(self._details_font)
            self._details = metrics.elidedText(node._details, QtCore.Qt.TextElideMode.ElideMiddle, LABEL_WIDTH)
            if LmConf.Tooltips:
                self.setToolTip(node._tooltip)
            self.update()
        self._node = node


    ### Get vertical position of the name
    def label_top(self):
        radius = RADIUS[self._node._kind]
        return (radius * 1.34) + 4 if self._node._kind == KIND_LIVEBOX else radius + 5


    def boundingRect(self):
        radius = RADIUS[self._node._kind] * 1.75
        width = max(radius, (LABEL_WIDTH / 2) + 4)
        return QtCore.QRectF(-width, -radius, 2 * width, radius + self.label_top() + 40)


    ### Clickable area: only the node and its name
    def shape(self):
        radius = RADIUS[self._node._kind] + 2
        path = QtGui.QPainterPath()
        path.setFillRule(QtCore.Qt.FillRule.WindingFill)
        path.addEllipse(QtCore.QPointF(0, 0), radius, radius)
        path.addRect(QtCore.QRectF(-self._name_width / 2, self.label_top(), self._name_width, 34 if self._details else 18))
        return path


    ### Links follow the node
    def itemChange(self, change, value):
        if change == self.GraphicsItemChange.ItemPositionHasChanged:
            for link in self._links:
                link.prepareGeometryChange()
        return super().itemChange(change, value)


    def hoverEnterEvent(self, event):
        self._hover = True
        self.update()


    def hoverLeaveEvent(self, event):
        self._hover = False
        self.update()


    ### Mouse events - all what is behind the node moves with it
    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self._view.start_drag(self)


    def mouseMoveEvent(self, event):
        before = self.pos()
        super().mouseMoveEvent(event)
        self._view.drag_branch(self, self.pos() - before)


    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self._view.end_drag()


    def mouseDoubleClickEvent(self, event):
        if self._node._device_key:
            self._view._device_double_clicked.emit(self._node._device_key)


    ### Draw a centered text, with an outline to remain readable over the links
    def draw_text(self, painter, y, font, text, color):
        metrics = QtGui.QFontMetricsF(font)
        path = QtGui.QPainterPath()
        path.addText(QtCore.QPointF(-metrics.horizontalAdvance(text) / 2, y + metrics.ascent()), font, text)
        outline = LmTheme.color("map_edge")
        outline.setAlpha(225)
        painter.setPen(QtGui.QPen(outline, 4, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap, QtCore.Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.fillPath(path, LmTheme.color(color))


    ### Get the icon pixmap & its opacity
    def icon(self):
        if self._icon_cache is None:
            node = self._node
            opacity = 1.0
            if node._kind in (KIND_DEVICE, KIND_REPEATER) and node._icon not in ("virtual-machine", "server"):
                device_type = next((t for t in LmConfig.DEVICE_TYPES if t["Key"] == node._icon), {"Key": "Unknown", "Icon": "e_default_device.png"})
                pixmap = LmConf.get_device_icon(device_type)
                if ((LmConf.DeviceIcons == DEVICE_ICONS_MODERN) and not device_type.get("Custom", False)
                        and (device_type["Key"] in DEVICE_SVG_ICONS)):
                    pixmap = LmTheme.tinted_pixmap(pixmap, "map_text" if node._active else "map_off")
                elif not node._active:      # Colored icon
                    opacity = 0.4
            else:
                pixmap = LmTheme.svg_pixmap(node._icon, node._link if node._active else "map_off", RADIUS[node._kind], 4)
            self._icon_cache = (pixmap, opacity)
        return self._icon_cache


    def paint(self, painter, option, widget=None):
        node = self._node
        radius = RADIUS[node._kind]
        center = QtCore.QPointF(0, 0)
        circle = QtCore.QRectF(-radius, -radius, 2 * radius, 2 * radius)
        no_pen = QtCore.Qt.PenStyle.NoPen
        no_brush = QtCore.Qt.BrushStyle.NoBrush
        color = LmTheme.color(node._link if node._active else LINK_NONE)
        painter.setRenderHints(QtGui.QPainter.RenderHint.Antialiasing | QtGui.QPainter.RenderHint.SmoothPixmapTransform)

        # Halo
        if node._active or self._hover:
            glow = QtGui.QRadialGradient(center, radius * 1.7)
            glow_color = QtGui.QColor(color)
            glow_color.setAlpha(130 if self._hover else 65)
            glow.setColorAt(0.5, glow_color)
            glow_color.setAlpha(0)
            glow.setColorAt(1, glow_color)
            painter.setPen(no_pen)
            painter.setBrush(glow)
            painter.drawEllipse(center, radius * 1.7, radius * 1.7)

        # Shape
        gradient = QtGui.QLinearGradient(QtCore.QPointF(0, -radius), QtCore.QPointF(0, radius))
        gradient.setColorAt(0, LmTheme.color("map_node_top"))
        gradient.setColorAt(1, LmTheme.color("map_node_bottom"))
        painter.setBrush(gradient)
        painter.setPen(QtGui.QPen(color, 2.4 if node._kind == KIND_LIVEBOX else 1.8 if node._active else 1.2))
        if node._kind == KIND_INTERFACE:
            angles = [math.radians(60 * i) for i in range(6)]
            painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(radius * math.cos(a), radius * math.sin(a)) for a in angles]))
        elif node._kind == KIND_SWITCH:
            painter.drawRoundedRect(circle.adjusted(0, radius * 0.2, 0, -radius * 0.2), 9, 9)
        elif node._rating is None:
            painter.drawEllipse(center, radius, radius)
        else:       # The ring is the signal quality, in five segments
            painter.setPen(no_pen)
            painter.drawEllipse(center, radius - 1, radius - 1)
            painter.setBrush(no_brush)
            quality = LmTheme.color("error" if node._rating <= 1 else "warn" if node._rating <= 2 else "good")
            for i in range(5):
                pen = QtGui.QPen(quality if i < node._rating else LmTheme.color("map_off"), 3 if i < node._rating else 1.5)
                pen.setCapStyle(QtCore.Qt.PenCapStyle.FlatCap)
                painter.setPen(pen)
                painter.drawArc(circle, (85 - (i * 72)) * 16, -62 * 16)

        # Broken rings around the Livebox
        if node._kind == KIND_LIVEBOX:
            painter.setBrush(no_brush)
            for factor, alpha, span in ((1.18, 200, 70), (1.34, 90, 40)):
                color.setAlpha(alpha)
                painter.setPen(QtGui.QPen(color, 1.6))
                size = radius * factor
                for start in (20, 140, 260):
                    painter.drawArc(QtCore.QRectF(-size, -size, 2 * size, 2 * size), start * 16, span * 16)

        # Icon
        pixmap, opacity = self.icon()
        if not pixmap.isNull():
            size = QtCore.QSizeF(pixmap.size())
            size.scale(QtCore.QSizeF(radius * 1.08, radius * 1.08), QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding)     # Livebox icons have side margins
            painter.setOpacity(opacity)
            painter.drawPixmap(QtCore.QRectF(QtCore.QPointF(-size.width() / 2, -size.height() / 2), size), pixmap, QtCore.QRectF(pixmap.rect()))
            painter.setOpacity(1)

        # Texts
        top = self.label_top()
        self.draw_text(painter, top, self._name_font, self._name, "map_text" if node._active else "map_muted")
        if self._details:
            top += 24 if node._kind == KIND_LIVEBOX else 17
            self.draw_text(painter, top, self._details_font, self._details, "map_muted")

        # Badge
        if node._unknown:
            text = lx("Unknown")
            width = QtGui.QFontMetricsF(self._badge_font).horizontalAdvance(text) + 12
            badge = QtCore.QRectF(-width / 2, -radius - 11, width, 15)
            painter.setBrush(LmTheme.color("map_badge"))
            painter.setPen(QtGui.QPen(LmTheme.color("error"), 0.8))
            painter.drawRoundedRect(badge, 7.5, 7.5)
            painter.setFont(self._badge_font)
            painter.drawText(badge, QtCore.Qt.AlignmentFlag.AlignCenter, text)


# ################################ Map view ################################
class MapView(QtWidgets.QGraphicsView):
    _device_double_clicked = QtCore.pyqtSignal(str)     # Device key
    _positions_changed = QtCore.pyqtSignal()            # Nodes moved by the user
    _drag_ended = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root = None
        self._items = {}
        self._link_items = {}
        self._offsets = {}          # Known positions by node id, kept also for hidden nodes
        self._auto_fit = True       # Until the user changes the zoom or the displayed part
        self._panels = []
        self._dragged = None
        self._drag_moved = False

        self.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.setDragMode(self.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumSize(300, 200)
        self.setScene(QtWidgets.QGraphicsScene(-20000, -20000, 40000, 40000, self))


    ### Add a floating panel in a corner
    def add_panel(self, widgets, corner):
        panel = QtWidgets.QFrame(self, objectName="mapPanel")
        panel.setAutoFillBackground(True)
        panel.setCursor(QtCore.Qt.CursorShape.ArrowCursor)
        box = QtWidgets.QHBoxLayout(panel)
        box.setContentsMargins(10, 6, 10, 6)
        box.setSpacing(8)
        for widget in widgets:
            box.addWidget(widget)
        self._panels.append((panel, corner))


    ### Move the panels in their corner
    def place_panels(self):
        margin = 12
        for panel, corner in self._panels:
            panel.adjustSize()
            left = corner in (QtCore.Qt.Corner.TopLeftCorner, QtCore.Qt.Corner.BottomLeftCorner)
            top = corner in (QtCore.Qt.Corner.TopLeftCorner, QtCore.Qt.Corner.TopRightCorner)
            panel.move(margin if left else self.width() - panel.width() - margin,
                       margin if top else self.height() - panel.height() - margin)


    ### Set the known positions
    def set_offsets(self, offsets):
        self._offsets = offsets


    ### Set the tree to display, nodes already displayed don't move
    def set_tree(self, root):
        structure_changed = (self._root is None) or ({n._id for n in root.walk()} != set(self._items))
        self._root = root
        nodes = list(root.walk())

        # Remove obsolete nodes & links
        parents = {n._id: n._parent._id for n in nodes if n._parent}
        for node_id, link in list(self._link_items.items()):
            if link._parent_item._node._id != parents.get(node_id):
                structure_changed = True
                link._parent_item._links.remove(link)
                link._child_item._links.remove(link)
                self.scene().removeItem(link)
                del self._link_items[node_id]
        ids = {n._id for n in nodes}
        for node_id in [i for i in self._items if i not in ids]:
            self.scene().removeItem(self._items.pop(node_id))

        # Create or update nodes, then create links
        for node in nodes:
            item = self._items.get(node._id)
            if item is None:
                item = MapNodeItem(self, node)
                self._items[node._id] = item
                self.scene().addItem(item)
            else:
                item.set_node(node)
        for node in nodes:
            if node._parent and (node._id not in self._link_items):
                link = MapLinkItem(self._items[node._parent._id], self._items[node._id])
                link._parent_item._links.append(link)
                link._child_item._links.append(link)
                self._link_items[node._id] = link
                self.scene().addItem(link)

        if structure_changed:
            self.place_nodes()
            if self._auto_fit:
                self.fit()
        self.viewport().update()


    ### Get the known position of a node relative to its parent, returns None if unknown or if its parent has changed
    def known_offset(self, node):
        offset = self._offsets.get(node._place_id)
        return offset[1:] if offset and node._parent and (offset[0] == node._parent._place_id) else None


    ### Get the nodes behind a node having a known position, itself included, as a list of (node, x, y) relative to it
    def known_branch(self, node, x=0, y=0):
        branch = [(node, x, y)]
        for child in node._children:
            offset = self.known_offset(child)
            if offset:
                branch += self.known_branch(child, x + offset[0], y + offset[1])
        return branch


    ### Place all nodes from known positions, computing the missing ones
    def place_nodes(self):
        nodes = list(self._root.walk())
        if not any(self.known_offset(n) for n in nodes):
            positions = MapLayout.compute(self._root)
        else:
            base = self._items[self._root._id].pos()
            branch = self.known_branch(self._root, base.x(), base.y())
            positions = {n._id: [x, y] for n, x, y in branch}
            placed = [n for n, _, _ in branch]
            for node in nodes:      # Parents always come first
                if node._id not in positions:
                    branch = self.known_branch(node)
                    x, y = MapLayout.find_position(node, branch, positions, placed)
                    for n, dx, dy in branch:
                        positions[n._id] = [x + dx, y + dy]
                        placed.append(n)
        for node in nodes:
            self._items[node._id].setPos(*positions[node._id])
        self.save_offsets()


    ### Remember current positions
    def save_offsets(self):
        for node in self._root.walk():
            if node._parent:
                offset = self._items[node._id].pos() - self._items[node._parent._id].pos()
                self._offsets[node._place_id] = [node._parent._place_id, offset.x(), offset.y()]


    ### Forget all positions and compute them again
    def reset_layout(self):
        self._offsets = {}
        if self._root:
            self.place_nodes()
        self.fit()


    ### Drag of a node by the user
    def start_drag(self, item):
        self._dragged = item
        self._drag_moved = False


    def drag_branch(self, item, delta):
        if delta.isNull():
            return
        self._drag_moved = True
        for node in item._node.walk():
            if node is not item._node:
                child = self._items[node._id]
                child.setPos(child.pos() + delta)


    def end_drag(self):
        moved = self._drag_moved
        self._dragged = None
        self._drag_moved = False
        if moved:
            self.save_offsets()
            self._positions_changed.emit()
        self._drag_ended.emit()


    def is_dragging(self):
        return self._dragged is not None


    ### Adjust the zoom to see everything, not behind the panels
    def fit(self):
        self._auto_fit = True
        if not self._items:
            return
        rect = QtCore.QRectF()
        for item in self._items.values():
            rect = rect.united(item.sceneBoundingRect())
        width = max(self.viewport().width() - 16, 50)
        height = max(self.viewport().height() - (2 * 54), 50)
        zoom = max(min(width / rect.width(), height / rect.height(), 1.4), MIN_ZOOM)
        self.setTransform(QtGui.QTransform.fromScale(zoom, zoom))
        self.centerOn(rect.center())


    ### Change the zoom
    def zoom(self, factor, center=False):
        current = self.transform().m11()
        factor = max(min(current * factor, MAX_ZOOM), MIN_ZOOM) / current
        if center:
            self.setTransformationAnchor(self.ViewportAnchor.AnchorViewCenter)
        self.scale(factor, factor)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self._auto_fit = False


    def wheelEvent(self, event):
        self.zoom(1.0015 ** event.angleDelta().y())
        event.accept()


    ### Moving the background changes the displayed part
    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if (event.buttons() & QtCore.Qt.MouseButton.LeftButton) and not self.is_dragging():
            self._auto_fit = False


    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.place_panels()
        if self._auto_fit:
            self.fit()


    def drawBackground(self, painter, rect):
        view_rect = QtCore.QRectF(self.viewport().rect())
        painter.save()
        painter.resetTransform()
        gradient = QtGui.QRadialGradient(view_rect.center(), max(view_rect.width() * 0.62, 1))
        gradient.setColorAt(0, LmTheme.color("map_center"))
        gradient.setColorAt(1, LmTheme.color("map_edge"))
        painter.fillRect(view_rect, gradient)
        painter.restore()

        # Dots, useless if too close
        if self.transform().m11() >= 0.4:
            pen = QtGui.QPen(LmTheme.color("map_grid"), 2)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            columns = range(math.floor(rect.left() / GRID_STEP), math.ceil(rect.right() / GRID_STEP) + 1)
            rows = range(math.floor(rect.top() / GRID_STEP), math.ceil(rect.bottom() / GRID_STEP) + 1)
            painter.drawPoints(QtGui.QPolygonF([QtCore.QPointF(x * GRID_STEP, y * GRID_STEP) for x in columns for y in rows]))


# ################################ LmMap class ################################
class LmMap:

    ### Create network map tab
    def create_map_tab(self):
        self.map_tab_init()
        self._map_tab = QtWidgets.QWidget(objectName=TAB_NAME)

        # Refresh button - moved to the page header with modern style
        self._map_refresh_button = QtWidgets.QPushButton(lx("Refresh"), self._map_tab, objectName="refresh")
        self._map_refresh_button.clicked.connect(self.map_refresh_button_click)

        # Map
        self._map_view = MapView(self._map_tab)
        self._map_view._device_double_clicked.connect(self.map_device_double_click)
        self._map_view._positions_changed.connect(self.save_map_positions)
        self._map_view._drag_ended.connect(self.map_changed)
        self._map_view.set_offsets(self.load_map_positions())

        # Options
        self._map_inactive_checkbox = QtWidgets.QCheckBox(lx("Inactive devices"), objectName="showInactive")
        self._map_inactive_checkbox.setChecked(LmConf.NetworkMap.get("Inactive", True))
        self._map_unused_checkbox = QtWidgets.QCheckBox(lx("Unused interfaces"), objectName="showUnused")
        self._map_unused_checkbox.setChecked(LmConf.NetworkMap.get("Unused", True))
        for checkbox in (self._map_inactive_checkbox, self._map_unused_checkbox):
            checkbox.clicked.connect(self.map_option_click)
        self._map_view.add_panel([self._map_inactive_checkbox, self._map_unused_checkbox], QtCore.Qt.Corner.TopRightCorner)

        # Legend
        legend = []
        for color, name in ((LINK_ETHERNET, lx("Ethernet")), ("map_wifi2", "2.4 GHz"), ("map_wifi5", "5 GHz"),
                            ("map_wifi6", "6 GHz"), (LINK_NONE, lx("Inactive"))):
            mark = QtWidgets.QLabel()
            mark.setFixedSize(16, 3)
            mark.setStyleSheet(f"background: {LmTheme.Colors[color]};")
            legend += [mark, QtWidgets.QLabel(name)]
        self._map_view.add_panel(legend, QtCore.Qt.Corner.BottomLeftCorner)

        # Controls
        zoom_out_button = QtWidgets.QPushButton("−", objectName="zoomOut")
        zoom_out_button.clicked.connect(lambda: self._map_view.zoom(1 / 1.25, True))
        zoom_in_button = QtWidgets.QPushButton("+", objectName="zoomIn")
        zoom_in_button.clicked.connect(lambda: self._map_view.zoom(1.25, True))
        for button in (zoom_out_button, zoom_in_button):
            button.setFixedWidth(38)
        fit_button = QtWidgets.QPushButton(lx("Fit"), objectName="fitMap")
        fit_button.clicked.connect(self._map_view.fit)
        reset_button = QtWidgets.QPushButton(lx("Reset layout"), objectName="resetMap")
        reset_button.clicked.connect(self.map_reset_button_click)
        self._map_view.add_panel([zoom_out_button, zoom_in_button, fit_button, reset_button], QtCore.Qt.Corner.BottomRightCorner)

        # Layout
        vbox = QtWidgets.QVBoxLayout()
        if not LmTheme.Modern:
            self._map_subtitle = QtWidgets.QLabel()
            header_box = QtWidgets.QHBoxLayout()
            header_box.addWidget(self._map_subtitle, 1)
            header_box.addWidget(self._map_refresh_button, 0)
            vbox.addLayout(header_box, 0)
        vbox.addWidget(self._map_view, 1)
        self._map_tab.setLayout(vbox)

        LmConfig.set_tooltips(self._map_tab, "map")
        self._map_view.place_panels()
        self._tab_widget.addTab(self._map_tab, lx("Map"))


    ### Init the map data
    def map_tab_init(self):
        self._map_interfaces = {}       # Livebox & repeaters interfaces by key
        self._map_owners = {}           # Device key owning each interface, including the ones not displayed
        self._map_links = {}            # Interface or device key to which each device is connected
        self._map_signals = {}          # Signal strength & noise ratio by device key
        self._map_livebox_key = None
        self._map_livebox_ip = ""
        self._map_pending = False       # Topology request is running
        self._map_changed_keys = set()  # Devices changed during the request
        self._map_last_request = 0


    ### Click on refresh button
    def map_refresh_button_click(self):
        self.request_map_topology()
        self.request_dashboard_data(True)       # Realign also the device list


    ### Click on display options
    def map_option_click(self):
        LmConf.NetworkMap["Inactive"] = self._map_inactive_checkbox.isChecked()
        LmConf.NetworkMap["Unused"] = self._map_unused_checkbox.isChecked()
        LmConf.save()
        self.update_map()


    ### Click on reset layout button
    def map_reset_button_click(self):
        LmConf.NetworkMap.get("Positions", {}).pop(LmConf.LiveboxMAC, None)
        LmConf.save()
        self._map_view.reset_layout()


    ### Double click on a device - open its information
    def map_device_double_click(self, device_key):
        line = self.find_device_line(self._info_dlist, device_key)
        if line >= 0:
            self._info_dlist.selectRow(line)
            self.switch_to_device_infos_tab()


    ### Actions when going to the map tab
    def map_tab_click(self):
        self.update_map()
        if (time.monotonic() - self._map_last_request) > (CHECK_FREQUENCY / 1000):
            self.request_map_topology()


    ### Is the map the current tab
    def is_map_displayed(self):
        return (self._tab_widget.currentWidget() is self._map_tab) and not self.isMinimized()


    ### Load the positions chosen by the user for the current Livebox
    def load_map_positions(self):
        positions = LmConf.NetworkMap.get("Positions")
        positions = positions.get(LmConf.LiveboxMAC) if isinstance(positions, dict) else None
        if not isinstance(positions, dict):
            return {}
        return {i: list(p) for i, p in positions.items()
                if isinstance(p, list) and (len(p) == 3) and all(isinstance(v, (int, float)) for v in p[1:])}


    ### Save the positions once the user has moved something
    def save_map_positions(self):
        # Forget devices no longer known
        known = {self._device_list.item(i, DevCol.Key).text() for i in range(self._device_list.rowCount())}
        known.update(self._map_interfaces, (ID_WIFI, ID_ETHERNET))
        positions = {i: [p[0], round(p[1], 1), round(p[2], 1)] for i, p in self._map_view._offsets.items()
                     if (i in known) or i.startswith(ID_SWITCH)}
        if not isinstance(LmConf.NetworkMap.get("Positions"), dict):
            LmConf.NetworkMap["Positions"] = {}
        LmConf.NetworkMap["Positions"][LmConf.LiveboxMAC] = positions
        LmConf.save()


    ### Init the map topology collector thread
    def init_map_loop(self):
        self._map_loop = None
        self._map_timer = None
        self._map_update_timer = None


    ### Start the map topology collector thread
    def start_map_loop(self):
        # Update the map once for a series of changes, all device changes being reflected in the device list
        self._map_update_timer = QtCore.QTimer(self)
        self._map_update_timer.setSingleShot(True)
        self._map_update_timer.setInterval(UPDATE_DELAY)
        self._map_update_timer.timeout.connect(self.update_map)
        model = self._device_list.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.dataChanged, model.modelReset):
            signal.connect(lambda *_: self.map_changed())

        self._map_loop = MapThread(self._api)
        self._map_loop.connect_processor(self.process_map_topology)
        self._map_timer = QtCore.QTimer(self)
        self._map_timer.timeout.connect(self.map_tick)
        self._map_timer.start(CHECK_FREQUENCY)


    ### Stop the map topology collector thread
    def stop_map_loop(self):
        if self._map_loop is not None:
            self._map_timer.stop()
            self._map_update_timer.stop()
            self._map_loop.quit()
            self._map_loop = None


    ### Regular refresh of what is not notified by Livebox events, like interfaces state & signal quality
    def map_tick(self):
        if self.is_map_displayed():
            self.request_map_topology()


    ### Request the topology to the collector thread
    def request_map_topology(self):
        if (self._map_loop is None) or self._map_pending:
            return
        self._map_pending = True
        self._map_changed_keys = set()
        self._map_last_request = time.monotonic()
        self._map_loop._request.emit()


    ### Process the topology coming from the collector thread, None if it cannot be read
    def process_map_topology(self, topology):
        self._map_pending = False
        if (self._map_loop is not None) and (topology is not None):
            self.load_map_topology(topology, self._map_changed_keys)
            self.map_changed()


    ### Load interfaces & device links from the topology, except for devices having changed meanwhile
    def load_map_topology(self, topology, changed_keys=()):
        self._map_interfaces = {}
        self._map_owners = {}
        root = topology[0]
        self._map_livebox_key = root.get("Key", "")
        self.load_map_topology_node(root, self._map_livebox_key, "Livebox", None, False, changed_keys)


    ### Load a topology node
    def load_map_topology_node(self, node, device_key, device_name, link_key, guest, changed_keys):
        for d in node.get("Children", []):
            tags = d.get("Tags", "").split()
            key = d.get("Key", "")
            child_device_key = device_key
            child_device_name = device_name
            child_link_key = link_key
            if "voice" in tags:
                continue
            if "interface" in tags:
                if key == "lan":
                    self._map_livebox_ip = d.get("IPAddress", "")
                child_link_key = key
                self._map_owners[key] = device_key
                if ("eth" in tags) or ("vap" in tags):
                    self._map_interfaces[key] = {"Wifi": "vap" in tags,
                                                 "Name": self.get_interface_name(d, device_name),
                                                 "Band": d.get("OperatingFrequencyBand", ""),
                                                 "Guest": guest,
                                                 "Active": d.get("Active", False)}
            elif "physical" in tags:
                if key not in changed_keys:
                    self._map_links[key] = link_key
                    self.set_map_signal(key, d)
                child_device_key = key
                child_device_name = d.get("Name", "")
                child_link_key = key
            self.load_map_topology_node(d, child_device_key, child_device_name, child_link_key, guest or (key == "guest"), changed_keys)


    ### Remember the signal quality of a device, zero or missing values meaning unavailable
    def set_map_signal(self, device_key, device):
        strength = device.get("SignalStrength")
        noise_ratio = device.get("SignalNoiseRatio")
        self._map_signals[device_key] = (strength, noise_ratio) if strength or noise_ratio else None


    ### Device added or updated according to a Livebox event
    def map_device_event(self, device_key, event):
        self._map_changed_keys.add(device_key)
        link = event.get("ULinks")
        if link:
            self._map_links[device_key] = link[0]
            if (link[0] not in self._map_owners) and self.is_map_displayed():       # E.g. new repeater
                self.request_map_topology()
        if "SignalStrength" in event:
            self.set_map_signal(device_key, event)
        self.map_changed()


    ### Something changed, update the map soon if displayed
    # Must do nothing once the loop is stopped, as the device list still sends signals while the window is being destroyed
    def map_changed(self):
        if (self._map_loop is not None) and self.is_map_displayed() and not self._map_update_timer.isActive():
            self._map_update_timer.start()


    ### Update the map
    def update_map(self):
        # Wait if the device list is being changed, or if the user is moving a node
        if self._map_view.is_dragging():
            return      # Called again at the end of the drag
        if not self._device_list.isSortingEnabled():
            self.map_changed()
            return

        root, counts = self.build_map()
        self._map_view.set_tree(root)
        text = lx("Active devices: {}   Wifi repeaters: {}   Switches: {}").format(*counts)
        if LmTheme.Modern:
            self._page_header.set_subtitle(self._map_tab, text)
        else:
            self._map_subtitle.setText(text)


    ### Build the tree of nodes to display, returns the root & the number of active devices, repeaters and switches
    def build_map(self):
        root = MapNode(ID_LIVEBOX, KIND_LIVEBOX, self._api._info.get_model_name() or "Livebox", self._map_livebox_ip, LINK_LIVEBOX, "router")
        root._tooltip = LmConf.LiveboxMAC
        nodes = {ID_LIVEBOX: root, self._map_livebox_key: root}

        # Interfaces, the Livebox ones being grouped by technology
        interfaces = {}
        groups = {}
        for wifi in (True, False):
            interfaces_list = [(k, i) for k, i in self._map_interfaces.items() if i["Wifi"] == wifi]
            if any(self._map_owners[k] == self._map_livebox_key for k, _ in interfaces_list):
                groups[wifi] = root.add(MapNode(ID_WIFI if wifi else ID_ETHERNET, KIND_GROUP, "Wifi" if wifi else lx("Ethernet"),
                                                link=LINK_WIFI if wifi else LINK_ETHERNET, icon="wifi" if wifi else "network"))
            for key, i in interfaces_list:
                band = i["Band"].replace("GHz", "").strip()
                if wifi:
                    name = f"{band} GHz" if band in LINK_BANDS else i["Name"]
                    if i["Guest"]:
                        name = f"{lx('Guest')} {name}"
                    link = LINK_BANDS.get(band, LINK_WIFI)
                else:
                    name = i["Name"]
                    link = LINK_ETHERNET
                interfaces[key] = nodes[key] = MapNode(key, KIND_INTERFACE, name, link=link, icon="wifi" if wifi else "plug", active=i["Active"])

        # Devices
        devices = {}
        repeaters = {o for k, o in self._map_owners.items() if (k in interfaces) and (o != self._map_livebox_key)}
        for line in range(self._device_list.rowCount()):
            node = self.build_map_device(line, repeaters)
            devices[node._id] = nodes[node._id] = node

        # Attach interfaces to their device, then devices to their interface or device
        for key, node in interfaces.items():
            owner = self._map_owners[key]
            if owner == self._map_livebox_key:
                groups[self._map_interfaces[key]["Wifi"]].add(node)
            elif owner in devices:
                devices[owner].add(node)
        for key, node in devices.items():
            parent = self.find_map_parent(key, nodes)
            if parent is None:
                continue
            parent.add(node)
            if parent._kind == KIND_INTERFACE:
                node._link = parent._link
                if node._link not in WIFI_LINKS:
                    node._rating = None
            elif node._rating is not None:      # Through a non Orange repeater
                node._link = LINK_WIFI
        for node in devices.values():           # Connected without known access point
            if (node._parent is None) and any(n._active for n in node.walk()):
                root.add(node)

        # Network switches and virtualization hints
        for node in interfaces.values():
            if (node._link == LINK_ETHERNET) and (node._parent is not None):
                self.add_map_switch(node, self._map_inactive_checkbox.isChecked())

        self.filter_map(root)
        active = [n for n in devices.values() if n._active]
        switches = [n for n in root.walk() if n._active and (n._kind == KIND_SWITCH)]
        return root, (len(active), sum(n._kind == KIND_REPEATER for n in active), len(switches))


    ### Build a device node from its line in the device list
    def build_map_device(self, line, repeaters):
        def text(column):
            item = self._device_list.item(line, column)
            return item.text() if item is not None else ""

        key = text(DevCol.Key)
        mac_addr = text(DevCol.MAC)
        local_name = LmConf.MacAddrTable.get(key) or LmConf.MacAddrTable.get(mac_addr)
        livebox_name = text(DevCol.LBName)
        active_item = self._device_list.item(line, DevCol.Active)
        active = (active_item is not None) and (active_item.data(QtCore.Qt.ItemDataRole.UserRole) == 1)
        device_type = self.get_map_device_type(line)
        kind = KIND_REPEATER if key in repeaters else KIND_SWITCH if device_type in SWITCH_TYPES else KIND_DEVICE
        node = MapNode(key, kind, local_name or livebox_name or mac_addr, text(DevCol.IP), active=active)
        node._icon = "network" if kind == KIND_SWITCH else device_type
        node._unknown = local_name is None
        node._device_key = key
        node._mac = mac_addr.upper().replace(":", "").replace("-", "").replace(".", "")
        signal = self._map_signals.get(key)
        if active and signal:
            node._rating = LmDeviceList.get_wifi_rating(*signal)
        node._tooltip = "\n".join(dict.fromkeys(t for t in (node._name, livebox_name, mac_addr, node._details) if t))
        platform = node.virtual_platform()
        if platform:
            if device_type == "Unknown":        # A known type always wins
                node._icon = "virtual-machine"
            node._tooltip += "\n" + lx("MAC prefix associated with {}").format(platform)
        return node


    ### Get the device type key from a line of the device list
    def get_map_device_type(self, line):
        item = self._device_list.item(line, DevCol.Type)
        name = item.data(LmQtTools.ItemDataRole.ExportRole) if item is not None else None
        return next((t["Key"] for t in LmConfig.DEVICE_TYPES if t["Name"] == name), "Unknown")


    ### Find the node to which a device is connected, returns None if unknown
    def find_map_parent(self, device_key, nodes):
        link = self._map_links.get(device_key)
        if link not in nodes:           # Interface not displayed, take its device
            link = self._map_owners.get(link)
        parent = nodes.get(link)

        # Protect against inconsistent links, as the topology and the events can be received in any order
        node = parent
        while node is not None:
            if node._id == device_key:
                return None
            node = node._parent
        if (parent is not None) and (parent._parent is None) and (parent._kind == KIND_INTERFACE):
            return None                 # Interface of an unknown device
        return parent


    ### Show the identified switch or infer a node for devices sharing an Ethernet port
    # Virtual machines are grouped by platform if at least two of them are displayed
    @staticmethod
    def add_map_switch(interface, show_inactive=True):
        active = [n for n in interface._children if n._active]
        platforms = {}
        for node in interface._children:
            platform = node.virtual_platform()
            if platform and (node._active or show_inactive):
                platforms.setdefault(platform, []).append(node)
        platforms = {p: devices for p, devices in platforms.items() if len({n._mac for n in devices}) >= 2}

        # Historical devices can be displayed under a platform but do not establish current topology.
        active_platforms = {}
        for platform, devices in platforms.items():
            active_devices = [n for n in devices if n._active]
            if active_devices:
                active_platforms[platform] = active_devices

        place_id = ID_SWITCH + interface._id
        switches = [n for n in active if n._kind == KIND_SWITCH]
        host_inferred = False
        single_platform = False
        if len(active_platforms) == 1:
            platform, devices = next(iter(active_platforms.items()))
            single_platform = len(devices) == len(active)
            # One other active device is a plausible host, unless a switch accounts for the shared port.
            if not switches and len(active) == len(devices) + 1 and len({n._mac for n in devices}) >= 2:
                host, = set(active).difference(devices)
                if host._kind == KIND_DEVICE and host._details and host._mac and not host.virtual_platform():
                    host_inferred = True
                    host._details = f"{platform} · {host._details}"
                    if host._icon == "Unknown":
                        host._icon = "server"
                    host._place_id = place_id
                    host._tooltip += "\n" + lx("{} host inferred from MAC prefixes").format(platform)
                    for node in platforms.pop(platform):
                        node.move_to(host)

        parent = interface
        if len(switches) == 1:
            parent = switches[0]
        elif len(active) > 1 and not single_platform and not host_inferred:
            parent = interface.add(MapNode(place_id, KIND_SWITCH, "Switch", lx("deduced"), LINK_ETHERNET, "network"))
            parent._tooltip = lx("Several devices are connected to this port, so there may be a network switch.")
        if parent is not interface:
            parent._place_id = place_id
            for node in [n for n in interface._children if n is not parent]:
                node.move_to(parent)

        for platform, devices in sorted(platforms.items()):
            group_id = f"{place_id}#VM#{platform}"
            group = parent.add(MapNode(group_id, KIND_GROUP, platform, lx("deduced"), LINK_ETHERNET, "server",
                                       active=platform in active_platforms))
            if single_platform and platform in active_platforms:
                group._place_id = place_id
            group._tooltip = "\n".join((
                lx("{}: {} matching MAC(s)").format(platform, len({n._mac for n in devices})),
                lx("Host unknown"),
            ))
            for node in devices:
                node.move_to(group)


    ### Remove what must not be displayed
    def filter_map(self, node):
        for child in list(node._children):
            self.filter_map(child)
            if child._children:
                continue
            if child._kind == KIND_INTERFACE:
                info = self._map_interfaces[child._id]
                on_repeater = self._map_owners[child._id] != self._map_livebox_key
                hide = not self._map_unused_checkbox.isChecked()
                if info["Guest"] and not child._active:
                    hide = True
                elif on_repeater and not info["Wifi"] and child._active:    # Port connecting the repeater itself
                    hide = True
                elif on_repeater and not node._active:
                    hide = True
                elif info["Wifi"]:
                    child._active = False       # Nothing connected
            elif child._kind == KIND_GROUP:
                hide = True
            else:
                hide = not child._active and not self._map_inactive_checkbox.isChecked()
            if hide:
                node._children.remove(child)


# ################################ Map topology collector thread ################################
class MapThread(LmThread):
    _topology_received = QtCore.pyqtSignal(object)
    _request = QtCore.pyqtSignal()
    _resume = QtCore.pyqtSignal()

    def __init__(self, api):
        self._failed = False        # To log errors only once
        super().__init__(api)
        self._request.connect(self.collect)


    def connect_processor(self, processor):
        self._topology_received.connect(processor)


    ### No regular task, wait for requests
    def run(self):
        pass


    ### Collect the topology
    def collect(self):
        try:
            topology = self._api._device.get_topology()
        except Exception as e:
            if not self._failed:
                LmTools.error(f"Map: {e}")
            self._failed = True
            topology = None
        else:
            self._failed = False
        self._topology_received.emit(topology)
