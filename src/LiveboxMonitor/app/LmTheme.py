### Livebox Monitor theme module ###

import os
import atexit
import shutil
import tempfile

from PyQt6 import QtCore, QtGui, QtSvg, QtWidgets

from LiveboxMonitor.app.LmSvgIcons import SVG_ICONS, DEVICE_SVG_ICONS, SVG_TEMPLATE
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Interface styles, as stored in the configuration
STYLE_MODERN = "Modern"
STYLE_CLASSIC = "Classic"
STYLE_NATIVE = "Native"
UI_STYLES = [STYLE_MODERN, STYLE_CLASSIC, STYLE_NATIVE]

# Color schemes for modern style, as stored in the configuration
SCHEME_SYSTEM = "System"
SCHEME_LIGHT = "Light"
SCHEME_DARK = "Dark"
COLOR_SCHEMES = [SCHEME_SYSTEM, SCHEME_LIGHT, SCHEME_DARK]

# Device icons sets, as stored in the configuration
DEVICE_ICONS_MODERN = "Modern"
DEVICE_ICONS_LIVEBOX = "Livebox"
DEVICE_ICONS = [DEVICE_ICONS_MODERN, DEVICE_ICONS_LIVEBOX]

# Logical size of icons in tables
ICON_SIZE = 22

# Buttons icon by Qt object name, modern style only
BUTTON_ICONS = {
    "refresh": "refresh-cw",
    "refreshPat": "refresh-cw",
    "refreshPtf": "refresh-cw",
    "refreshFwl": "refresh-cw",
    "refreshCall": "refresh-cw",
    "refreshContact": "refresh-cw",
    "refreshBinding": "refresh-cw",
    "refreshDhcpAttribute": "refresh-cw",
    "addBinding": "plus",
    "addPat": "plus",
    "addPtf": "plus",
    "addFwl": "plus",
    "addContact": "plus",
    "addGraph": "plus",
    "addRule": "plus",
    "addDmz": "plus",
    "addHost": "plus",
    "addProfile": "plus",
    "editPat": "pencil",
    "editPtf": "pencil",
    "editFwl": "pencil",
    "editContact": "pencil",
    "editRule": "pencil",
    "delBinding": "trash-2",
    "deletePat": "trash-2",
    "deletePtf": "trash-2",
    "deleteFwl": "trash-2",
    "deleteCall": "trash-2",
    "deleteContact": "trash-2",
    "delGraph": "trash-2",
    "delRule": "trash-2",
    "delDmz": "trash-2",
    "delHost": "trash-2",
    "delProfile": "trash-2",
    "deleteAllPat": "list-x",
    "deleteAllPtf": "list-x",
    "deleteAllFwl": "list-x",
    "deleteAllCalls": "list-x",
    "deleteAllContacts": "list-x",
    "exportPat": "download",
    "exportPtf": "download",
    "exportFwl": "download",
    "exportContacts": "download",
    "exportInfo": "download",
    "export": "download",
    "importPat": "upload",
    "importPtf": "upload",
    "importFwl": "upload",
    "importContacts": "upload",
    "enablePat": "power",
    "enablePtf": "power",
    "enableFwl": "power",
    "enableRule": "power",
    "assignNames": "tag",
    "assignName": "tag",
    "deviceInfo": "info",
    "deviceEvents": "bell",
    "ipv6": "globe",
    "dns": "server",
    "assignType": "monitor",
    "forget": "x",
    "wol": "zap",
    "scheduler": "calendar-clock",
    "block": "ban",
    "notifications": "bell",
    "displayEvent": "search",
    "dhcpLogs": "file-text",
    "dhcpSetup": "settings",
    "changeLevels": "shield",
    "pingResponse": "activity",
    "apply": "check",
    "liveboxInfo": "router",
    "internetInfo": "globe",
    "wifiInfo": "wifi",
    "lanInfo": "network",
    "ontInfo": "plug",
    "voipInfo": "phone",
    "iptvInfo": "tv",
    "usbInfo": "usb",
    "repeaterInfo": "router",
    "spamCallScan": "radar",
    "spamCallSites": "globe",
    "setSpamCall": "ban",
    "phoneRing": "bell",
    "wifiConfig": "wifi",
    "wifiGuestConfig": "users",
    "schedulerConfig": "calendar-clock",
    "wifiGlobalStatus": "signal",
    "wifiAnalysis": "radar",
    "backupRestore": "hard-drive",
    "screen": "lightbulb",
    "rebootLivebox": "rotate-ccw",
    "rebootRepeater": "rotate-ccw",
    "resetLivebox": "power",
    "resetRepeater": "power",
    "rebootHistory": "history",
    "speedTests": "gauge",
    "dynDNS": "globe",
    "dmz": "shield",
    "routingTable": "route",
    "prefs": "settings",
    "changeProfile": "user",
    "emailSetup": "mail",
    "setLogLevel": "list",
    "callApis": "terminal",
    "getApiDoc": "file-text",
    "quit": "log-out",
    "resign": "key-round",
    "resetCache": "refresh-cw",
    "passShow": "eye"
}

