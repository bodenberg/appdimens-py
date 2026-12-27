"""Adapters that build :class:`~appdimens.DimenMetrics` from popular Python toolkits.

All adapters are duck-typed: importing this module never imports a GUI toolkit. Each
``metrics_from_*`` returns a snapshot; each ``bind_*`` keeps a :class:`~appdimens.Dimens`
scope equal to a window, through resizes, rotation and moves to another monitor, and returns
an ``unbind`` function. :func:`follow` picks the right ``bind_*`` for a window. pygame has no
resize callback: :func:`bind_pygame` returns a function to call once per frame instead.

Covered: raw pixels, Tkinter, Qt for Python (PySide6/PySide2/PyQt6/PyQt5), Kivy, pygame /
pygame-ce, pyglet / arcade, wxPython, Dear PyGui, Panda3D / Ursina, Blender (UI regions and
render output). See ``appdimens.integrations.blender`` for the Blender-specific helpers.
"""

import sys
from importlib import import_module

from .._core import DimenMetrics, UiModeType

__all__ = [
    "follow", "metrics_from_pixels", "metrics_from_tk", "bind_tk", "metrics_from_qt", "bind_qt",
    "metrics_from_kivy", "bind_kivy", "metrics_from_pygame", "bind_pygame", "metrics_from_pyglet",
    "bind_pyglet", "metrics_from_wx", "bind_wx", "metrics_from_dearpygui", "bind_dearpygui",
    "metrics_from_panda3d", "bind_panda3d",
]


def metrics_from_pixels(width_px, height_px, density=1.0, font_scale=1.0, dpi=None,
                        multi_window=False, ui_mode=UiModeType.NORMAL):
    """Physical pixels + device scale → logical snapshot (``width = width_px / density``)."""
    density = float(density) if density and density > 0 else 1.0
    return DimenMetrics(width=width_px / density, height=height_px / density, density=density,
                        font_scale=font_scale, dpi=dpi, multi_window=multi_window, ui_mode=ui_mode)


# ── Tkinter ─────────────────────────────────────────────────────────────────────────────
def metrics_from_tk(widget, font_scale=1.0):
    """Tk: pixels per point (``tk scaling``) → density relative to 96 dpi."""
    widget.update_idletasks()
    return _read_tk(widget, font_scale)


def _read_tk(widget, font_scale):
    ppp = float(widget.tk.call("tk", "scaling"))  # pixels per typographic point
    dpi = ppp * 72.0
    density = dpi / 96.0
    w, h = widget.winfo_width(), widget.winfo_height()
    if w <= 1 or h <= 1:  # Tk says 1 × 1 until the widget is on the screen
        w, h = widget.winfo_reqwidth(), widget.winfo_reqheight()
    return metrics_from_pixels(w, h, density, font_scale, dpi=dpi)


def bind_tk(widget, scope, font_scale=1.0):
    """Updates ``scope`` on every ``<Configure>`` of ``widget``."""
    active = [True]

    def on_configure(event=None):
        # A window also receives the events of everything inside it.
        if active and (event is None or event.widget is widget):
            scope.set_metrics(_read_tk(widget, font_scale))
    widget.bind("<Configure>", on_configure, add="+")
    widget.update_idletasks()
    on_configure()
    # Before Python 3.13, unbind() removes the handlers of the app too, so this one only goes quiet.
    return active.clear


# ── Qt for Python ───────────────────────────────────────────────────────────────────────
def metrics_from_qt(obj, use_available_geometry=False, font_scale=None):
    """Accepts a ``QWidget``/``QWindow`` (uses its size + screen) or a ``QScreen``.

    Qt geometry is already in logical pixels; ``devicePixelRatio`` is the density.
    """
    screen = obj
    width = height = None
    if hasattr(obj, "screen") and callable(getattr(obj, "screen")):
        screen = obj.screen()
        size = obj.size()
        width, height = size.width(), size.height()
    if screen is None:
        raise ValueError("object has no screen yet (call after show())")
    if width is None:
        g = screen.availableGeometry() if use_available_geometry else screen.geometry()
        width, height = g.width(), g.height()
    # With a fractional scale the window can have another ratio than its screen.
    ratio = getattr(obj, "devicePixelRatioF", None) or getattr(obj, "devicePixelRatio", screen.devicePixelRatio)
    dpr = float(ratio())
    dpi = float(screen.physicalDotsPerInch()) if hasattr(screen, "physicalDotsPerInch") else None
    if font_scale is None:
        font_scale = 1.0
    return DimenMetrics(width=width, height=height, density=dpr, font_scale=font_scale, dpi=dpi)


