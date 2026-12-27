"""The complete example: everything the library does, on a screen you choose. Needs only Tkinter.

    pip install appdimens
    python examples/gallery.py

Pick a screen on top (this window, phone, tablet, TV…) and a page on the left. The chosen screen is drawn to scale:
its zoom is the density of the scope, so the ``…Px`` tokens return pixels of the canvas.
"""
import math
import os
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

import appdimens as ad
from appdimens import custom, resize, units
from appdimens.integrations import metrics_from_tk

NIGHT, PANEL, LINE, BAR = "#0E1A2B", "#17273D", "#2B4468", "#5B7393"
INK, DIM, LAMP = "#F4F1E8", "#9AA6B8", "#FFC53D"

# Width and height in dp, UI mode, split window. None is the real window.
SCREENS = {
    "This window": None,
    "Phone, 360 × 740": (360, 740, ad.UiModeType.NORMAL, False),
    "Unfolded phone, 673 × 841": (673, 841, ad.UiModeType.FOLD_OPEN, False),
    "Tablet, 800 × 1280": (800, 1280, ad.UiModeType.NORMAL, False),
    "Laptop, 1440 × 900": (1440, 900, ad.UiModeType.DESK, False),
    "TV, 960 × 540": (960, 540, ad.UiModeType.TELEVISION, False),
    "Watch, 220 × 220": (220, 220, ad.UiModeType.WATCH, False),
    "Split window, 360 × 400": (360, 400, ad.UiModeType.NORMAL, True),
}
FONT_SIZES = {"Font 100 %": 1.0, "Font 130 %": 1.3, "Font 160 %": 1.6}

STRATEGIES = [
    ("sdp", "scaled: grows with the smallest side"),
    ("asdp", "auto: slows down from 480 dp on"),
    ("psdp", "percent: a share of the smallest side"),
    ("pwsdp", "power: grows less than the screen"),
    ("fsdp", "fluid: from 0.8 to 1.2 times"),
    ("isdp", "interpolated: half of the growth"),
    ("logsdp", "logarithmic: grows very slowly"),
    ("dgsdp", "diagonal"),
    ("prsdp", "perimeter: width plus height"),
    ("ftsdp", "fit: the design always fits inside"),
    ("flsdp", "fill: the design always covers"),
    ("dsdp", "density: pixels per dp"),
]

TRAINS = [("21:52", "Vienna", "via Salzburg"), ("22:15", "Zagreb", "via Villach"),
          ("22:40", "Rome", "via Bologna"), ("23:05", "Hamburg", "via Hannover")]

# Your own strategies, in three ways: the JSON document shared with every platform, code, and a text formula.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies.json"), encoding="utf-8") as _f:
    custom.load_scaling_strategies(_f.read())
product = custom.custom_scale_strategy(lambda s: s.clamp(s.width / 360, 0.85, 1.8))
hud = custom.scaling_formula(lambda s: s.base * s.pow(s.sw / 360, 0.8))
FORMULA = "base * clamp(pow(sw / 360, 0.6), 0.85, 1.6)"