# Main action of tabs, by tooltips key & Qt object name, modern style only
PRIMARY_BUTTONS = [("dashboard", "refresh"), ("map", "refresh"), ("dlist", "refresh"), ("dinfo", "refresh"), ("dhcp", "refreshBinding"), ("natpat", "refreshPat"),
                   ("firewall", "refreshFwl"), ("phone", "refreshCall"), ("graph", "apply")]

# Buttons with strong consequences by Qt object name, modern style only
DANGER_BUTTONS = ["deleteAllPat", "deleteAllPtf", "deleteAllFwl", "deleteAllCalls", "deleteAllContacts", "resetLivebox", "resetRepeater"]

# Buttons displaying only their icon by Qt object name, modern style only
ICON_ONLY_BUTTONS = ["passShow"]

# Colors used with classic and native styles
CLASSIC_COLORS = {
    "text": "#000000",
    "error": "#FF0000",             # Texts & values in error
    "good": "#00BE00",              # Values qualified as good
    "warn": "#FFBF00",              # Values qualified as warning
    "info": "#0000FF",              # Values from a secondary source
    "ok": "#008000",                # Positive messages
    "link": "#0000FF",              # URLs
    "title_bg": "#00FFFF",          # Title lines in attribute/value lists
    "unknown_bg": "#FF0000",        # Unknown device names
    "changed_bg": "#FFBF00",        # Changed firmware versions
    "graph_label": "#FF0000",       # Axis labels in graphs
    "muted": "#808080",             # Secondary texts in dashboard
    "rx": "#2A78D6",                # Traffic curves in dashboard
    "tx": "#E8590C",
    "map_center": "#FFFFFF",         # Network map background
    "map_edge": "#EDF1F6",
    "map_grid": "#D5DCE7",
    "map_node_top": "#FFFFFF",
    "map_node_bottom": "#EEF3FA",
    "map_text": "#1C1F24",         # Network map texts
    "map_muted": "#5F6672",
    "map_off": "#9AA1AC",
    "map_badge": "#FCE4E4",
    "map_livebox": "#EA580C",         # Network map links & nodes
    "map_eth": "#0D9488",
    "map_wifi": "#5B6BD6",
    "map_wifi2": "#D97706",
    "map_wifi5": "#2563EB",
    "map_wifi6": "#9333EA",
    "sched_on": "#C8FFC8",          # Scheduler grid
    "sched_off": "#FFC8C8",
    "sched_bg": "#F5F5F5",
    "sched_border": "#969696",
    "sched_slot": "#787878",
    "sched_line": "#B4B4B4"
}

# Colors used with modern style in light mode
LIGHT_COLORS = {
    "window": "#F4F5F7",
    "surface": "#FFFFFF",
    "text": "#1C1F24",
    "muted": "#5F6672",
    "disabled": "#9AA1AC",
    "line": "#E3E6EA",
    "field": "#FFFFFF",
    "border": "#CFD4DA",
    "hover": "#F1F3F6",
    "press": "#E4E7EC",
    "accent": "#C2410C",
    "accent_hover": "#A8370A",
    "accent_bg": "#FDEBDD",
    "on_accent": "#FFFFFF",
    "error": "#B91C1C",
    "error_bg": "#FCE4E4",
    "good": "#15803D",
    "warn": "#A16207",
    "info": "#1D63C4",
    "ok": "#15803D",
    "link": "#C2410C",
    "title_bg": "#FDEBDD",
    "unknown_bg": "#FCE4E4",
    "changed_bg": "#FBEFC4",
    "graph_label": "#9AA1AC",
    "rx": "#2A78D6",
    "tx": "#E8590C",
    "map_center": "#FFFFFF",
    "map_edge": "#EDF1F6",
    "map_grid": "#D5DCE7",
    "map_node_top": "#FFFFFF",
    "map_node_bottom": "#EEF3FA",
    "map_text": "#1C1F24",
    "map_muted": "#5F6672",
    "map_off": "#9AA1AC",
    "map_badge": "#FCE4E4",
    "map_livebox": "#EA580C",
    "map_eth": "#0D9488",
    "map_wifi": "#5B6BD6",
    "map_wifi2": "#D97706",
    "map_wifi5": "#2563EB",
    "map_wifi6": "#9333EA",
    "sched_on": "#BFE8CB",
    "sched_off": "#F8CFCF",
    "sched_bg": "#F4F5F7",
    "sched_border": "#CFD4DA",
    "sched_slot": "#9AA1AC",
    "sched_line": "#CFD4DA"
}

