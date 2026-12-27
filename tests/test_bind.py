"""Opens a real window of every toolkit, changes its size, and checks that the sizes followed.

Each toolkit runs in a process of its own. One that is missing is skipped; ``APPDIMENS_TOOLKITS=1`` (CI) makes that a
failure.
"""
import importlib
import os
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = os.environ.get("APPDIMENS_TOOLKITS") == "1"


def until(condition, step):
    """Window managers answer when they want: runs the event loop until the condition is true."""
    end = time.time() + 15
    while not condition():
        assert time.time() < end, "the sizes did not follow the window"
        step()
        time.sleep(0.01)


def check(scope, resize, step, unbind=None):
    """300 × 533 and then 600 × 900, in any unit: what matters is that ``scope`` moves with the window."""
    changes = []
    scope.add_listener(changes.append)
    resize(600, 900)
    until(lambda: abs(scope.metrics.width * scope.metrics.density - 600) < 1.5, step)
    assert abs(scope.sdp(16) - 16 * scope.metrics.smallest_width / 300) < 1e-9
    assert changes
    resize(420, 700)
    until(lambda: abs(scope.metrics.width * scope.metrics.density - 420) < 1.5, step)
    if unbind is not None:
        unbind()
        before = scope.metrics
        resize(600, 900)
        for _ in range(20):
            step()
            time.sleep(0.01)
        assert scope.metrics == before


def tk():
    import tkinter
    import appdimens as ad
    from appdimens.integrations import follow
    root = tkinter.Tk()
    label = tkinter.Label(root, text="child")
    label.pack()
    calls = []
    root.bind("<Configure>", calls.append)
    unbind = follow(root)
    assert ad.metrics().width > 1
    check(ad.default_scope(), lambda w, h: root.geometry("%dx%d" % (w, h)), root.update, unbind)
    calls.clear()
    root.geometry("500x500")
    until(lambda: calls, root.update)  # unbinding keeps the handlers of the app


def qt(package):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = importlib.import_module(package + ".QtWidgets")
    gui = importlib.import_module(package + ".QtGui")
    import appdimens as ad
    from appdimens.integrations import bind_qt, follow
    app = widgets.QApplication([])

    class Window(widgets.QWidget):  # an app writes its own class
        pass
    window = Window()
    window.resize(300, 533)
    unbind = follow(window)
    assert ad.sdp(16) == 16
    window.show()
    check(ad.default_scope(), window.resize, app.processEvents, unbind)

    quick = gui.QWindow()
    quick.resize(300, 533)
    scope = ad.Dimens()
    unbind = bind_qt(quick, scope)
    quick.show()
    check(scope, quick.resize, app.processEvents, unbind)

    closed = Window()
    unbind = bind_qt(closed, scope)
    closed.deleteLater()
    del closed
    app.sendPostedEvents(None, 0)
    app.processEvents()
    unbind()  # after the window is gone


def two_monitors():
    """A window that goes to a monitor with twice the density, without changing its size."""
    import json
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
        json.dump({"screens": [
            {"name": name, "x": x, "y": 0, "width": 1600, "height": 1200, "logicalDpi": 96, "logicalBaseDpi": 96,
             "dpr": 1} for name, x in (("one", 0), ("two", 1600))]}, file)
    os.environ["QT_SCREEN_SCALE_FACTORS"] = "one=1;two=2"
    os.environ["QT_QPA_PLATFORM"] = "offscreen:configfile=" + os.path.basename(file.name)
    os.chdir(os.path.dirname(file.name))  # Qt splits this text at ":", which a Windows path has
    from PySide6.QtWidgets import QApplication, QWidget
    import appdimens as ad
    from appdimens.integrations import follow
    app = QApplication([])
    os.unlink(file.name)
    assert len(app.screens()) == 2
    window = QWidget()
    window.resize(300, 533)
    window.move(10, 10)
    follow(window)
    window.show()
    app.processEvents()
    assert ad.sdpPx(16) == 16
    window.move(1700, 10)
    until(lambda: ad.sdpPx(16) == 32, app.processEvents)
    assert ad.sdp(16) == 16
    window.move(10, 10)
    until(lambda: ad.sdpPx(16) == 16, app.processEvents)


def pyside6():
    qt("PySide6")


def pyqt6():
    qt("PyQt6")


def pyqt5():
    qt("PyQt5")


def pygame():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    import appdimens as ad
    from appdimens.integrations import follow
    pygame.init()
    frame = follow()  # before the window exists
    assert frame() is False
    pygame.display.set_mode((320, 480), pygame.RESIZABLE)
    assert frame() is True and frame() is False
    check(ad.default_scope(), lambda w, h: pygame.display.set_mode((w, h), pygame.RESIZABLE), frame)


