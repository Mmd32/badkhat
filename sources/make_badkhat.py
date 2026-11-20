"""Derive Badkhat (بدخط) from the Dastkhat UFO sources by "bad handwriting" distortion.

Usage:  python3 -I make_badkhat.py <path/to/dastkhat-font/sources/ufo> <out_dir>
(the base is Dastkhat's round-dot cut, DastkhatDots, so dots start round; the axis map comes from Dastkhat.designspace)

Output: 9 UFO masters (3 weights x 3 MESS levels) and Badkhat.designspace with two axes:
    wght  100..900   (as in Dastkhat)
    MESS  0..100     "messiness": 0 = clean Dastkhat outlines, 60 = default Badkhat, 100 = wild

Every glyph is distorted deterministically (seeded by the glyph name), so builds are reproducible.
Per glyph:
  * smooth low-frequency warp of the outline (wobbly, uneven strokes) + a faint shaky layer + rough edges;
  * glyphs that do not connect to a neighbour (Latin, digits, isolated Arabic-script letters) get their own
    rotation, size, baseline bounce and a shared forward lean, so letters sit differently on the line;
  * every dot is rotated, resized and deformed, so dots look hand-stabbed instead of stamped;
  * the joining edges of cursive forms are pinned (the warp fades to 0 there), so Persian still connects;
  * metrics, advance widths, anchors, kerning and OpenType features are untouched, all masters stay
    point-compatible.
How hard each kind of glyph is distorted is set per class (CLASS_STRENGTH): Persian letters take the most,
Latin less, and digits least, because wrong digits cost the most when read.
"""
import sys, os, math, random, hashlib, copy
import numpy as np
import ufoLib2
from scipy import ndimage
from fontTools.misc.transform import Scale
from fontTools.pens.freetypePen import FreeTypePen
from fontTools.designspaceLib import (DesignSpaceDocument, AxisDescriptor, SourceDescriptor, AxisMappingDescriptor,
                                      InstanceDescriptor)

WEIGHT_MASTERS = {'Thin': 0.75, 'Regular': 1.0, 'Black': 1.10}   # warp share per weight master (thin strokes need a gentler warp)
# MESS axis location -> overall strength. 0 is the untouched Dastkhat outline.
MESS_LEVELS = {0: 0.0, 60: 1.0, 100: 1.6}
MESS_DEFAULT = 60
CLASS_STRENGTH = {'arabic': 1.0, 'latin': 0.65, 'digit': 0.50, 'mark': 0.40}
# narrow Latin letters lose their identity first (r reads as t, l as i...), so they take less
FRAGILE_LATIN = set('rtfijlnuhmIJTFLlvwy') | {'fi', 'fl'}
FRAGILE_SHARE = 0.65
# letters that carry diacritics/accents (they have anchors): their free rotation/lean/bounce is reduced, otherwise a
# mark far above the body is carried much further than the body itself and ends up beside the letter
ANCHORED_FREE_SHARE = 0.4

# ---- pen: a broad nib held at NIB_ANGLE gives the strokes thick and thin directions, like a qalam ----
NIB_ANGLE = 45.0                   # degrees
NIB_D = {'Thin': 4.5, 'Regular': 24.0, 'Black': 44.0}   # +- ink offset (units) per master, about 17% of its stroke

# ---- the knobs of the "bad handwriting" (values at strength 1.0, units of a 2048 em) ----
WARP_X, WARP_Y = 100.0, 88.0       # big smooth wobble
SHAKE = 0.35                       # share of the fine, shaky wobble relative to the big one
MICRO = 9.0                        # ink-edge ripple (smooth, so curves stay smooth: no kinks)
MICRO_LAMBDA = (170.0, 320.0)
ROT_MAX = 9.0                      # degrees, free glyphs
LEAN = 0.07                        # shared forward lean of free glyphs (the "same hand" feel)
SLANT_MAX = 0.14                   # extra random shear
SCALE_DEV = 0.13                   # +-size deviation
SHIFT_X, SHIFT_Y = 30.0, 60.0      # baseline bounce / drift
DOT_ROT = (12.0, 48.0)             # degrees (random sign)
DOT_SCALE_DEV = 0.40
DOT_DRIFT = 45.0
DOT_CORNER = 0.12                  # edge jitter of the (round) dots, share of dot size
DOT_MAX = 450                      # a contour smaller than this (both ways) is a dot
JOIN_TAPER = 170.0                 # width of the zone in which the warp fades to 0 at a joining edge
JOIN_TOL = 10.0