# Colors used with modern style in dark mode
DARK_COLORS = {
    "window": "#15171B",
    "surface": "#1E2126",
    "text": "#E8EAED",
    "muted": "#A0A7B3",
    "disabled": "#6B7280",
    "line": "#2E3239",
    "field": "#262A30",
    "border": "#40464F",
    "hover": "#282C33",
    "press": "#32373F",
    "accent": "#FB923C",
    "accent_hover": "#FDAA66",
    "accent_bg": "#41291A",
    "on_accent": "#1C1208",
    "error": "#F87171",
    "error_bg": "#452123",
    "good": "#4ADE80",
    "warn": "#FACC15",
    "info": "#7AB0F5",
    "ok": "#4ADE80",
    "link": "#FB923C",
    "title_bg": "#41291A",
    "unknown_bg": "#452123",
    "changed_bg": "#40371A",
    "graph_label": "#A0A7B3",
    "rx": "#3987E5",
    "tx": "#E06A24",
    "map_center": "#1B2130",
    "map_edge": "#0E1116",
    "map_grid": "#272D3A",
    "map_node_top": "#2A3142",
    "map_node_bottom": "#151922",
    "map_text": "#E8EAED",
    "map_muted": "#A0A7B3",
    "map_off": "#6B7280",
    "map_badge": "#452123",
    "map_livebox": "#FB923C",
    "map_eth": "#2DD4BF",
    "map_wifi": "#93A4F8",
    "map_wifi2": "#FBBF24",
    "map_wifi5": "#60A5FA",
    "map_wifi6": "#C084FC",
    "sched_on": "#1F5A35",
    "sched_off": "#6B2F32",
    "sched_bg": "#262A30",
    "sched_border": "#40464F",
    "sched_slot": "#6B7280",
    "sched_line": "#40464F"
}

