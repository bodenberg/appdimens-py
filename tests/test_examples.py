"""Opens the example apps and checks what they show.

Without a display or a toolkit the tests are skipped. In CI ``APPDIMENS_EXAMPLES=1`` makes that a failure.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
ROOTS = []  # keeps Tk alive to the end: PyPy crashes when it collects Tk before a StringVar, which still calls it
REQUIRED = os.environ.get("APPDIMENS_EXAMPLES") == "1"


def need(module):
    if REQUIRED:
        return __import__(module)
    return pytest.importorskip(module)


@pytest.fixture(scope="module")
def app():
    tk = need("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError as error:
        if REQUIRED:
            raise
        pytest.skip(str(error))
    ROOTS.append(root)
    from gallery import Gallery
    root.geometry("900x700")
    gallery = Gallery(root)
    gallery.pack(fill="both", expand=True)
    root.update()
    yield gallery
    root.destroy()


@pytest.fixture
def show(app):
    """``show(page, screen, rotated, font)`` → the values on the page."""
    def show(page, screen="Phone, 360 × 740", rotated=False, font="Font 100 %"):
        app.screen.set(screen)
        app.rotated.set(rotated)
        app.font_size.set(font)
        app.page.set(page)
        app.update()
        assert app.canvas.find_all(), page
        return dict(app.values)
    return show


def test_every_page_on_every_screen(app, show):
    from gallery import SCREENS
    for screen in SCREENS:
        for page in app.pages:
            for rotated in (False, True):
                values = show(page, screen, rotated)
                assert values and all(v > 0 for v in values.values()), (screen, page, values)


def test_strategies(show):
    values = show("Strategies")
    assert len(values) == 12
    assert values["sdp(16)"] == pytest.approx(19.2)
    assert show("Strategies", "Tablet, 800 × 1280")["sdp(16)"] == pytest.approx(16 * 800 / 300)


def test_rotation_and_screens(show):
    assert show("Departures")["columns"] == 1
    assert show("Departures", rotated=True)["columns"] == 2
    assert show("Conditions")["rotate(80, 50)"] == pytest.approx(96)
    assert show("Conditions", rotated=True)["rotate(80, 50)"] == pytest.approx(60)
    assert show("Conditions", "Split window, 360 × 400")["sdpi(16)"] == pytest.approx(16)
    assert show("Conditions", "TV, 960 × 540")["mode(16, TELEVISION, 24)"] == pytest.approx(24 * 1.8)


def test_this_window(app, show):
    values = show("Conditions", "This window")
    small = values["space_sw(10)"]
    app.winfo_toplevel().geometry("700x500")
    app.update()
    assert app.values["space_sw(10)"] < small  # the page followed the window
    app.winfo_toplevel().geometry("900x700")
    app.update()


def test_text(show):
    normal, large = show("Text"), show("Text", font="Font 160 %")
    assert large["ssp(14)"] == pytest.approx(normal["ssp(14)"] * 1.6)
    assert large["sem(14)"] == pytest.approx(normal["sem(14)"])


def test_your_own(app, show):
    values = show("Your own")
    assert values['cdp(48, "brand")'] == pytest.approx(48)
    assert values['cdp(48, "brandDense")'] == pytest.approx(48 * 0.85)
    before = app.formula.get()
    try:
        app.formula.set("base * 2")
        assert app.values["cdp(48, formula)"] == pytest.approx(96)
        app.formula.set("base * sww")  # a mistake shows a message
        assert "cdp(48, formula)" not in app.values
    finally:
        app.formula.set(before)


def test_resize_and_units(show):
    values = show("Resize")
    assert values["text 100"] > values["text 65"] > values["text 40"]
    phone, tablet = show("Units"), show("Units", "Tablet, 800 × 1280")
    assert phone["units.inch(1, metrics)"] == pytest.approx(96) == tablet["units.inch(1, metrics)"]


def test_pyside_demo():
    need("PySide6")
    from PySide6.QtWidgets import QApplication
    from pyside_demo import Window
    qt = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    qt.processEvents()
    # The label can make the window wider than asked where the fonts are wide, so read the real size.
    first = min(window.width(), window.height())
    assert window.layout().contentsMargins().left() == int(16 * first / 300)
    window.resize(720, 800)
    qt.processEvents()
    second = min(window.width(), window.height())
    assert second > first
    assert window.layout().contentsMargins().left() == int(16 * second / 300)


def test_pygame_demo(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame = need("pygame")
    from pygame_demo import draw_hud
    import appdimens as ad
    from appdimens.integrations import bind_pygame
    pygame.init()
    hud = ad.Dimens()
    follow_window = bind_pygame(hud)

    def draw(*size):
        window = pygame.display.set_mode(size, pygame.RESIZABLE)
        assert follow_window()
        return draw_hud(window, hud)
    small, large = draw(1280, 720), draw(3840, 2160)
    assert large.width == pytest.approx(small.width * 3, abs=3)
    assert draw(3440, 720).height == small.height  # ultrawide: the height decides
    pygame.quit()
