"""Shaping + joining regression test.

Badkhat must shape exactly like Dastkhat: same glyph sequence (same joins, ligatures, positional forms), same advance
widths (so spacing and kerning are unchanged); marks must stay attached to their (moved) letters.
Usage: python3 test_shaping.py <Dastkhat[wght].ttf> <Badkhat[wght].ttf>
"""
import sys, itertools, random
import uharfbuzz as hb

ORIG, NEW = sys.argv[1], sys.argv[2]
ATTACH_TOL = 220        # units: a diacritic must sit on its letter about where it sits in Dastkhat (letters moved, marks follow)


def load(path):
    if path.endswith('.woff2'):          # the web core file: unpack to a temp ttf for HarfBuzz
        import tempfile
        from fontTools.ttLib import TTFont
        tmp = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False)
        f = TTFont(path); f.flavor = None; f.save(tmp.name); path = tmp.name
    blob = hb.Blob.from_file_path(path)
    face = hb.Face(blob)
    return hb.Font(face), face


def shape(font, text, features=None, rtl=False):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    out, pen = [], 0
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        ext = font.get_glyph_extents(i.codepoint)
        box = None if ext is None or ext.width == 0 else (pen + p.x_offset + ext.x_bearing, p.y_offset + ext.y_bearing - 0,
                                                          pen + p.x_offset + ext.x_bearing + ext.width, p.y_offset + ext.y_bearing + ext.height)
        out.append((font.glyph_to_string(i.codepoint), p.x_advance, p.x_offset, p.y_offset, box, i.cluster))
        pen += p.x_advance
    return out


def attachment(shaped):
    """Where each zero-width mark sits relative to the box of the base letter of its cluster: (dx of centres, dy of tops)."""
    res = []
    for name, adv, _, _, box, cl in shaped:
        if adv != 0 or not box:
            continue
        bases = [g[4] for g in shaped if g[5] == cl and g[1] != 0 and g[4]]
        if bases:
            base = bases[0]
            res.append(((box[0] + box[2]) / 2 - (base[0] + base[2]) / 2, box[1] - base[1]))
    return res


PERSIAN = ('بدخط پژوهش گچ چای نیشابور سلام دنیا خوش آمدید این یک متن آزمایشی است ۱۲۳۴۵۶۷۸۹۰ '
           'بِسمِ اللهِ الرَّحمنِ الرَّحيم مُحَمَّد لا إله إلا الله ﷲ می‌خواهم کتاب‌ها دانشگاه تهران، اصفهان؛ شیراز؟ '
           'ظهر عصر غروب ضحی قرآن نستعلیق آذربایجان ژاله پرویز چگونه گفتگو')
LATIN = 'The quick brown fox jumps over the lazy dog. fi fl ffi 0123456789 Badkhat HAMBURGEFONTS & @ #'
LETTERS = 'ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی'


def corpus():
    yield from PERSIAN.split()
    yield from LATIN.split()
    for a, b in itertools.product(LETTERS, repeat=2):
        yield a + b
    r = random.Random(7)
    for _ in range(600):
        yield ''.join(r.choice(LETTERS) for _ in range(r.randint(3, 7)))
    for m in 'ًٌٍَُِّْ':
        for a in LETTERS[::3]:
            yield a + m + 'ب'
    yield PERSIAN
    yield LATIN


def main():
    fo, _ = load(ORIG)
    fn, _ = load(NEW)
    bad = 0
    n = 0
    marks_checked = 0
    for feats in ({}, {'liga': True, 'calt': True, 'ss01': True}, {'ss02': True}, {'ss03': True}):
        for t in corpus():
            n += 1
            a, b = shape(fo, t, feats), shape(fn, t, feats)
            if [x[0] for x in a] != [x[0] for x in b] or [x[1] for x in a] != [x[1] for x in b]:
                bad += 1
                if bad <= 8:
                    print('MISMATCH', repr(t), feats, [x[0] for x in a], [x[0] for x in b])
                continue
            pa, pb = attachment(a), attachment(b)
            marks_checked += len(pa)
            for x, y in zip(pa, pb):
                if abs(x[0] - y[0]) > ATTACH_TOL or abs(x[1] - y[1]) > ATTACH_TOL:
                    bad += 1
                    if bad <= 8:
                        print('MARK DETACHED', repr(t), x, y)
                    break
    print(f'{n} strings shaped, {marks_checked} diacritic attachments compared, {bad} problems')
    if marks_checked < 200:
        print('too few diacritics were compared: the test is not doing its job')
        bad += 1
    sys.exit(1 if bad else 0)


main()
