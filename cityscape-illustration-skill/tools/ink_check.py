#!/usr/bin/env python3
"""
ink_check.py - does your "two-ink" poster really use two inks?

Image models agree to "two inks only" the way cats agree to "stay off the
table". This script measures what actually came back.

Every pixel is compared with the approved background and inks in CIELAB space:

  background    close to the background colour
  ink           close to an approved ink
  blend         on the line between two approved colours (anti-aliasing, paper
                showing through a fill edge); weight is split between the two
  shade drift   not close to any approved colour, but the same hue family as one
                of the inks (e.g. a darker navy outline, a brighter gold fill).
                Reads as "the same ink" to the eye, but is a separate colour on
                press unless you snap it.
  third-ink     a different hue, or black/grey when no neutral ink was approved.
  suspect       This is what the skill forbids.

Reported: ink ratio by family (primary : secondary), inked share of the canvas,
how far each ink drifted from its hex code, and the most common suspects.
Optional outputs: a stray map (drift in orange, third-ink suspects in magenta)
and a "snapped" preview where every pixel is forced to an approved colour.

Examples
--------
  python tools/ink_check.py gallery/moscow-idaho.png \
      --bg FFFFFF --ink 303030 --ink B3A369 --stray-map out/moscow_stray.png

  # Palette unknown? Let the script guess (treat the result as an estimate):
  python tools/ink_check.py gallery/ulsan.png --auto

Exit code is 1 when third-ink suspects exceed --max-stray (default 2 %), so it
can sit in CI and complain on your behalf. This measures a raster file; it is
not a print-readiness check.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

NEUTRAL_C = 10.0       # chroma below this counts as black/grey/white
HUE_WINDOW = 25.0      # degrees: "same hue family"


# ---------------------------------------------------------------- colour maths
def hex_to_rgb(h: str) -> np.ndarray:
    h = h.strip().lstrip("#")
    if len(h) != 6:
        raise argparse.ArgumentTypeError(f"not a 6-digit hex colour: {h!r}")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def rgb_to_hex(rgb) -> str:
    r, g, b = (int(round(float(c))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB (0-255, shape (..., 3)) -> CIELAB (D65)."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = (c @ m.T) / np.array([0.95047, 1.0, 1.08883])
    eps, kappa = 216 / 24389, 24389 / 27
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def chroma_hue(lab: np.ndarray):
    c = np.hypot(lab[..., 1], lab[..., 2])
    h = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    return c, h


def hue_gap(h1, h2):
    d = np.abs(h1 - h2) % 360
    return np.minimum(d, 360 - d)


# ------------------------------------------------------------- palette guesser
def guess_palette(px: np.ndarray, n_inks: int = 2, k: int = 8, seed: int = 0):
    """Small k-means. Largest cluster = background; inks = populous clusters
    clearly different from the background AND from each other. An estimate."""
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(px), size=min(80000, len(px)), replace=False)
    rgb = px[idx]
    x = srgb_to_lab(rgb)
    centers = x[rng.choice(len(x), size=k, replace=False)]
    for _ in range(40):
        lbl = ((x[:, None, :] - centers[None]) ** 2).sum(-1).argmin(1)
        new = np.array([x[lbl == i].mean(0) if (lbl == i).any() else centers[i]
                        for i in range(k)])
        if np.allclose(new, centers):
            break
        centers = new
    counts = np.bincount(lbl, minlength=k)
    bg = int(counts.argmax())
    cand = [i for i in range(k) if i != bg
            and np.linalg.norm(centers[i] - centers[bg]) > 35]
    cand.sort(key=lambda i: -counts[i] * np.linalg.norm(centers[i] - centers[bg]))
    inks = []
    for i in cand:
        if all(np.linalg.norm(centers[i] - centers[j]) > 30 for j in inks):
            inks.append(i)
        if len(inks) == n_inks:
            break
    return rgb[lbl == bg].mean(0), [rgb[lbl == i].mean(0) for i in inks]


# ------------------------------------------------------------------ the check
def analyse(img_rgb: np.ndarray, bg_rgb, inks_rgb, tol: float):
    h, w, _ = img_rgb.shape
    px = img_rgb.reshape(-1, 3).astype(np.float64)
    lab = srgb_to_lab(px)
    n = len(lab)

    pal_rgb = [np.asarray(bg_rgb, float)] + [np.asarray(c, float) for c in inks_rgb]
    pal = srgb_to_lab(np.array(pal_rgb))                     # 0 = background
    P = len(pal)

    d_pt = np.linalg.norm(lab[:, None, :] - pal[None], axis=-1)
    nearest = d_pt.argmin(1)
    pure = d_pt.min(1) <= tol

    weights = np.zeros((n, P))
    weights[np.arange(n), nearest] = 1.0
    best = np.full(n, np.inf)
    seg_w = np.zeros((n, P))
    for i in range(P):
        for j in range(i + 1, P):
            a, b = pal[i], pal[j]
            ab = b - a
            t = np.clip(((lab - a) @ ab) / (ab @ ab), 0, 1)
            d = np.linalg.norm(lab - (a + t[:, None] * ab), axis=1)
            better = d < best
            best[better] = d[better]
            seg_w[better] = 0
            seg_w[better, i] = 1 - t[better]
            seg_w[better, j] = t[better]
    blend = ~pure & (best <= tol)
    stray = ~pure & ~blend
    weights[blend] = seg_w[blend]
    weights[stray] = 0

    # sort stray pixels into "shade drift" of an ink vs third-ink suspects
    pc, ph = chroma_hue(lab)
    ic, ih = chroma_hue(pal[1:])
    family = np.full(n, -1)
    for k in range(P - 1):
        if ic[k] < NEUTRAL_C:                       # neutral ink (black/charcoal)
            same = pc < NEUTRAL_C
        else:
            same = (pc >= NEUTRAL_C) & (hue_gap(ph, ih[k]) <= HUE_WINDOW)
        take = stray & same & (family < 0)
        family[take] = k
    drift = stray & (family >= 0)
    suspect = stray & (family < 0)
    for k in range(P - 1):
        weights[drift & (family == k), k + 1] = 1.0

    ink_w = weights[:, 1:].sum(0)

    # what did each ink actually come out as? (dominant solid colour of its family)
    rendered = []
    bg_lab = pal[0]
    for k in range(P - 1):
        mine = ((nearest == k + 1) & pure) | (drift & (family == k)) | \
               (blend & (seg_w[:, k + 1] > 0.8))
        solid = mine & (np.linalg.norm(lab - bg_lab, axis=1) > 40)
        if solid.sum() < 50:
            rendered.append((None, None))
            continue
        sp = px[solid]
        keys = (sp // 16).astype(int) @ np.array([256, 16, 1])
        uniq, inv, cnt = np.unique(keys, return_inverse=True, return_counts=True)
        top = cnt.argmax()
        col = sp[inv == top].mean(0)
        rendered.append((col, float(np.linalg.norm(srgb_to_lab(col) - pal[k + 1]))))

    suspects = []
    if suspect.any():
        sp = px[suspect]
        keys = (sp // 32).astype(int) @ np.array([64, 8, 1])
        uniq, inv, cnt = np.unique(keys, return_inverse=True, return_counts=True)
        for t in cnt.argsort()[::-1][:5]:
            share = 100 * cnt[t] / n
            if share >= 0.05:                      # ignore specks
                suspects.append((rgb_to_hex(sp[inv == t].mean(0)), share))

    return {
        "size": (w, h),
        "background_pct": 100 * weights[:, 0].sum() / n,
        "ink_coverage_pct": 100 * ink_w.sum() / n,
        "ink_share_pct": 100 * ink_w / max(ink_w.sum(), 1e-9),
        "blend_pct": 100 * blend.mean(),
        "drift_pct": 100 * drift.mean(),
        "suspect_pct": 100 * suspect.mean(),
        "rendered": rendered,
        "suspects": suspects,
        "drift_mask": drift.reshape(h, w),
        "suspect_mask": suspect.reshape(h, w),
        "nearest": nearest.reshape(h, w),
        "pal_rgb": pal_rgb,
    }


def write_stray_map(img_rgb, drift, suspect, path: Path):
    grey = img_rgb.astype(np.float64).mean(-1, keepdims=True)
    out = 255 - (255 - np.repeat(grey, 3, -1)) * 0.22          # ghost of the art
    out[drift] = (255, 150, 0)                                 # orange: shade drift
    out[suspect] = (230, 0, 200)                               # magenta: third-ink suspect
    Image.fromarray(out.astype(np.uint8)).save(path)


def write_snapped(nearest, pal_rgb, path: Path):
    pal = np.clip(np.round(np.array(pal_rgb)), 0, 255).astype(np.uint8)
    Image.fromarray(pal[nearest]).save(path)


# ------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Measure ink ratio, hex drift and third-ink suspects in a limited-ink illustration.")
    p.add_argument("image", type=Path)
    p.add_argument("--bg", type=hex_to_rgb, help="background hex, e.g. FFFFFF")
    p.add_argument("--ink", type=hex_to_rgb, action="append", default=[],
                   help="approved ink hex; repeat for the second ink (primary first)")
    p.add_argument("--auto", action="store_true", help="guess background + inks")
    p.add_argument("--n-inks", type=int, default=2, help="inks to guess with --auto")
    p.add_argument("--tol", type=float, default=14.0,
                   help="match tolerance in Delta E 1976 (default 14; generated art is noisy)")
    p.add_argument("--target", default="80:20", help="intended primary:secondary ratio")
    p.add_argument("--max-stray", type=float, default=2.0,
                   help="fail (exit 1) above this %% of third-ink suspects")
    p.add_argument("--stray-map", type=Path, help="PNG: drift in orange, suspects in magenta")
    p.add_argument("--snap", type=Path, help="PNG snapped to the approved colours")
    a = p.parse_args(argv)

    img = np.asarray(Image.open(a.image).convert("RGB"))
    if a.auto:
        bg, inks = guess_palette(img.reshape(-1, 3).astype(np.float64), a.n_inks)
        print("Guessed palette (estimate): bg", rgb_to_hex(bg),
              "| inks", ", ".join(rgb_to_hex(c) for c in inks))
    else:
        if a.bg is None or not a.ink:
            p.error("give --bg and at least one --ink, or use --auto")
        if len(a.ink) > 2:
            print("Note: more than two inks given; the skill's default is two.")
        bg, inks = a.bg, a.ink

    r = analyse(img, bg, inks, a.tol)
    w, h = r["size"]
    print(f"\n{a.image.name}  ({w} x {h})")
    print(f"  background               {r['background_pct']:5.1f} %")
    print(f"  inked (blends + drift)   {r['ink_coverage_pct']:5.1f} %")
    for i, (c, s, (rc, de)) in enumerate(zip(inks, r["ink_share_pct"], r["rendered"])):
        role = ("primary", "secondary")[i] if i < 2 else f"ink {i + 1}"
        came = f"came out as {rgb_to_hex(rc)} (dE {de:4.1f})" if rc is not None else "barely used"
        print(f"    {role:<9} {rgb_to_hex(c)}  {s:5.1f} % of ink   {came}")
    print(f"  anti-alias blends        {r['blend_pct']:5.1f} %  (fine)")
    print(f"  shade drift              {r['drift_pct']:5.1f} %  (same hue, off-hex: snap before print)")
    print(f"  third-ink suspects       {r['suspect_pct']:5.1f} %")
    for hx, pct in r["suspects"]:
        print(f"    {hx}  {pct:4.2f} % of canvas")
    if len(inks) == 2:
        s = r["ink_share_pct"]
        print(f"  ratio  target {a.target}  ->  measured {s[0]:.0f}:{s[1]:.0f}")

    if a.stray_map:
        a.stray_map.parent.mkdir(parents=True, exist_ok=True)
        write_stray_map(img, r["drift_mask"], r["suspect_mask"], a.stray_map)
        print(f"  stray map -> {a.stray_map}")
    if a.snap:
        a.snap.parent.mkdir(parents=True, exist_ok=True)
        write_snapped(r["nearest"], r["pal_rgb"], a.snap)
        print(f"  snapped   -> {a.snap}")

    ok = r["suspect_pct"] <= a.max_stray
    print("  verdict:", "PASS - two inks, as promised." if ok else
          f"FIX - {r['suspect_pct']:.1f} % third-ink suspects. Someone smuggled in another colour.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
