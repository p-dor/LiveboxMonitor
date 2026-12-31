### Livebox Monitor switch widget module ###

import time

from PyQt6 import QtCore, QtGui, QtWidgets

from LiveboxMonitor.app.LmTheme import LmTheme
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################

# Static Config
TRACK_WIDTH = 38
TRACK_HEIGHT = 20
KNOB_MARGIN = 4
TEXT_SPACING = 8
UNKNOWN_TEXT = "?"
CHECK_COUNT = 6         # Max number of reads to get an expected state
CHECK_DELAY = 0.5       # Delay between those reads in seconds


# ################################ LmSwitch class ################################
# ON/OFF switch displaying a real state, which is either True, False or None if unknown.
# A click never changes the state by itself: it emits the requested one, then the real one must be loaded once applied.
class LmSwitch(QtWidgets.QAbstractButton):
    _state_requested = QtCore.pyqtSignal(bool)

    def __init__(self, on_text, off_text, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._state = None
        self._on_text = on_text
        self._off_text = off_text
        self.setCheckable(True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.TabFocus)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed, QtWidgets.QSizePolicy.Policy.Fixed)
        self.clicked.connect(self.request_state)


    ### Get state, None if unknown
    def get_state(self):
        return self._state


    ### Set state, None if unknown
    def set_state(self, state):
        self._state = None if state is None else bool(state)
        self.setChecked(self._state is True)
        self.update()


    ### Set state from the result of a function, returns False if failed - state is then unknown
    # If a state is expected after a change, leave some time for it to be effective. The real state is always the one displayed.
    def load_state(self, get_function, expected=None):
        try:
            state = get_function()
            if expected is not None:
                for _ in range(CHECK_COUNT - 1):
                    if bool(state) == expected:
                        break
                    time.sleep(CHECK_DELAY)
                    state = get_function()
                else:
                    if bool(state) != expected:
                        LmTools.error(f"Switch {self.objectName()}: state is still {state} after having requested {expected}.")
            self.set_state(state)
        except Exception as e:
            LmTools.error(str(e))
            self.set_state(None)
            return False
        return True


    ### Request the opposite state, or to switch on if unknown
    def request_state(self):
        self._state_requested.emit(self._state is not True)


    ### Prevent Qt to change the state when clicking
    def nextCheckState(self):
        pass


    ### Text matching current state
    def state_text(self):
        if self._state is None:
            return UNKNOWN_TEXT
        return self._on_text if self._state else self._off_text


    ### Size with enough space for all the texts, so that it doesn't depend on the state
    def sizeHint(self):
        metrics = self.fontMetrics()
        text_width = max(metrics.horizontalAdvance(t) for t in (self._on_text, self._off_text, UNKNOWN_TEXT))
        return QtCore.QSize(TRACK_WIDTH + TEXT_SPACING + text_width + 2, max(TRACK_HEIGHT + 4, metrics.height()))


    ### Get track, border, knob and text colors according to current style and state
    def get_colors(self):
        enabled = self.isEnabled()
        if LmTheme.Modern:
            if not enabled:
                return None, LmTheme.color("border"), LmTheme.color("disabled"), LmTheme.color("disabled")
            if self._state:
                accent = LmTheme.color("accent_hover" if self.underMouse() else "accent")
                return accent, accent, LmTheme.color("on_accent"), LmTheme.color("text")
            track = LmTheme.color("hover" if self.underMouse() else "field")
            return track, LmTheme.color("disabled"), LmTheme.color("muted"), LmTheme.color("muted")

        role = QtGui.QPalette.ColorRole
        group = QtGui.QPalette.ColorGroup.Active if enabled else QtGui.QPalette.ColorGroup.Disabled
        palette = self.palette()
        text = palette.color(group, role.WindowText)
        if self._state and enabled:
            highlight = palette.color(group, role.Highlight)
            return highlight, highlight, palette.color(group, role.HighlightedText), text
        return palette.color(group, role.Base), palette.color(group, role.Dark), palette.color(group, role.Dark), text


    ### Draw the switch
    def paintEvent(self, event):
        track_color, border_color, knob_color, text_color = self.get_colors()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)

        # Track
        track = QtCore.QRectF(1, (self.height() - TRACK_HEIGHT) / 2, TRACK_WIDTH, TRACK_HEIGHT).adjusted(0.5, 0.5, -0.5, -0.5)
        pen = QtGui.QPen(border_color, 1)
        if self._state is None:
            pen.setStyle(QtCore.Qt.PenStyle.DashLine)
        if self.hasFocus():
            pen = QtGui.QPen(LmTheme.color("text") if LmTheme.Modern else self.palette().color(QtGui.QPalette.ColorRole.WindowText), 1.6)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush if track_color is None else track_color)
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        # Knob - on the right if on, on the left if off, a small one in the middle if unknown
        radius = (track.height() / 2) - KNOB_MARGIN + 0.5
        center = track.center()
        if self._state is None:
            radius /= 2
        else:
            offset = (track.width() - track.height()) / 2
            center.setX(center.x() + (offset if self._state else -offset))
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(knob_color)
        painter.drawEllipse(center, radius, radius)

        # Text
        painter.setPen(text_color)
        painter.drawText(self.rect().adjusted(TRACK_WIDTH + TEXT_SPACING + 1, 0, 0, 0),
                         QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter, self.state_text())
        painter.end()


    ### Redraw when mouse enters or leaves
    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)


    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)