MARK_RANGES = [(0x0300, 0x036F), (0x0610, 0x061A), (0x064B, 0x065F), (0x0670, 0x0670), (0x06D6, 0x06ED), (0x08D3, 0x08FF)]
ARABIC_RANGES = [(0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)]
DIGIT_RANGES = [(0x30, 0x39), (0x660, 0x669), (0x6F0, 0x6F9), (0xFF10, 0xFF19)]


def in_ranges(cp, ranges):
    return any(a <= cp <= b for a, b in ranges)


def rng_for(name, salt=''):
    h = hashlib.md5((name + salt).encode()).digest()
    return random.Random(int.from_bytes(h[:8], 'big'))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Field:
    """Deterministic smooth 2D vector noise built from a few plane waves."""
    def __init__(self, r):
        def waves(n, lo, hi):
            return [(r.uniform(0, math.tau), r.uniform(lo, hi), r.uniform(0, math.tau)) for _ in range(n)]
        self.big = [waves(3, 550, 1300), waves(3, 550, 1300)]
        self.fine = [waves(2, 240, 420), waves(2, 240, 420)]
        self.ripple = [waves(2, *MICRO_LAMBDA), waves(2, *MICRO_LAMBDA)]

    @staticmethod
    def _sum(ws, x, y):
        return sum(math.sin(math.tau * (x * math.cos(th) + y * math.sin(th)) / lam + ph) for th, lam, ph in ws) / len(ws)

    def edge(self, x, y):
        return self._sum(self.ripple[0], x, y), self._sum(self.ripple[1], x, y)

    def __call__(self, x, y):
        return (self._sum(self.big[0], x, y) + SHAKE * self._sum(self.fine[0], x, y),
                self._sum(self.big[1], x, y) + SHAKE * self._sum(self.fine[1], x, y))


def glyph_class(name, cps, name2cp):
    """arabic | latin | digit | mark"""
    if not cps:
        base = name.split('.')[0]
        cp = name2cp.get(base)
        cps = [cp] if cp else []
    for cp in cps:
        if in_ranges(cp, MARK_RANGES):
            return 'mark'
    for cp in cps:
        if in_ranges(cp, DIGIT_RANGES):
            return 'digit'
    for cp in cps:
        if in_ranges(cp, ARABIC_RANGES):
            return 'arabic'
    if not cps:
        return 'arabic' if name.startswith(('uni06', 'uni07', 'uni08', 'uniFB', 'uniFC', 'uniFD', 'uniFE')) else 'latin'
    return 'latin'


def signed_area(c):
    pts = [(p.x, p.y) for p in c.points]
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return a / 2



# ---- integrity check: a distortion is only accepted if the letter still reads like the original ----
RENDER_SCALE = 0.18                # px per font unit for the check (1 px is about 5.5 units)
GAP_PX = 5                         # dots/strokes that were separate must stay >= ~2*GAP_PX px (about 44 units) apart
COARSE_SCALE_THIN = 0.09          # same resolution as a 192 px specimen: thin strokes must survive it
COARSE_THR = 0.55                 # strict coverage threshold for the coarse check: a stroke must stay solid, not hairline
COARSE_SCALE = 0.10               # a second, coarser check catches hairlines that only break at small sizes
DICE_MIN = {'latin': 0.78, 'digit': 0.80, 'arabic': 0.60, 'mark': 0.0}   # shape overlap with the clean letter (masks grown by DICE_GROW px)
DICE_GROW = 3                      # thin masters grow more: a 40-unit stroke shifted by 20 units has no overlap left
INK_RATIO = (0.82, 1.32)           # ink area vs the original: no pinched or bloated letters
ATTEMPTS = [(1.0, 1.0), (1.0, 0.6), (0.8, 0.5), (0.6, 0.3), (0.4, 0.15), (0.2, 0.0), (0.0, 0.0)]   # (warp share, dot share)
_STRUCT = ndimage.generate_binary_structure(2, 2)


def mask(glyph, font, scale=RENDER_SCALE, thr=0.40):
    pen = FreeTypePen(font)
    glyph.draw(pen)
    a = pen.array(transform=Scale(scale), contain=True)
    return a > thr


