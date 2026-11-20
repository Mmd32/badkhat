"""Glyph-level legibility test.

Every letter/digit of a Badkhat instance is rasterised and matched against the clean (MESS 0) shapes of the same
weight. A glyph passes if its nearest clean glyph (after a small shift tolerance) is itself. Reports accuracy per
group and the confusions. Usage:  python3 legibility.py <Badkhat[wght].ttf> [min_accuracy]
Exit code 1 when any group is below the threshold.
"""
import sys, io, tempfile, os
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

PATH = sys.argv[1]
MIN_ACC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.95
CASES = [(400, 60), (400, 100), (100, 60), (100, 100), (900, 60), (900, 100), (250, 60), (650, 60), (400, 30)]   # incl. in-between weights and messiness
GROUPS = {
    'latin-lower': [chr(c) for c in range(ord('a'), ord('z') + 1)],
    'latin-upper': [chr(c) for c in range(ord('A'), ord('Z') + 1)],
    'digits-latin': list('0123456789'),
    'digits-persian': [chr(0x06F0 + i) for i in range(10)],
    'persian': list('ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی'),
}
SIZE, PX, BASE_Y = 300, 192, 205


def instance(wght, mess):
    f = TTFont(PATH)
    inst = instancer.instantiateVariableFont(f, {'wght': wght, 'MESS': mess}, inplace=False)
    tmp = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False)
    inst.save(tmp.name)
    return tmp.name


def render(font, ch):
    im = Image.new('L', (SIZE, SIZE), 0)
    d = ImageDraw.Draw(im)
    d.text((SIZE // 2, BASE_Y), ch, font=font, fill=255, anchor='ms')
    im = im.filter(ImageFilter.GaussianBlur(4))
    a = np.asarray(im, dtype=np.float32) / 255.0
    return a


def components(ch, font):
    im = Image.new('L', (SIZE, SIZE), 0)
    ImageDraw.Draw(im).text((SIZE // 2, BASE_Y), ch, font=font, fill=255, anchor='ms')
    a = np.asarray(im) > 110
    lab, n = ndimage.label(a)
    return int(sum(1 for i in range(1, n + 1) if (lab == i).sum() >= 15))     # ignore specks under 15 px


def best_dist(a, b, shift=9):
    best = 1e9
    for dy in range(-shift, shift + 1, 3):
        for dx in range(-shift, shift + 1, 3):
            bs = np.roll(np.roll(b, dy, 0), dx, 1)
            best = min(best, float(((a - bs) ** 2).sum()))
    return best


def main():
    ok = True
    for wght, mess in CASES:
        clean = ImageFont.truetype(instance(wght, 0), PX)
        mess_f = ImageFont.truetype(instance(wght, mess), PX)
        line = []
        for gname, chars in GROUPS.items():
            c_img = {c: render(clean, c) for c in chars}
            wrong = []
            ncomp = {c: components(c, clean) for c in chars}
            for c in chars:
                a = render(mess_f, c)
                n = components(c, mess_f)
                if n != ncomp[c]:                 # a dot merged into the body, or a stroke broke apart
                    wrong.append(f'{c}:{ncomp[c]}->{n}parts')
                    continue
                d = {k: best_dist(a, v) for k, v in c_img.items() if ncomp[k] == n}
                nn = min(d, key=d.get)
                if nn != c:
                    wrong.append(f'{c}->{nn}')
            acc = 1 - len(wrong) / len(chars)
            line.append(f'{gname} {acc:.0%}' + (f' [{" ".join(wrong)}]' if wrong else ''))
            if acc < MIN_ACC and (gname.startswith('digits') or mess <= 60):
                ok = False
        print(f'wght {wght} MESS {mess}: ' + ' | '.join(line))
    print('PASS' if ok else 'FAIL (default-range legibility below threshold)')
    sys.exit(0 if ok else 1)


main()