# Modern style sheet - fonts must not be set here as it would override the ones set by widgets
MODERN_STYLESHEET = """
    QMainWindow, QDialog {{ background: {window}; }}
    QToolTip {{ background: {surface}; color: {text}; border: 1px solid {border}; padding: 4px; }}

    QStatusBar {{ background: {window}; color: {muted}; border-top: 1px solid {line}; }}
    QStatusBar QLabel {{ color: {muted}; }}
    QStatusBar::item {{ border: 0; }}

    QTabWidget::pane {{ border: 0; border-top: 1px solid {line}; }}
    QTabWidget::tab-bar {{ left: 0; }}
    QTabBar::tab {{ background: transparent; color: {muted}; padding: 8px 9px 6px 9px; border: 0; border-bottom: 3px solid transparent; }}
    QTabBar::tab:hover {{ color: {text}; background: {press}; }}
    QTabBar::tab:selected {{ color: {accent}; border-bottom-color: {accent}; }}

    #sidebar {{ background: {surface}; border: 0; border-right: 1px solid {line}; }}
    #sidebarScroll, #sidebarContent {{ background: transparent; }}
    #sidebarSeparator {{ background: {border}; border: 0; }}
    #sidebarTitle {{ font-weight: 600; }}
    #sidebarGroup {{ color: {muted}; padding: 10px 0 3px 8px; }}
    #pageSubtitle {{ color: {muted}; padding-bottom: 2px; }}
    LmTabWidget::pane {{ border: 0; }}
    DashboardCard, DashboardFigure {{ background: {surface}; border: 1px solid {line}; border-radius: 10px; }}

    QPushButton {{ background: {field}; color: {text}; border: 1px solid {border}; border-radius: 6px; padding: 5px 6px; }}
    QDialog QPushButton {{ padding: 5px 12px; }}
    QDialog QPushButton#ok, QDialog QPushButton#cancel, QDialogButtonBox QPushButton {{ min-width: 66px; }}
    QPushButton:hover {{ background: {hover}; }}
    QPushButton:pressed {{ background: {press}; }}
    QPushButton:focus {{ border-color: {accent}; }}
    QPushButton:default, QPushButton[role="primary"] {{ background: {accent}; color: {on_accent}; border-color: {accent}; }}
    QPushButton:default:hover, QPushButton[role="primary"]:hover {{ background: {accent_hover}; }}
    QPushButton[role="danger"] {{ color: {error}; }}
    QPushButton:disabled {{ background: transparent; color: {disabled}; border-color: {line}; }}
    QPushButton#passShow {{ padding: 5px 0; }}
    QPushButton#passShow:checked {{ background: {accent_bg}; border-color: {accent}; }}
    QPushButton#sidebarButton {{ text-align: left; background: transparent; border: 1px solid transparent; padding: 0 9px; }}
    QPushButton#sidebarButton:hover {{ background: {hover}; }}
    QPushButton#sidebarButton:focus {{ border-color: {accent}; }}
    QPushButton#sidebarButton:checked {{ background: {accent_bg}; color: {accent}; }}
    QFrame#mapPanel {{ background: {surface}; border: 1px solid {line}; border-radius: 10px; }}
    QPushButton#dashboardLink {{ background: transparent; color: {accent}; border: 1px solid transparent; padding: 0 4px; }}
    QPushButton#dashboardLink:hover {{ background: {hover}; }}
    QPushButton#dashboardLink:focus {{ border-color: {accent}; }}
    QPushButton#sidebarCollapse {{ background: transparent; border: 1px solid transparent; padding: 0; }}
    QPushButton#sidebarCollapse:hover {{ background: {hover}; }}
    QPushButton#sidebarCollapse:focus {{ border-color: {accent}; }}

    QGroupBox {{ background: {surface}; border: 1px solid {line}; border-radius: 10px; margin-top: 17px; }}
    QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 2px; color: {muted}; }}

    QLineEdit, QPlainTextEdit, QTextEdit, QListWidget {{ background: {field}; color: {text}; border: 1px solid {border}; border-radius: 6px; }}
    QLineEdit {{ padding: 3px 5px; }}
    QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus {{ border-color: {accent}; }}
    QLineEdit:disabled, QPlainTextEdit:disabled, QTextEdit:disabled {{ background: transparent; color: {disabled}; border-color: {line}; }}
    QLineEdit, QPlainTextEdit, QTextEdit {{ selection-background-color: {accent}; selection-color: {on_accent}; }}
    QListWidget::item:selected {{ background: {accent_bg}; color: {text}; }}

    QTableView {{ background: {surface}; color: {text}; border: 1px solid {line}; border-radius: 8px; gridline-color: {line};
                  selection-background-color: {accent_bg}; selection-color: {text}; }}
    QHeaderView {{ background: transparent; border: 0; }}
    QHeaderView::section {{ background: transparent; color: {muted}; border: 0; border-bottom: 1px solid {line}; padding: 0 4px; }}
    QTableCornerButton::section {{ background: {surface}; border: 0; }}

    QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
    QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
    QScrollBar::handle {{ background: {border}; border-radius: 4px; }}
    QScrollBar::handle:hover {{ background: {disabled}; }}
    QScrollBar::handle:vertical {{ min-height: 30px; }}
    QScrollBar::handle:horizontal {{ min-width: 30px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

    QMenu {{ background: {surface}; color: {text}; border: 1px solid {border}; padding: 4px; }}
    QMenu::item {{ padding: 5px 20px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {accent_bg}; color: {text}; }}
    """

