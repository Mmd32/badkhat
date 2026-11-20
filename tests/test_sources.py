"""Source-level checks on the generated UFOs.
Usage: python3 test_sources.py <dastkhat-font/sources/ufo> <Badkhat UFO dir>
 1. all 9 masters are point-compatible with the clean Dastkhat master of their weight;
 2. advance widths, glyph set and unicodes are unchanged;
 3. the joining edges of cursive letters are pinned (points within 3 units of the edge did not move);
 4. no coordinate leaves a sane box (no exploded points).
"""
import sys, os
import ufoLib2

SRC, OUT = sys.argv[1], sys.argv[2]
errors = []
for w in ('Thin', 'Regular', 'Black'):
    clean = ufoLib2.Font.open(os.path.join(SRC, 'DastkhatDots', f'DastkhatDots-{w}.ufo'))
    for level in (0, 60, 100):
        f = ufoLib2.Font.open(os.path.join(OUT, f'Badkhat-{w}-Mess{level}.ufo'))
        tag = f'{w}/MESS {level}'
        if set(f.keys()) != set(clean.keys()):
            errors.append(f'{tag}: glyph set differs')
        joins = moved = 0
        for g in clean:
            n = f[g.name]
            if n.width != g.width or n.unicodes != g.unicodes:
                errors.append(f'{tag}: {g.name} width/unicode changed')
            if [len(c.points) for c in g.contours] != [len(c.points) for c in n.contours]:
                errors.append(f'{tag}: {g.name} not point-compatible')
                continue
            if [a.name for a in g.anchors] != [a.name for a in n.anchors]:
                errors.append(f'{tag}: {g.name} anchors differ')
            if not g.contours:
                continue
            b = g.getBounds(clean)
            arabic = bool(g.unicodes) and any(a <= g.unicodes[0] <= z for a, z in ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)))
            for c0, c1 in zip(g.contours, n.contours):
                cb = c0.getBounds(clean)
                if cb and max(cb.xMax - cb.xMin, cb.yMax - cb.yMin) < 450:
                    continue                    # dots are free by design
                for p0, p1 in zip(c0.points, c1.points):
                    if abs(p1.x) > 6000 or abs(p1.y) > 6000:
                        errors.append(f'{tag}: {g.name} exploded point')
                    if arabic and g.width:
                        for edge, on in ((b.xMin, b.xMin <= 10), (b.xMax, b.xMax >= g.width - 10)):
                            if on and abs(p0.x - edge) <= 3 and g.width > 0:
                                joins += 1
                                if abs(p1.x - p0.x) > 3 or abs(p1.y - p0.y) > 3:
                                    moved += 1
                                    errors.append(f'{tag}: {g.name} join edge moved ({p0.x},{p0.y})->({p1.x},{p1.y})')
        print(f'{tag}: {joins} join-edge points checked, {moved} moved')
print('ERRORS' if errors else 'OK')
for e in errors[:20]:
    print(' ', e)
sys.exit(1 if errors else 0)