class Gallery(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.scope = ad.Dimens()              # one scope per window
        self.values = {}                      # what the page shows, for the tests
        self.fonts = {}
        self.pages = {
            "Departures": self.departures, "Strategies": self.strategies, "Conditions": self.conditions,
            "Text": self.text_sizes, "Your own": self.your_own, "Resize": self.resizing, "Units": self.physical_units,
        }
        self.page = tk.StringVar(value="Departures")
        self.screen = tk.StringVar(value="This window")
        self.font_size = tk.StringVar(value="Font 100 %")
        self.rotated = tk.BooleanVar()
        self.formula = tk.StringVar(value=FORMULA)

        bar = ttk.Frame(self, padding=8)
        bar.pack(side="top", fill="x")
        ttk.Combobox(bar, textvariable=self.screen, values=list(SCREENS), state="readonly", width=26).pack(side="left")
        ttk.Checkbutton(bar, text="Rotate", variable=self.rotated).pack(side="left", padx=8)
        ttk.Combobox(bar, textvariable=self.font_size, values=list(FONT_SIZES), state="readonly",
                     width=11).pack(side="left")
        ttk.Label(bar, text="Formula").pack(side="left", padx=(16, 4))
        ttk.Entry(bar, textvariable=self.formula).pack(side="left", fill="x", expand=True)
        menu = ttk.Frame(self, padding=8)
        menu.pack(side="left", fill="y")
        for name in self.pages:
            ttk.Radiobutton(menu, text=name, value=name, variable=self.page).pack(anchor="w", pady=3)
        self.room = tk.Frame(self, bg=PANEL)
        self.room.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(self.room, bg=NIGHT, highlightthickness=0)

        for variable in (self.page, self.screen, self.font_size, self.rotated, self.formula):
            variable.trace_add("write", lambda *_: self.refresh())
        self.scope.add_listener(lambda _metrics: self.draw())
        self.room.bind("<Configure>", lambda _event: self.refresh())
        for event, step in (("<Button-4>", -1), ("<Button-5>", 1)):
            self.canvas.bind(event, lambda _e, step=step: self.canvas.yview_scroll(step, "units"))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    # ── The chosen screen ────────────────────────────────────────────────────────────────
    def refresh(self):
        """Publishes the chosen screen. A real app only needs ``bind_tk(root, scope)``."""
        font_scale = FONT_SIZES[self.font_size.get()]
        chosen = SCREENS[self.screen.get()]
        room_w, room_h = self.room.winfo_width(), self.room.winfo_height()
        if room_w < 50 or room_h < 50:
            return  # not on the screen yet
        if chosen is None:
            self.canvas.place(x=0, y=0, width=room_w, height=room_h)
            metrics = metrics_from_tk(self.room, font_scale)
        else:
            width, height, ui_mode, split = chosen
            if self.rotated.get():
                width, height = height, width
            zoom = min(room_w / width, room_h / height)
            self.canvas.place(x=(room_w - width * zoom) / 2, y=0, width=width * zoom, height=height * zoom)
            metrics = ad.DimenMetrics(width=width, height=height, density=zoom, font_scale=font_scale,
                                      ui_mode=ui_mode, multi_window=split, dpi=96 * zoom)
        if not self.scope.set_metrics(metrics):
            self.draw()  # same screen, other page or formula

    # ── Drawing: every size is a token, in pixels of the canvas ──────────────────────────
    def draw(self):
        s = self.scope
        self.canvas.delete("all")
        self.values = {}
        self.left = s.sdpPx(14)
        self.wide = s.metrics.width * s.metrics.density - 2 * self.left
        self.y = self.left
        self.pages[self.page.get()]()
        bottom = max(self.y + self.left, s.metrics.height * s.metrics.density)
        self.canvas.configure(scrollregion=(0, 0, self.wide + 2 * self.left, bottom))
        self.canvas.yview_moveto(0)

    def font(self, pixels, bold=False):
        key = (max(1, int(round(pixels))), bold)
        if key not in self.fonts:  # a negative size is in pixels
            self.fonts[key] = tkfont.Font(self, family="Helvetica", size=-key[0], weight="bold" if bold else "normal")
        return self.fonts[key]

    def text(self, value, x, y, pixels, color=INK, bold=False, width=0, anchor="nw"):
        """Draws a text and returns the y below it."""
        item = self.canvas.create_text(x, y, text=value, font=self.font(pixels, bold), fill=color, anchor=anchor,
                                       width=max(0, width))
        return self.canvas.bbox(item)[3]

    def box(self, x, y, width, height, color):
        self.canvas.create_rectangle(x, y, x + width, y + height, fill=color, width=0)

    def heading(self, title, note=""):
        s = self.scope
        self.y = self.text(title, self.left, self.y, s.sspPx(16), bold=True, width=self.wide)
        if note:
            self.y = self.text(note, self.left, self.y, s.sspPx(11), DIM, width=self.wide)
        self.y += s.sdpPx(8)

    def row(self, call, value, note="", unit="dp", largest=0.0):
        """A call, its value and, with ``largest``, a bar."""
        s = self.scope
        self.values[call] = value
        shown = "%.2f %s" % (value, unit)
        right = self.left + self.wide
        self.text(shown, right, self.y, s.sspPx(12), LAMP, anchor="ne")
        room = self.wide - self.font(s.sspPx(12)).measure(shown) - s.sdpPx(8)
        self.y = self.text(call, self.left, self.y, s.sspPx(12), width=room)
        if note:
            self.y = self.text(note, self.left, self.y, s.sspPx(10), DIM, width=self.wide)
        if largest:
            self.box(self.left, self.y, self.wide * value / largest, s.sdpPx(4), BAR)
            self.y += s.sdpPx(4)
        self.y += s.sdpPx(7)

    # ── Pages ────────────────────────────────────────────────────────────────────────────
    def departures(self):
        """A real screen: two columns in a wide landscape window."""
        s = self.scope
        top, pad = self.y, s.sdpPx(16)
        hero = self.canvas.create_rectangle(0, 0, 0, 0, fill=LAMP, width=0)
        y = self.text("Night trains", self.left + pad, top + pad, s.sspPx(26), NIGHT, bold=True)
        y = self.text("Fall asleep here, have breakfast there. Beds from 39 €.", self.left + pad, y, s.sspPx(13), NIGHT,
                      width=self.wide - 2 * pad)
        self.canvas.coords(hero, self.left, top, self.left + self.wide, y + pad)
        gap = s.sdpPx(8)
        columns = 2 if s.metrics.is_landscape and s.metrics.width >= 700 else 1
        width = (self.wide - gap * (columns - 1)) / columns
        height = s.sspPx(46)
        time_width = self.font(s.sspPx(19), bold=True).measure("00:00") + 2 * s.sdpPx(12)
        y += pad + gap
        for i, (time, city, via) in enumerate(TRAINS):
            x = self.left + (i % columns) * (width + gap)
            row_y = y + (i // columns) * (height + gap)
            self.box(x, row_y, width, height, PANEL)
            self.text(time, x + s.sdpPx(12), row_y + height / 2, s.sspPx(19), LAMP, bold=True, anchor="w")
            below = self.text(city, x + time_width, row_y + s.sspPx(5), s.sspPx(14), bold=True)
            self.text(via, x + time_width, below, s.sspPx(11), DIM)
        self.y = y + math.ceil(len(TRAINS) / columns) * (height + gap)
        self.values["columns"] = columns

    def strategies(self):
        m = self.scope.metrics
        self.heading("The 12 strategies", "%d × %d dp, %s, density %.2f" % (
            m.width, m.height, "landscape" if m.is_landscape else "portrait", m.density))
        # scope.fn("asdp")(16) is scope.asdp(16), by name.
        rows = [(token, note, self.scope.fn(token)(16)) for token, note in STRATEGIES]
        largest = max(value for _token, _note, value in rows)
        for token, note, value in rows:
            self.row("%s(16)" % token, value, note, largest=largest)

    def conditions(self):
        s = self.scope
        self.heading("Which side it follows")
        self.row("sdp(16)", s.sdp(16), "smallest side: the same when you rotate")
        self.row("hdp(16)", s.hdp(16), "height")
        self.row("wdp(16)", s.wdp(16), "width")
        self.row("sdpPh(16)", s.sdpPh(16), "smallest side, but height in portrait")
        self.row("wdpLh(16)", s.wdpLh(16), "width, but height in landscape")
        self.row("sdpa(16)", s.sdpa(16), "corrected by the aspect ratio")
        self.row("sdpi(16)", s.sdpi(16), "not scaled in a split window")
        self.row("sdpPx(16)", s.sdpPx(16), "in physical pixels", unit="px")
        self.row('scope("16sdp")', s("16sdp"), "as text, for themes and settings files")
        self.heading("Another value for some screens")
        self.row("rotate(80, 50)", s.rotate(80, 50), "50 in landscape")
        self.row("mode(16, TELEVISION, 24)", s.mode(16, ad.UiModeType.TELEVISION, 24), "24 on a TV")
        self.row("qualifier(16, [(600, 24)])", s.qualifier(16, [(600, 24)]), "24 from 600 dp on")
        self.row("screen(16, TELEVISION, 540, 40)", s.screen(16, ad.UiModeType.TELEVISION, 540, 40),
                 "40 on a TV of at least 540 dp")
        self.heading("A share of the screen")
        self.row("space_w(10)", s.space_w(10), "10 % of the width")
        self.row("space_h(10)", s.space_h(10), "10 % of the height")
        self.row("space_sw(10)", s.space_sw(10), "10 % of the smallest side")

    def text_sizes(self):
        s = self.scope
        self.heading("Text and font size", "Font size %d %%" % round(s.metrics.font_scale * 100))
        for token, note in (("ssp", "follows the font size"), ("sem", "ignores the font size"),
                            ("hsp", "follows the height"), ("wsp", "follows the width"),
                            ("pwssp", "grows less than the screen"), ("logssp", "grows slowly: long text")):
            self.row("%s(14)" % token, s.fn(token)(14), note)
            self.y = self.text("Breakfast is served one hour before arrival.", self.left, self.y,
                               s.fn(token + "Px")(14), width=self.wide) + s.sdpPx(8)

    def your_own(self):
        s = self.scope
        self.heading("Your own strategy", custom.require_scaling_strategy("brand").explain(s))
        rows = [
            ('cdp(48, "brand")', "brand", "from strategies.json"),
            ('cdp(48, "brandDense")', "brandDense", "extends brand, 15 % smaller"),
            ("cdp(48, product)", product, "code: a factor"),
            ("cdp(48, hud)", hud, "code: a formula"),
            ('cdp(48, "tabletFriendly")', "tabletFriendly", "preset"),
            ('cdp(48, "tvSafe")', "tvSafe", "preset"),
        ]
        values = [custom.cdp(48, strategy, s) for _call, strategy, _note in rows]
        for (call, _strategy, note), value in zip(rows, values):
            self.row(call, value, note, largest=max(values))
        self.y = self.text("Text with brand: it stops following the font size at 130 %.", self.left, self.y,
                           custom.csp_px(14, "brand", s), width=self.wide) + s.sdpPx(12)
        self.heading("The formula above", self.formula.get())
        try:
            self.row("cdp(48, formula)", custom.scaling_formula(self.formula.get()).dp(48, s))
        except ValueError as error:
            self.y = self.text(str(error), self.left, self.y, s.sspPx(12), LAMP, width=self.wide)

    def resizing(self):
        s = self.scope
        self.heading("Resize", "Each size is the largest that fits in its box.")
        headline = "The 22:15 to Zagreb"

        def measure(text, size):
            font = self.font(size, bold=True)
            return font.measure(text), font.metrics("linespace")

        height = s.sdpPx(56)
        for percent in (100, 65, 40):
            width = self.wide * percent / 100
            size = resize.auto_resize_text(headline, width, height, measure, min_size=6, max_size=200, step=1)
            self.box(self.left, self.y, width, height, PANEL)
            self.text(headline, self.left, self.y + height / 2, size, bold=True, anchor="w")
            self.values["text %d" % percent] = size
            self.y += height + s.sdpPx(8)
        # The same search with any other rule: the largest seat of 24 to 160 dp of which three fit in a row.
        gap = s.sdpPx(6)
        seats = resize.ResizeRange(s.to_px(24), s.to_px(160), s.to_px(4))
        side = seats.fit(lambda px: 3 * px + 2 * gap <= self.wide)
        for i in range(3):
            self.box(self.left + i * (side + gap), self.y, side, side, BAR)
        self.values["seat"] = s.to_dp(side)
        self.y += side + s.sdpPx(8)

    def physical_units(self):
        s = self.scope
        m = s.metrics
        self.heading("Physical units", "They do not grow with the screen. They are as exact as the dpi you give: "
                                       "here it is %.0f pixels per inch." % m.dpi)
        self.row("units.mm(10, metrics)", units.mm(10, m))
        self.row("units.cm(1, metrics)", units.cm(1, m))
        self.row("units.inch(1, metrics)", units.inch(1, m))
        self.row("units.mm_px(10, metrics)", units.mm_px(10, m), unit="px")
        self.row("units.mm_sp(4, metrics)", units.mm_sp(4, m), "text 4 mm high, whatever the font size", unit="sp")
        self.y = self.text("Platform 7", self.left, self.y, units.mm_px(4, m)) + s.sdpPx(12)
        self.heading("Five centimetres and a 1 euro coin")
        tick = units.mm_px(4, m)
        self.canvas.create_line(self.left, self.y, self.left + units.cm_px(5, m), self.y, fill=LAMP)
        for n in range(6):
            x = self.left + units.cm_px(n, m)
            self.canvas.create_line(x, self.y, x, self.y + tick, fill=LAMP)
        self.y += tick + s.sdpPx(12)
        coin = 2 * s.to_px(units.radius(23.25, ad.UnitType.MM, m))
        self.canvas.create_oval(self.left, self.y, self.left + coin, self.y + coin, fill=LAMP, width=0)
        self.y += coin


def main():
    root = tk.Tk()
    root.title("AppDimens")
    root.geometry("1000x760")
    Gallery(root).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