def bind_qt(window, scope, font_scale=None):
    """Follows a ``QWidget`` or ``QWindow``: size, monitor and scale. PySide6/2 and PyQt6/5."""
    core = import_module(_toolkit(window) + ".QtCore")
    types = getattr(core.QEvent, "Type", core.QEvent)
    watched = [t for t in (getattr(types, name, None) for name in (
        "Resize", "Show", "ScreenChangeInternal", "DevicePixelRatioChange")) if t is not None]
    screen = [None]

    def refresh(*_args):
        current = window.screen()
        if current is not screen[0]:
            leave_screen()
            screen[0] = current
            if current is not None:
                current.logicalDotsPerInchChanged.connect(refresh)
                current.physicalDotsPerInchChanged.connect(refresh)
        if current is not None and not window.size().isEmpty():
            scope.set_metrics(metrics_from_qt(window, font_scale=font_scale))

    def leave_screen():
        if screen[0] is not None:
            try:
                screen[0].logicalDotsPerInchChanged.disconnect(refresh)
                screen[0].physicalDotsPerInchChanged.disconnect(refresh)
            except (RuntimeError, TypeError):  # the monitor was unplugged
                pass
            screen[0] = None

    class Watcher(core.QObject):
        def eventFilter(self, _object, event):  # noqa: N802
            if event.type() in watched:
                refresh()
            return False

    watcher = Watcher(window)
    window.installEventFilter(watcher)
    window.destroyed.connect(lambda *_args: leave_screen())
    refresh()

    def unbind():
        leave_screen()
        try:
            window.removeEventFilter(watcher)
            watcher.deleteLater()
        except RuntimeError:  # the window is already gone, and the watcher with it
            pass
    return unbind


# ── Kivy ────────────────────────────────────────────────────────────────────────────────
def metrics_from_kivy(window=None):
    if window is None:
        from kivy.core.window import Window as window  # noqa: N813
    from kivy.metrics import Metrics
    return metrics_from_pixels(window.width, window.height, Metrics.density,
                               getattr(Metrics, "fontscale", 1.0), dpi=getattr(Metrics, "dpi", None))


def bind_kivy(scope, window=None):
    if window is None:
        from kivy.core.window import Window as window  # noqa: N813

    from kivy.clock import Clock
    from kivy.metrics import Metrics

    read = [None]

    def on_resize(*_a):
        read[0] = (window.width, window.height)
        scope.set_metrics(metrics_from_kivy(window))

    # On Windows, ``Window.size = ...`` sends on_resize while the window still has the old size, and does not send
    # it again. The next frame is drawn with the new one.
    late = Clock.create_trigger(on_resize)

    def on_draw(*_a):
        if (window.width, window.height) != read[0]:
            late()
    window.bind(on_resize=on_resize, on_draw=on_draw)
    # Kivy 1 has fixed metrics. Kivy 2 changes them when the window goes to another monitor.
    live = {n: on_resize for n in ("density", "fontscale")} if hasattr(Metrics, "fbind") else {}
    if live:
        Metrics.bind(**live)
    on_resize()

    def unbind():
        window.unbind(on_resize=on_resize, on_draw=on_draw)
        late.cancel()
        if live:
            Metrics.unbind(**live)
    return unbind


# ── Game / multimedia toolkits ───────────────────────────────────────────────────────────
def metrics_from_pygame(surface_or_size, density=1.0, font_scale=1.0):
    """pygame / pygame-ce: ``pygame.display.get_surface()`` or a ``(w, h)`` tuple in pixels.

    With ``pygame.SCALED`` / HiDPI windows pass ``density = drawable_w / window_w``.
    """
    if hasattr(surface_or_size, "get_size"):
        w, h = surface_or_size.get_size()
    else:
        w, h = surface_or_size
    return metrics_from_pixels(w, h, density, font_scale)


def bind_pygame(scope, density=1.0, font_scale=1.0):
    """Follows the window of pygame, which has no resize callback.

    Returns a function: call it once per frame, before drawing. It reads the window by itself and
    returns True when the size changed::

        follow_window = bind_pygame(hud)
        while running:
            follow_window()
    """
    pygame = import_module("pygame")

    def refresh():
        surface = pygame.display.get_surface()
        if surface is None:  # no window yet
            return False
        return scope.set_metrics(metrics_from_pygame(surface, density, font_scale))
    refresh()
    return refresh


def metrics_from_pyglet(window, font_scale=1.0):
    """pyglet / arcade windows (``get_size`` is logical, ``get_pixel_ratio`` the density)."""
    w, h = window.get_size()
    ratio = float(window.get_pixel_ratio()) if hasattr(window, "get_pixel_ratio") else 1.0
    return DimenMetrics(width=w, height=h, density=ratio, font_scale=font_scale)


def bind_pyglet(window, scope, font_scale=1.0):
    """Follows a pyglet or arcade window."""
    def refresh(*_args):
        scope.set_metrics(metrics_from_pyglet(window, font_scale))
    # Older versions do not have every event. A handler that returns None lets the others run.
    events = {n: refresh for n in ("on_resize", "on_scale") if n in window.event_types}
    window.push_handlers(**events)
    refresh()
    return lambda: window.remove_handlers(**events)


