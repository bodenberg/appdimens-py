# Changelog

## Latest — in production (`main`)

- Sizes follow the window by themselves: `integrations.follow(window)`, and `bind_qt`, `bind_pygame`, `bind_pyglet`,
  `bind_wx`, `bind_dearpygui` and `bind_panda3d` beside the existing `bind_tk` and `bind_kivy`. Passing a size still works.
- Fixed: `metrics_from_tk` returned 1 × 1 before the window was on the screen, and `bind_tk` removed the `<Configure>`
  handlers of the app when unbound in Python older than 3.13. `bind_kivy` now follows a change of density,
  and on Windows a size the app itself gives to `Window.size`.
- `appdimens.custom`: custom scaling strategies, a port of `appdimens-dynamic` library-custom — factor
  lambdas (`custom_scale_strategy`), code/text formulas (`scaling_formula`), full configurations with
  rules per device / size / orientation / multi-window, the shared JSON document (`load_scaling_strategies`,
  `export_scaling_strategies`), built-ins and presets; `cdp`, `cdp_px`, `csp`, `csp_px`, `csp_units`.
  Reproduces the cross-platform 540-case fixture.
- `examples/gallery.py`: a complete example app in Tkinter, with every feature on a screen you choose. It replaces
  `tk_demo.py`. The PySide6 and pygame examples follow the window by themselves and are opened by the tests.
- **Fix:** formulas and JSON documents nested without end are refused with the normal error
  (more than 64 levels, or 300 operators in a formula). They raised `RecursionError`.
- **Fix:** `DimenMetrics.replace()` and `update()` lost a `smallest_width`, `dpi` or `orientation` given earlier, so
  millimetres and split windows were wrong after any change. A size change still decides the orientation again.

## 3.2.0 — first release

- Pure-Python port of AppDimens 3.2: 12 strategies, 11 axis variants (`s`/`h`/`w` + inverters), flags `a`/`i`/`ia`,
  kinds `dp`/`sp`/`em`, `Px`, custom aspect-ratio sensitivity, percent space, facilitators.
- `Dimens` scopes with lock-free immutable state and change listeners; module-level tokens via PEP 562.
- String expressions with bounded cache: `dimen("16asdp")`, `"10spaceW"`, `"5mm"`, `"3px"`.
- `units` (mm/cm/inch ↔ dp/px/sp) and `resize` (O(log n) auto-resize text).
- Adapters: Tkinter, Qt for Python, Kivy, pygame, pyglet/arcade, wxPython, Dear PyGui, Panda3D, Blender.
- Blender add-on/Extension (2.80 → 4.x) with panel, render-relative text operator and API.
- Parity tests against vectors generated from the reference implementation (1e-12).
