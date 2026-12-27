# Integrations

All adapters live in `appdimens.integrations` and are duck-typed (no toolkit import at module load).
Logical unit = the unit the toolkit lays out in; `density` = physical pixels per logical unit.

`follow(window)` picks the binding of the toolkit by the class of the window. Every `bind_*` can also be called directly.

| Toolkit | Logical unit | Density source | Binding | What it listens to |
|---------|--------------|----------------|---------|--------------------|
| Tkinter | physical px ÷ (dpi/96) | `tk scaling × 72 / 96` | `bind_tk(root, scope)` | `<Configure>` |
| Qt for Python | Qt logical px | `devicePixelRatio()` of the window | `bind_qt(widget, scope)` | resize, show, change of monitor, scale and DPI |
| Kivy | px ÷ `Metrics.density` | `kivy.metrics.Metrics` | `bind_kivy(scope)` | `on_resize`, `density` and `fontscale` |
| pygame / pygame-ce | px | pass `drawable / window` when HiDPI | `bind_pygame(scope, density)` | nothing: call the function it returns in each frame |
| pyglet / arcade | window size | `get_pixel_ratio()` | `bind_pyglet(window, scope)` | `on_resize`, `on_scale` |
| wxPython | DIP (`ToDIP`) | `GetDPIScaleFactor()` | `bind_wx(frame, scope)` | `EVT_SIZE`, `EVT_DPI_CHANGED` |
| Dear PyGui | viewport px | pass yours | `bind_dearpygui(scope)` | the viewport resize callback |
| Panda3D / Ursina | `base.win` px | pass yours | `bind_panda3d(scope, base)` | `window-event` |
| Blender | UI unit / output px | `preferences.system.ui_scale` / 1 | see [BLENDER.md](BLENDER.md) | read in each draw |

Every binding except the one of pygame returns a function that stops it. Good to know:

- **pygame** has no resize callback, so `bind_pygame` (and `follow()`) returns a function to call once per frame. It reads
  the window by itself and returns `True` when the size changed.
- **Dear PyGui** keeps only one resize callback, and the binding takes it. Use `scope.add_listener` in the app.
- **wxPython**: a handler of the app for `EVT_SIZE` must call `event.Skip()`, or the events stop there.
- **Tk** reads the scale of the screen when it starts and does not change it on another monitor. If you change
  `tk scaling`, the next resize uses it.
- Give the window a size of its own, such as `root.geometry("360x640")`. A window that takes its size from its content
  would grow with the sizes, and the sizes with it.
- The **font size of the system** is only known in Kivy. For the others pass `font_scale` to the `bind_*`.

## Without a window

Images, PDF files, servers and tests have no window to read. Give the size of the page:

```python
card = ad.Dimens(ad.DimenMetrics(width=1200, height=630))
```

`set_metrics` and `update` also work in an app that follows a window, until the window changes again.

## Games written in Python

Use `ftsdp` (fit) for HUD elements that must never be cropped on ultrawide or portrait screens, `flsdp` (fill) for
backgrounds that must always cover, `asdp` for menus. For engine-level features (letterbox viewports, world ↔ screen,
safe areas, upscalers) see [appdimens-games](https://github.com/bodenberg/appdimens-games), whose C API can be called
through `ctypes`/`cffi`.