def metrics_from_wx(window, font_scale=1.0):
    size = window.GetClientSize()
    scale = 1.0
    for attr in ("GetDPIScaleFactor", "GetContentScaleFactor"):
        if hasattr(window, attr):
            scale = float(getattr(window, attr)())
            break
    # wx client size is in logical (DIP) units on macOS/GTK and physical px on MSW;
    # FromDIP/ToDIP normalise it when available.
    if hasattr(window, "ToDIP"):
        size = window.ToDIP(size)
    return DimenMetrics(width=size.GetWidth(), height=size.GetHeight(), density=scale, font_scale=font_scale)


def bind_wx(window, scope, font_scale=1.0):
    """Follows a ``wx.Window``. Handlers of the app keep running if both call ``event.Skip()``."""
    wx = import_module("wx")

    def refresh(event=None):
        if event is not None:
            event.Skip()
        size = window.GetClientSize()
        if size.GetWidth() > 0 and size.GetHeight() > 0:  # 0 while minimized
            scope.set_metrics(metrics_from_wx(window, font_scale))
    events = [getattr(wx, n) for n in ("EVT_SIZE", "EVT_DPI_CHANGED") if hasattr(wx, n)]
    for event_type in events:
        window.Bind(event_type, refresh)
    refresh()

    def unbind():
        if window:  # False once wx destroyed it
            for event_type in events:
                window.Unbind(event_type, handler=refresh)
    return unbind


def metrics_from_dearpygui(dpg=None, density=1.0, font_scale=1.0):
    if dpg is None:
        import dearpygui.dearpygui as dpg
    return metrics_from_pixels(dpg.get_viewport_client_width(), dpg.get_viewport_client_height(),
                               density, font_scale)


def bind_dearpygui(scope, dpg=None, density=1.0, font_scale=1.0):
    """Follows the viewport of Dear PyGui. Call it after ``create_viewport``.

    Dear PyGui keeps only one resize callback, and this takes it: in the app use
    ``scope.add_listener`` instead.
    """
    if dpg is None:
        import dearpygui.dearpygui as dpg

    def refresh():
        if dpg.get_viewport_client_width() > 0 and dpg.get_viewport_client_height() > 0:
            scope.set_metrics(metrics_from_dearpygui(dpg, density, font_scale))
    dpg.set_viewport_resize_callback(refresh)
    refresh()
    return lambda: dpg.set_viewport_resize_callback(None)


def metrics_from_panda3d(base=None, density=1.0, font_scale=1.0):
    """Panda3D / Ursina: ``base.win`` size in pixels."""
    if base is None:
        import builtins
        base = builtins.base  # Panda3D ShowBase global
    win = base.win
    return metrics_from_pixels(win.getXSize(), win.getYSize(), density, font_scale)


def bind_panda3d(scope, base=None, density=1.0, font_scale=1.0):
    """Follows the main window of Panda3D or Ursina."""
    from direct.showbase.DirectObject import DirectObject
    if base is None:
        import builtins
        base = builtins.base

    def refresh(*_args):
        if base.win is not None and base.win.getXSize() > 0 and base.win.getYSize() > 0:
            scope.set_metrics(metrics_from_panda3d(base, density, font_scale))
    listener = DirectObject()  # its own, because each object keeps one handler per event
    listener.accept("window-event", refresh)
    refresh()
    return listener.ignoreAll


# ── Any of them ──────────────────────────────────────────────────────────────────────────
_QT = ("PySide6", "PyQt6", "PySide2", "PyQt5")


def _toolkit(window):
    """The package that made the window, also when its class is a subclass written by the app."""
    for cls in type(window).__mro__:
        root = cls.__module__.split(".")[0]
        if root in _QT or root in ("tkinter", "wx", "pyglet", "kivy", "direct"):
            return root
    raise TypeError("cannot follow %r: use the bind_* of its toolkit, or metrics_from_pixels" % (window,))


def follow(window=None, scope=None):
    """Makes sizes follow a window by themselves. Returns what the ``bind_*`` of its toolkit returns.

    ``window`` is a Tk, Qt, wx, pyglet, arcade or Kivy window, or the ``base`` of Panda3D. pygame and
    Dear PyGui have one window and no object for it, so leave ``window`` out. Without ``scope`` it is
    the default one, which ``appdimens.sdp`` and the other module names use::

        root = tkinter.Tk()
        follow(root)
        appdimens.sdp(16)  # always right for the current window
    """
    if scope is None:
        from .. import default_scope
        scope = default_scope()
    if window is None:
        found = [n for n in ("pygame", "dearpygui", "kivy") if n in sys.modules]
        if len(found) != 1:
            raise TypeError("pass the window to follow, or call the bind_* of the toolkit")
        return {"pygame": bind_pygame, "dearpygui": bind_dearpygui, "kivy": bind_kivy}[found[0]](scope)
    toolkit = _toolkit(window)
    if toolkit == "direct":
        return bind_panda3d(scope, window)
    if toolkit == "kivy":
        return bind_kivy(scope, window)
    bind = {"tkinter": bind_tk, "wx": bind_wx, "pyglet": bind_pyglet}.get(toolkit, bind_qt)
    return bind(window, scope)