def n_components(m, grow=0):
    if grow:
        m = ndimage.binary_dilation(m, structure=_STRUCT, iterations=grow)
    return ndimage.label(m, structure=_STRUCT)[1]


def dice(a, b):
    """Overlap of two masks after aligning their centroids (the letter may drift, but must keep its shape)."""
    H, W = 2 * max(a.shape[0], b.shape[0]) + 40, 2 * max(a.shape[1], b.shape[1]) + 40
    def place(m):
        out = np.zeros((H, W), bool)
        cy, cx = ndimage.center_of_mass(m)
        oy, ox = int(round(H / 2 - cy)), int(round(W / 2 - cx))
        out[oy:oy + m.shape[0], ox:ox + m.shape[1]] = m
        return out
    pa, pb = place(a), place(b)
    return 2 * (pa & pb).sum() / max(1, pa.sum() + pb.sum())


def orig_stats(glyph, font, thin=False):
    m = mask(glyph, font)
    mc = mask(glyph, font, COARSE_SCALE_THIN if thin else COARSE_SCALE, COARSE_THR)
    return dict(n=n_components(m), nc=n_components(mc), gap=n_components(m, GAP_PX), area=int(m.sum()), mask=m)


def reads_like(glyph, font, st, cls, thin=False):
    """True if the distorted glyph is still the same letter: same parts, dots kept apart, same ink, same shape."""
    if st['area'] == 0:
        return True
    m = mask(glyph, font)
    if n_components(m) != st['n']:                 # a dot merged into the body or a stroke broke apart
        return False
    if n_components(mask(glyph, font, COARSE_SCALE_THIN if thin else COARSE_SCALE, COARSE_THR)) != st['nc']:   # hairline pinched: breaks at small sizes
        return False
    if n_components(m, GAP_PX) < st['gap']:        # things that were separate got too close
        return False
    if not INK_RATIO[0] <= m.sum() / st['area'] <= INK_RATIO[1]:
        return False
    g = DICE_GROW + (2 if thin else 0)
    grow = lambda x: ndimage.binary_dilation(x, structure=_STRUCT, iterations=g)
    return dice(grow(m), grow(st['mask'])) >= DICE_MIN[cls]