# Modern style sheet for controls needing image files
MODERN_CONTROLS_STYLESHEET = """
    QComboBox {{ background: {field}; color: {text}; border: 1px solid {border}; border-radius: 6px; padding: 3px 6px; }}
    QComboBox:hover {{ background: {hover}; }}
    QComboBox:focus {{ border-color: {accent}; }}
    QComboBox:disabled {{ background: transparent; color: {disabled}; border-color: {line}; }}
    QComboBox::drop-down {{ border: 0; width: 20px; }}
    QComboBox::down-arrow {{ image: url("{dir}/arrow.png"); width: 12px; height: 12px; }}
    QComboBox QLineEdit {{ background: transparent; border: 0; padding: 0; }}
    QComboBox QAbstractItemView {{ background: {surface}; color: {text}; border: 1px solid {border};
                                   selection-background-color: {accent_bg}; selection-color: {text}; }}

    QHeaderView::down-arrow {{ image: url("{dir}/arrow.png"); width: 9px; height: 9px; }}
    QHeaderView::up-arrow {{ image: url("{dir}/arrow_up.png"); width: 9px; height: 9px; }}

    QCheckBox {{ spacing: 7px; }}
    QCheckBox:disabled {{ color: {disabled}; }}
    QCheckBox::indicator {{ width: 14px; height: 14px; background: {field}; border: 1px solid {disabled}; border-radius: 4px; }}
    QCheckBox::indicator:hover {{ border-color: {accent}; }}
    QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; image: url("{dir}/check.png"); }}
    QCheckBox::indicator:disabled {{ background: transparent; border-color: {line}; }}
    QCheckBox::indicator:checked:disabled {{ background: {disabled}; border-color: {disabled}; }}
    """