def pyglet():
    import pyglet
    import appdimens as ad
    from appdimens.integrations import follow
    window = pyglet.window.Window(300, 533, resizable=True)
    calls = []

    @window.event
    def on_resize(width, height):
        calls.append((width, height))

    def step():
        window.switch_to()
        window.dispatch_events()
    unbind = follow(window)
    check(ad.default_scope(), window.set_size, step, unbind)
    assert calls


def wx():
    import wx
    import appdimens as ad
    from appdimens.integrations import follow
    app = wx.App()
    frame = wx.Frame(None, size=(300, 533))
    calls = []
    frame.Bind(wx.EVT_SIZE, lambda event: (calls.append(event), event.Skip()))
    unbind = follow(frame)
    frame.Show()

    def step():
        loop = app.GetTraits().CreateEventLoop()
        with wx.EventLoopActivator(loop):
            while loop.Pending():
                loop.Dispatch()
            loop.ProcessIdle()
    check(ad.default_scope(), lambda w, h: frame.SetClientSize(w, h), step, unbind)
    assert calls


def kivy():
    os.environ["KIVY_NO_ARGS"] = "1"
    from kivy.base import EventLoop
    from kivy.core.window import Window
    from kivy.metrics import Metrics
    import appdimens as ad
    from appdimens.integrations import follow
    unbind = follow(Window)
    EventLoop.ensure_window()
    scope = ad.default_scope()

    def resize(w, h):
        Window.size = (w, h)
    check(scope, resize, EventLoop.idle)
    Metrics.density = 2.0  # another monitor
    assert scope.metrics.density == 2.0
    unbind()
    Metrics.density = 1.0
    assert scope.metrics.density == 2.0


def dearpygui():
    import dearpygui.dearpygui as dpg
    import appdimens as ad
    from appdimens.integrations import follow
    dpg.create_context()
    dpg.create_viewport(width=300, height=533)
    unbind = follow()
    dpg.setup_dearpygui()
    dpg.show_viewport()

    def resize(w, h):  # Dear PyGui counts the border of the window, and Windows has one
        dpg.set_viewport_width(w + dpg.get_viewport_width() - dpg.get_viewport_client_width())
        dpg.set_viewport_height(h + dpg.get_viewport_height() - dpg.get_viewport_client_height())
    check(ad.default_scope(), resize, dpg.render_dearpygui_frame, unbind)
    dpg.destroy_context()


def panda3d():
    from panda3d.core import WindowProperties, loadPrcFileData
    # A machine without a video card draws in software, which Panda3D refuses unless told.
    loadPrcFileData("", "window-type onscreen\nwin-size 300 533\naudio-library-name null\nframebuffer-hardware false")
    from direct.showbase.ShowBase import ShowBase
    import appdimens as ad
    from appdimens.integrations import follow
    base = ShowBase()
    unbind = follow(base)

    def resize(w, h):
        properties = WindowProperties()
        properties.setSize(w, h)
        base.win.requestProperties(properties)
    check(ad.default_scope(), resize, base.taskMgr.step, unbind)


# (package to look for, whether it needs a display)
TOOLKITS = {
    "tk": ("tkinter", True), "pyside6": ("PySide6", False), "pyqt6": ("PyQt6", False),
    "pyqt5": ("PyQt5", False), "two_monitors": ("PySide6", False),
    "pygame": ("pygame", False), "pyglet": ("pyglet", True), "wx": ("wx", True), "kivy": ("kivy", True),
    "dearpygui": ("dearpygui", True), "panda3d": ("panda3d", True),
}


@pytest.mark.parametrize("name", sorted(TOOLKITS))
def test_follows_the_window(name):
    package, display = TOOLKITS[name]
    if not REQUIRED:
        pytest.importorskip(package)
        if display and sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
            pytest.skip("needs a display")
    env = dict(os.environ, PYTHONPATH=os.path.join(HERE, "..", "src"))
    done = subprocess.run([sys.executable, os.path.abspath(__file__), name], env=env, timeout=120,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = done.stdout.decode("utf-8", "replace")
    assert done.returncode == 0 and "followed" in output, output


def test_follow_refuses_what_it_does_not_know():
    from appdimens.integrations import follow
    with pytest.raises(TypeError, match="metrics_from_pixels"):
        follow(object())


if __name__ == "__main__":
    globals()[sys.argv[1]]()
    print("followed", flush=True)
    os._exit(0)  # some toolkits crash while Python closes, after the test is done