def distort(glyph, font, strength, cls, warp_m, dot_m, nib_d=0.0):
    """Apply the distortion once. `warp_m`/`dot_m` (0..1) scale the outline warp and the dot deformation."""
    name = glyph.name
    bounds = glyph.getBounds(font)
    adv = glyph.width
    mark = cls == 'mark' or adv == 0
    s = strength * CLASS_STRENGTH['mark' if mark else cls]
    if cls == 'latin' and name.split('.')[0] in FRAGILE_LATIN:
        s *= FRAGILE_SHARE
    sw, sd = s * warp_m, s * dot_m
    join_l = (not mark) and bounds.xMin <= JOIN_TOL
    join_r = (not mark) and bounds.xMax >= adv - JOIN_TOL
    free = (not mark) and not join_l and not join_r
    r = rng_for(name)
    field = Field(r)
    sf = sw * (ANCHORED_FREE_SHARE if glyph.anchors else 1.0)      # strength of the whole-glyph moves
    rot = math.radians(r.uniform(-ROT_MAX, ROT_MAX) * sf)
    slant = (LEAN + r.uniform(-SLANT_MAX, SLANT_MAX)) * sf
    sx, sy = 1 + r.uniform(-SCALE_DEV, SCALE_DEV) * sf, 1 + r.uniform(-SCALE_DEV, SCALE_DEV) * sf
    shx, shy = r.uniform(-SHIFT_X, SHIFT_X) * sf, r.uniform(-SHIFT_Y, SHIFT_Y) * sf
    cx, cy = adv / 2.0, 540.0

    def taper(x):
        w = 1.0
        if join_l:
            w = min(w, smooth((x - bounds.xMin) / JOIN_TAPER))
        if join_r:
            w = min(w, smooth((bounds.xMax - x) / JOIN_TAPER))
        return w

    def body(x, y):
        w = taper(x) * sw
        dx, dy = field(x, y)
        x2, y2 = x + dx * WARP_X * w, y + dy * WARP_Y * w
        if free:
            ux, uy = (x2 - cx) * sx, (y2 - cy) * sy
            ux += slant * uy
            c, sn = math.cos(rot), math.sin(rot)
            x2, y2 = cx + ux * c - uy * sn + shx, cy + ux * sn + uy * c + shy
        return x2, y2

    ref = max(glyph.contours, key=lambda c: abs(signed_area(c)))
    ref_sign = 1 if signed_area(ref) >= 0 else -1
    ink_right = signed_area(ref) < 0          # the ink lies on the right of the path (clockwise outer contours)
    nib_amount = nib_d * CLASS_STRENGTH['mark' if mark else cls] * warp_m * (FRAGILE_SHARE if (cls == 'latin' and name.split('.')[0] in FRAGILE_LATIN) else 1.0)
    nib_phi = math.radians(NIB_ANGLE)

    def nib_shift(pts, i):
        """Move a point along the outline normal by an amount that depends on the stroke direction."""
        q, r_ = pts[i - 1], pts[(i + 1) % len(pts)]
        tx, ty = r_[0] - q[0], r_[1] - q[1]
        L = math.hypot(tx, ty) or 1.0
        tx, ty = tx / L, ty / L
        d = -nib_amount * math.cos(2 * (math.atan2(ty, tx) - nib_phi)) * taper(pts[i][0])
        nx, ny = (-ty, tx) if ink_right else (ty, -tx)       # away from the ink
        return nx * d, ny * d

    for ci, c in enumerate(glyph.contours):
        b = c.getBounds(font)
        if b is None:
            continue
        w_, h_ = b.xMax - b.xMin, b.yMax - b.yMin
        cr = rng_for(name, f'c{ci}')
        positive = (signed_area(c) >= 0) == (ref_sign > 0) or len(glyph.contours) == 1
        is_dot = max(w_, h_) < DOT_MAX and positive and not mark and len(c.points) <= 16
        ang = math.radians(cr.uniform(*DOT_ROT) * cr.choice((-1, 1)) * sd)
        dsx, dsy = 1 + cr.uniform(-DOT_SCALE_DEV, DOT_SCALE_DEV) * sd, 1 + cr.uniform(-DOT_SCALE_DEV, DOT_SCALE_DEV) * sd
        ddx, ddy = cr.uniform(-DOT_DRIFT, DOT_DRIFT) * sd, cr.uniform(-DOT_DRIFT, DOT_DRIFT) * sd
        jit = [(cr.uniform(-1, 1), cr.uniform(-1, 1)) for _ in c.points]
        pcx, pcy = (b.xMin + b.xMax) / 2, (b.yMin + b.yMax) / 2
        size = max(w_, h_)
        orig_pts = [(p.x, p.y) for p in c.points]
        for i, p in enumerate(c.points):
            if is_dot:
                bx, by = body(pcx, pcy)
                ox, oy = bx - pcx, by - pcy
                ux, uy = (p.x - pcx) * dsx, (p.y - pcy) * dsy
                ca, sa = math.cos(ang), math.sin(ang)
                x = pcx + ox + ddx + ux * ca - uy * sa + jit[i][0] * DOT_CORNER * size * sd
                y = pcy + oy + ddy + ux * sa + uy * ca + jit[i][1] * DOT_CORNER * size * sd
            else:
                nx_, ny_ = nib_shift(orig_pts, i) if nib_amount else (0.0, 0.0)
                x, y = body(p.x + nx_, p.y + ny_)
                m = MICRO * taper(p.x) * sw
                ex, ey = field.edge(p.x, p.y)
                x += ex * m
                y += ey * m
            p.x, p.y = round(x), round(y)
    for a in glyph.anchors:     # anchors follow the letter, so diacritics stay attached to the moved base
        a.x, a.y = (round(v) for v in body(a.x, a.y))


def process_glyph(glyph, font, strength, cls, thin=False, nib_d=0.0):
    """Distort one glyph in place, backing off until it passes the integrity check. Returns the attempt used."""
    if not glyph.contours or strength == 0:
        return 0
    stats = orig_stats(glyph, font, thin)
    saved = [[(p.x, p.y) for p in c.points] for c in glyph.contours]
    saved_anchors = [(a.x, a.y) for a in glyph.anchors]
    for k, (wm, dm) in enumerate(ATTEMPTS):
        for c, pts in zip(glyph.contours, saved):
            for p, (x, y) in zip(c.points, pts):
                p.x, p.y = x, y
        for a, (x, y) in zip(glyph.anchors, saved_anchors):
            a.x, a.y = x, y
        if wm == 0 and dm == 0:
            return k
        distort(glyph, font, strength, cls, wm, dm, nib_d)
        if reads_like(glyph, font, stats, cls, thin):
            return k
    return len(ATTEMPTS)


