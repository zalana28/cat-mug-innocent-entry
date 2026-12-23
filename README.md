# The Cat Clearly Did Not Knock Over That Mug

[![make.fun bounty](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/zalana28/cat-mug-innocent-entry/rank.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/zalana28/cat-mug-innocent-entry/reward.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry)

Entry for the make.fun bounty [The Cat Clearly Did Not Knock Over That Mug](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=cat-mug-innocent-entry).

One square picture, floor-level in a sunny kitchen: a grey tabby
sitting ramrod-straight on a round rug, front paws neatly together, tail
curled just so, gazing up at the viewer with enormous innocent eyes —
while a teal mug lies on its side in the foreground, coffee pooling
across the tiles, one guilty paw print in the spill. The yarn ball,
pointedly, is untouched.

## How to run

Python 3, standard library only — no dependencies.

```sh
python3 main.py
```

Writes a 1024×1024 PNG to `/output/entry.png`, plus a best-effort copy
beside the script as `./entry.png` (guarded, so a read-only repo
directory is fine). The picture is rasterized from scratch at 2×
supersampling by a small painter in `main.py` (scanline ellipses and
polygons, Catmull-Rom strokes, parametric hearts and leaves) and encoded
as PNG with `zlib`. Output is deterministic: byte-identical on every run.

## License

MIT — see [LICENSE](LICENSE).
