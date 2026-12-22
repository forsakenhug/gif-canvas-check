# GIF Canvas Check

Find GIF frames that extend past the width or height declared in the file. Useful in export tests when a frame count looks right but larger frames get clipped, for example when converting mixed-size TIFF pages to GIF.

```sh
python gif_canvas_check.py output.gif
python -m unittest -v
```

The JSON reports canvas dimensions and each offending frame's rectangle (1-based frame numbers, coordinates and exclusive edges in pixels). Exit code 0: frames fit; 1: at least one overflows; 2: the input could not be read as a GIF block stream. Python 3.8+; no dependencies.

This checks the logical screen and image descriptors described by the [GIF89a specification](https://giflib.sourceforge.net/gifstandard/GIF89a.html). It does not render frames, validate compressed pixels, read TIFFs, or repair files. An exporter that cropped pixels before writing descriptors can still pass.