def set_info(font, master_name, level):
    i = font.info
    i.familyName = 'Badkhat'
    i.styleName = master_name
    i.openTypeNamePreferredFamilyName = 'Badkhat'
    i.openTypeNamePreferredSubfamilyName = master_name
    i.openTypeNameDesigner = 'Saber Rastikerdar (Vazirmatn); Dastyar (Dastkhat); Badkhat Project Authors; Pesar-e Steve'
    i.openTypeNameDesignerURL = None
    i.openTypeNameManufacturer = 'Pesar-e Steve'
    i.openTypeNameManufacturerURL = None
    i.copyright = ('Copyright 2015 The Vazirmatn Project Authors (https://github.com/rastikerdar/vazirmatn). '
                   'Copyright 2026 The Dastkhat Project Authors (https://github.com/dastyar-io/dastkhat-font). '
                   'Copyright 2026 The Badkhat Project Authors (https://github.com/Mmd32/badkhat), published by Pesar-e Steve.')
    i.openTypeNameDescription = ('Badkhat (بدخط) is a deliberately messy, hand-scrawled Persian and Latin typeface with a '
                                 'MESS (messiness) axis, derived from Dastkhat, which is derived from Vazirmatn. '
                                 'Latin glyphs derive from Roboto (Apache License 2.0).')
    i.openTypeNameRecords = []
    i.openTypeNameVersion = None
    i.openTypeNameUniqueID = None
    i.postscriptFontName = None
    i.styleMapFamilyName = None
    i.styleMapStyleName = None


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.ufo'):
            import shutil
            shutil.rmtree(os.path.join(out, f))
    ds_src = DesignSpaceDocument.fromfile(os.path.join(src, 'Dastkhat', 'Dastkhat.designspace'))
    wght_src = next(a for a in ds_src.axes if a.tag == 'wght')

    doc = DesignSpaceDocument()
    wa = AxisDescriptor(name='Weight', tag='wght', minimum=100, default=400, maximum=900, map=list(wght_src.map))
    ma = AxisDescriptor(name='Messiness', tag='MESS', minimum=0, default=MESS_DEFAULT, maximum=100,
                        map=[(0, 0), (60, 60), (100, 100)])
    ma.labelNames = {'en': 'Messiness', 'fa': 'شلختگی'}
    doc.axes = [wa, ma]
    wloc = {'Thin': 100, 'Regular': 400, 'Black': 900}

    for wname, wshare in WEIGHT_MASTERS.items():
        base_path = os.path.join(src, 'DastkhatDots', f'DastkhatDots-{wname}.ufo')
        base = ufoLib2.Font.open(base_path)
        name2cp = {g.name: g.unicodes[0] for g in base if g.unicodes}
        classes = {g.name: glyph_class(g.name, list(g.unicodes), name2cp) for g in base}
        for level, lstrength in MESS_LEVELS.items():
            font = ufoLib2.Font.open(base_path)
            backoff = 0
            for g in font:
                if process_glyph(g, font, lstrength * wshare, classes[g.name], thin=(wname == 'Thin'), nib_d=NIB_D[wname] * lstrength) > 0:
                    backoff += 1
            print(f'  {wname} MESS {level}: {backoff} glyphs needed a gentler distortion to stay legible')
            style = f'{wname}-Mess{level}'
            set_info(font, style, level)
            font.features.text = font.features.text.replace('DastkhatDots', 'Badkhat').replace('Dastkhat', 'Badkhat')
            fn = f'Badkhat-{style}.ufo'
            font.save(os.path.join(out, fn), overwrite=True)
            sd = SourceDescriptor(filename=fn, name=style, familyName='Badkhat', styleName=style,
                                  location={'Weight': wloc[wname], 'Messiness': level})
            doc.addSource(sd)
        print('wrote', wname)
    doc.write(os.path.join(out, 'Badkhat.designspace'))


if __name__ == '__main__':
    main()