# ################################ LmTheme class ################################
class LmTheme:
    Modern = False              # True if modern style is active
    Dark = False                # True if modern style is active in dark mode
    Colors = CLASSIC_COLORS     # Current colors
    PixmapCache = {}            # SVG pixmaps already rendered with current colors
    ImageDir = None             # Temporary directory for images referenced by the style sheet


    ### Apply a style to the application
    @staticmethod
    def apply(ui_style, color_scheme):
        LmTheme.Modern = ui_style == STYLE_MODERN
        app = QtWidgets.QApplication.instance()
        hints = app.styleHints()

        LmTheme.PixmapCache = {}

        # Start from system defaults, QStyleHints color scheme can be set only starting Qt 6.8
        app.setStyleSheet("")
        app.setPalette(QtGui.QPalette())
        can_set_scheme = hasattr(hints, "unsetColorScheme")
        if can_set_scheme:
            hints.unsetColorScheme()

        if not LmTheme.Modern:
            LmTheme.Dark = False
            LmTheme.Colors = {**CLASSIC_COLORS, "text": app.palette().color(QtGui.QPalette.ColorRole.Text).name()}
            return

        # Select color scheme, system one is evaluated only once so that all colors remain consistent
        if color_scheme == SCHEME_SYSTEM:
            LmTheme.Dark = hints.colorScheme() == QtCore.Qt.ColorScheme.Dark
        else:
            LmTheme.Dark = color_scheme == SCHEME_DARK
        LmTheme.Colors = DARK_COLORS if LmTheme.Dark else LIGHT_COLORS

        # Setting color scheme is useful for elements drawn by the system like window title bars
        if can_set_scheme:
            hints.setColorScheme(QtCore.Qt.ColorScheme.Dark if LmTheme.Dark else QtCore.Qt.ColorScheme.Light)
        palette = LmTheme.create_palette()
        app.setPalette(palette)
        palette.setColor(QtGui.QPalette.ColorRole.Button, LmTheme.color("accent"))
        app.setPalette(palette, "QSlider")      # Have a visible handle
        app.setStyleSheet(LmTheme.create_stylesheet())


    ### Get a color
    @staticmethod
    def color(name):
        return QtGui.QColor(LmTheme.Colors[name])


    ### Get a style sheet to set the text color of a widget
    @staticmethod
    def text_style(name):
        return f"color: {LmTheme.Colors[name]};"


    ### Create modern style palette
    @staticmethod
    def create_palette():
        role = QtGui.QPalette.ColorRole
        roles = {role.Window: "window",
                 role.WindowText: "text",
                 role.Base: "field",
                 role.AlternateBase: "hover",
                 role.Text: "text",
                 role.Button: "field",
                 role.ButtonText: "text",
                 role.BrightText: "error",
                 role.ToolTipBase: "surface",
                 role.ToolTipText: "text",
                 role.PlaceholderText: "disabled",
                 role.Highlight: "accent",
                 role.HighlightedText: "on_accent",
                 role.Link: "link",
                 role.LinkVisited: "link",
                 role.Light: "line",        # Used with Dark to draw the separators
                 role.Midlight: "line",
                 role.Mid: "border",
                 role.Dark: "line",
                 role.Shadow: "border"}
        if hasattr(role, "Accent"):         # Only starting Qt 6.6
            roles[role.Accent] = "accent"

        palette = QtGui.QPalette()
        for r, name in roles.items():
            palette.setColor(r, LmTheme.color(name))
        for r in (role.WindowText, role.Text, role.ButtonText):
            palette.setColor(QtGui.QPalette.ColorGroup.Disabled, r, LmTheme.color("disabled"))
        return palette


    ### Create modern style sheet
    @staticmethod
    def create_stylesheet():
        stylesheet = MODERN_STYLESHEET.format(**LmTheme.Colors)
        image_dir = LmTheme.create_stylesheet_images()
        if image_dir:   # Otherwise keep the default look for those controls
            stylesheet += MODERN_CONTROLS_STYLESHEET.format(dir=image_dir, **LmTheme.Colors)
        return stylesheet


    ### Create images referenced by the style sheet as Qt supports only files, returns directory or None if failed
    @staticmethod
    def create_stylesheet_images():
        try:
            if LmTheme.ImageDir is None:
                LmTheme.ImageDir = tempfile.mkdtemp(prefix="LiveboxMonitor_")
                atexit.register(shutil.rmtree, LmTheme.ImageDir, ignore_errors=True)

            for name, icon, color in (("arrow", "chevron-down", "muted"),
                                      ("arrow_up", "chevron-up", "muted"),
                                      ("check", "check", "on_accent")):
                for suffix, ratio in (("", 1), ("@2x", 2), ("@3x", 3)):
                    file_path = os.path.join(LmTheme.ImageDir, f"{name}{suffix}.png")
                    if not LmTheme.svg_pixmap(icon, color, 14, ratio, 3).save(file_path):
                        raise OSError(f"cannot write {file_path}")
        except OSError as e:
            LmTools.error(f"Cannot create style images. Error: {e}")
            return None

        return LmTheme.ImageDir.replace("\\", "/")


    ### Create a pixmap from a SVG icon, color is a theme color name
    @staticmethod
    def svg_pixmap(icon, color, size, ratio=3, width=2):
        key = (icon, color, size, ratio, width)
        pixmap = LmTheme.PixmapCache.get(key)
        if pixmap is not None:
            return pixmap

        svg = SVG_TEMPLATE.format(color=LmTheme.Colors[color], width=width, body=SVG_ICONS[icon])
        pixmap = QtGui.QPixmap(size * ratio, size * ratio)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        QtSvg.QSvgRenderer(svg.encode("utf-8")).render(painter)
        painter.end()
        pixmap.setDevicePixelRatio(ratio)
        LmTheme.PixmapCache[key] = pixmap
        return pixmap


    ### Create a copy of a single color pixmap with another color, color is a theme color name
    @staticmethod
    def tinted_pixmap(pixmap, color):
        tinted = QtGui.QPixmap(pixmap)
        painter = QtGui.QPainter(tinted)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(tinted.rect(), LmTheme.color(color))
        painter.end()
        return tinted


    ### Create a pixmap from a SVG icon with margins around, useful to have a consistent size in tables
    @staticmethod
    def icon_pixmap(icon, color, icon_size=16):
        return LmTheme.centered_pixmap(LmTheme.svg_pixmap(icon, color, icon_size), icon_size)


    ### Create a table icon with a pixmap in its center
    @staticmethod
    def centered_pixmap(content, size, ratio=3):
        pixmap = QtGui.QPixmap(ICON_SIZE * ratio, ICON_SIZE * ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        margin = (ICON_SIZE - size) // 2
        painter.drawPixmap(margin, margin, content)
        painter.end()
        return pixmap


    ### Create a status dot pixmap, either filled or as a ring
    @staticmethod
    def dot_pixmap(color, filled=True, ratio=3):
        pixmap = QtGui.QPixmap(ICON_SIZE * ratio, ICON_SIZE * ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        center = QtCore.QPointF(ICON_SIZE / 2, ICON_SIZE / 2)
        if filled:
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(LmTheme.color(color))
            painter.drawEllipse(center, 4.5, 4.5)
        else:
            painter.setPen(QtGui.QPen(LmTheme.color(color), 1.6))
            painter.drawEllipse(center, 3.8, 3.8)
        painter.end()
        return pixmap


    ### Create a wifi signal pixmap for a level from 0 to 5
    @staticmethod
    def wifi_signal_pixmap(level, ratio=3):
        width = 30
        pixmap = QtGui.QPixmap(width * ratio, ICON_SIZE * ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        color = LmTheme.color("error" if level <= 1 else "warn" if level <= 2 else "good")
        for i in range(5):
            height = 4 + (i * 2.5)
            painter.setBrush(color if i < level else LmTheme.color("border"))
            painter.drawRoundedRect(QtCore.QRectF(1 + (i * 6), 18 - height, 4, height), 1, 1)
        painter.end()
        return pixmap


    ### Create the pixmap of a device type from its key, returns None if there is no icon for it
    @staticmethod
    def device_pixmap(key):
        icon = DEVICE_SVG_ICONS.get(key)
        if icon is None:
            return None

        cache_key = ("device", key)
        pixmap = LmTheme.PixmapCache.get(cache_key)
        if pixmap is None:
            size = ICON_SIZE
            ratio = 4
            if isinstance(icon, tuple):
                icon, mark = icon
                pixmap = QtGui.QPixmap(LmTheme.svg_pixmap(icon, "text", size, ratio))

                # Clear a circle in the bottom right corner to draw the OS mark in it
                mark_size = 12
                pos = size - mark_size
                painter = QtGui.QPainter(pixmap)
                painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
                painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_Clear)
                painter.setPen(QtCore.Qt.PenStyle.NoPen)
                painter.setBrush(QtCore.Qt.GlobalColor.black)
                painter.drawEllipse(QtCore.QRectF(pos - 1, pos - 1, mark_size + 3, mark_size + 3))
                painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceOver)
                painter.drawPixmap(pos, pos, LmTheme.svg_pixmap(mark, "text", mark_size, ratio))
                painter.end()
            else:
                pixmap = LmTheme.svg_pixmap(icon, "text", size, ratio)
            if not LmTheme.Modern:      # Icons take the full cell height with other styles, so add a margin
                content = pixmap
                pixmap = QtGui.QPixmap((size + 8) * ratio, (size + 8) * ratio)
                pixmap.setDevicePixelRatio(ratio)
                pixmap.fill(QtCore.Qt.GlobalColor.transparent)
                painter = QtGui.QPainter(pixmap)
                painter.drawPixmap(4, 4, content)
                painter.end()
            LmTheme.PixmapCache[cache_key] = pixmap
        return pixmap


    ### Set icon and role of all the buttons having a known Qt object name, key is the tooltips one
    @staticmethod
    def decorate_buttons(qt_object, key):
        if not LmTheme.Modern:
            return

        for button in qt_object.findChildren(QtWidgets.QPushButton):
            name = button.objectName()
            svg_icon = BUTTON_ICONS.get(name)
            if (svg_icon is None) or not button.icon().isNull():    # Not concerned or already done
                continue

            if name in ICON_ONLY_BUTTONS:
                icon = QtGui.QIcon(LmTheme.svg_pixmap(svg_icon, "text", 16))
                icon.addPixmap(LmTheme.svg_pixmap(svg_icon, "accent", 16), QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.On)
                button.setText("")
                button.setIcon(icon)
                button.setIconSize(QtCore.QSize(16, 16))
                continue

            color = "text"
            if (key, name) in PRIMARY_BUTTONS:
                button.setProperty("role", "primary")
                color = "on_accent"
            elif name in DANGER_BUTTONS:
                button.setProperty("role", "danger")
                color = "error"

            icon = QtGui.QIcon(LmTheme.button_pixmap(svg_icon, color))
            icon.addPixmap(LmTheme.button_pixmap(svg_icon, "disabled"), QtGui.QIcon.Mode.Disabled)
            button.setIcon(icon)
            button.setIconSize(QtCore.QSize(20, 16))
            if button.minimumWidth() == button.maximumWidth():      # Fixed width can be too small with the icon
                button.setFixedWidth(max(button.minimumWidth(), button.sizeHint().width()))


    ### Create a button pixmap, with a margin on the right to not be too close to the text
    @staticmethod
    def button_pixmap(icon, color, ratio=3):
        pixmap = QtGui.QPixmap(20 * ratio, 16 * ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.drawPixmap(0, 0, LmTheme.svg_pixmap(icon, color, 16))
        painter.end()
        return pixmap
