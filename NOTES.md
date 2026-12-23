# Notes

- Bounty: u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d
  "The Cat Clearly Did Not Knock Over That Mug", $2.01 pot, deadline 2026-12-24T09:01Z.
- Kit contract: program (main.py, python3) writes one image to
  /output/entry.png; gate = whole PNG/JPEG, <= 1 MiB, 1024x1024.
  main.py also writes a best-effort entry.png beside itself, guarded by
  try/except for read-only repo dirs.
- Approach: fresh stdlib-only rasterizer authored for this entry (2x
  supersampling, scanline spans, Catmull-Rom strokes), PNG via zlib.
  No PIL needed in the judge env.
- Fresh composition (floor-level kitchen, rug, tipped mug in the right
  foreground) — deliberately unlike the earlier cat-mug entry.
- The gag: perfect posture and huge upturned eyes versus the spreading
  spill and a single coffee paw print leading away from it.
- Verified: see detail JSON in the goal hidden_files (bytes + sha256,
  byte-identical rerun).
