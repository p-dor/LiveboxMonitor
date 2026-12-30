### Livebox Monitor theme module ###

import os
import atexit
import shutil
import tempfile

from PyQt6 import QtCore, QtGui, QtSvg, QtWidgets

from LiveboxMonitor.app.LmSvgIcons import SVG_ICONS, SVG_TEMPLATE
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
    "graph_label": "#FF0000",       # Axis labels in graphs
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
    "graph_label": "#9AA1AC",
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
    "graph_label": "#A0A7B3",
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

    QPushButton {{ background: {field}; color: {text}; border: 1px solid {border}; border-radius: 6px; padding: 5px 12px; }}
    QPushButton:hover {{ background: {hover}; }}
    QPushButton:pressed {{ background: {press}; }}
    QPushButton:focus {{ border-color: {accent}; }}
    QPushButton:default, QPushButton[role="primary"] {{ background: {accent}; color: {on_accent}; border-color: {accent}; }}
    QPushButton:default:hover, QPushButton[role="primary"]:hover {{ background: {accent_hover}; }}
    QPushButton[role="danger"] {{ color: {error}; }}
    QPushButton:disabled {{ background: transparent; color: {disabled}; border-color: {line}; }}
    QPushButton#passShow {{ padding: 4px 0; }}

    QGroupBox {{ background: {surface}; border: 1px solid {line}; border-radius: 10px; margin-top: 20px; }}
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
            LmTheme.Colors = CLASSIC_COLORS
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
        app.setPalette(LmTheme.create_palette())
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
