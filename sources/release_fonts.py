"""Produce the Badkhat release set: Main / FaNum / NoEn  x  (variable + 9 statics)  as TTF + WOFF2.
Variable fonts keep both axes (wght, MESS); the statics are cut at MESS 60, the default look.
Usage: python3 -I release_fonts.py <out_dir> <compiled_variable_font.ttf>
"""
import sys, os
from fontTools.ttLib import TTFont, newTable, woff2
from fontTools.ttLib.tables import ttProgram
from fontTools.varLib import instancer
from fontTools import subset
from fontTools.otlLib.builder import buildStatTable

OUT, VF = sys.argv[1], sys.argv[2]
VERSION, VSTR, VENDOR = 1.000, '1.000', 'BDKH'
WEIGHTS = [(100, 'Thin'), (200, 'ExtraLight'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'),
           (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Black')]
FA_NAME = 'بدخط'
COPYRIGHT = ('Copyright 2015 The Vazirmatn Project Authors (https://github.com/rastikerdar/vazirmatn). '
             'Copyright 2026 The Dastkhat Project Authors (https://github.com/dastyar-io/dastkhat-font). '
             'Copyright 2026 The Badkhat Project Authors (https://github.com/Mmd32/badkhat), published by Pesar-e Steve.')
DESC = ('Badkhat (بدخط, "bad handwriting") is a deliberately messy, hand-scrawled Persian and Latin typeface for '
        'the web and apps. It is derived from Dastkhat, which is derived from Vazirmatn. '
        'Latin glyphs derive from Roboto (Apache License 2.0).')
LICENSE = ('This Font Software is licensed under the SIL Open Font License, Version 1.1. '
           'This license is available with a FAQ at: https://openfontlicense.org')
URL = 'https://github.com/Mmd32/badkhat'
FA = 0x429     # Persian (Iran) language ID for Windows name records


def nospace(s):
    return s.replace(' ', '')


def set_names(font, fam, fa_fam, style='Regular', variable=False):
    ribbi = style in ('Regular', 'Bold')
    ps = f'{nospace(fam)}-{style}'
    recs = {
        0: COPYRIGHT, 1: fam if ribbi else f'{fam} {style}', 2: style if ribbi else 'Regular',
        3: f'{VSTR};{VENDOR};{ps}', 4: f'{fam} {style}', 5: f'Version {VSTR}', 6: ps,
        8: 'Pesar-e Steve', 9: 'Saber Rastikerdar (Vazirmatn); Dastyar (Dastkhat); Badkhat Project Authors; Pesar-e Steve',
        10: DESC, 11: URL, 13: LICENSE, 14: 'https://openfontlicense.org', 16: fam, 17: style,
    }
    fa = {1: fa_fam if ribbi else f'{fa_fam} {style}', 4: f'{fa_fam} {style}', 16: fa_fam}
    if variable:
        recs.update({1: fam, 2: 'Regular', 4: f'{fam} Regular', 6: f'{nospace(fam)}-Regular',
                     3: f'{VSTR};{VENDOR};{nospace(fam)}-Regular', 25: nospace(fam)})
        fa.update({1: fa_fam, 4: f'{fa_fam} Regular'})
        recs.pop(16); recs.pop(17); fa.pop(16)
    if ribbi:
        recs.pop(16, None); recs.pop(17, None); fa.pop(16, None)
    name = font['name']
    name.names = [n for n in name.names if n.nameID >= 256 and n.platformID == 3]      # Windows names only
    for nid, val in recs.items():
        name.setName(val, nid, 3, 1, 0x409)
    for nid, val in fa.items():
        name.setName(val, nid, 3, 1, FA)
    if 'ltag' in font:
        del font['ltag']
    head, os2, hhea = font['head'], font['OS/2'], font['hhea']
    os2.usWinAscent = max(os2.usWinAscent, head.yMax + 150)       # no clipping on Windows, outlines are wobblier than Dastkhat's
    os2.usWinDescent = max(os2.usWinDescent, -head.yMin + 150)
    font['head'].fontRevision = VERSION
    font['OS/2'].achVendID = VENDOR
    font['OS/2'].fsSelection |= 1 << 7                       # USE_TYPO_METRICS
    prep = newTable('prep'); prep.program = ttProgram.Program()   # unhinted: smart dropout control
    prep.program.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D]))
    font['prep'] = prep


def make_fanum(font):
    """Latin digits 0-9 display as Persian digits (prices, tables); underlying data stays Latin."""
    for t in font['cmap'].tables:
        if t.isUnicode():
            for i in range(10):
                if 0x06F0 + i in t.cmap:
                    t.cmap[0x30 + i] = t.cmap[0x06F0 + i]
    return font


LATIN_LETTERS = (set(range(0x41, 0x5B)) | set(range(0x61, 0x7B)) | set(range(0xC0, 0x250)) - {0xD7, 0xF7}
                 | set(range(0x1E00, 0x1F00)) | {0xAA, 0xBA, 0xDF})


def make_noen(font):
    keep = [u for u in font.getBestCmap() if u not in LATIN_LETTERS]
    opts = subset.Options(layout_features=['*'], name_IDs=['*'], name_languages=['*'], glyph_names=True,
                          notdef_outline=True, recalc_bounds=True, legacy_kern=True, hinting=True,
                          layout_scripts=['*'], drop_tables=[])
    opts.drop_tables = [t for t in opts.drop_tables if t not in ('STAT', 'avar')]
    s = subset.Subsetter(opts)
    s.populate(unicodes=keep)
    s.subset(font)
    return font


MESS_STOPS = [(0, 'Clean'), (60, 'Normal'), (100, 'Wild')]


# characters most pages need: Basic Latin + Latin-1, the Arabic-script blocks, punctuation, currency signs
CORE_RANGES = [(0x20, 0x7E), (0xA0, 0xFF), (0x600, 0x6FF), (0x750, 0x77F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF),
               (0x200C, 0x200F), (0x2010, 0x2027), (0x20AC, 0x20AC), (0xE000, 0xE002)]
CORE_UNICODE_RANGE = ('U+0020-007E,U+00A0-00FF,U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,'
                      'U+200C-200F,U+2010-2027,U+20AC,U+E000-E002')


def make_core(font):
    """A lighter web file with the same glyph names and features, for the characters most pages use."""
    cmap = font.getBestCmap()
    keep = [u for a, b in CORE_RANGES for u in range(a, b + 1) if u in cmap]
    opts = subset.Options(layout_features=['*'], name_IDs=['*'], name_languages=['*'], glyph_names=True,
                          notdef_outline=True, recalc_bounds=True, legacy_kern=True, hinting=True,
                          layout_scripts=['*'], drop_tables=[])
    opts.drop_tables = [t for t in opts.drop_tables if t not in ('STAT', 'avar')]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=keep)
    sub.subset(font)
    return font


def add_stat(vf):
    buildStatTable(vf, [
        dict(tag='wght', name='Weight', values=[
            dict(value=w, name=st, **({'flags': 2, 'linkedValue': 700} if w == 400 else {})) for w, st in WEIGHTS]),
        dict(tag='MESS', name='Messiness', values=[
            dict(value=v, name=n, **({'flags': 2} if v == 60 else {})) for v, n in MESS_STOPS]),
    ])


def strip_mac_names(font):
    """STAT/fvar builders add Macintosh names (and an ltag table); the web needs only the Windows records."""
    font['name'].names = [n for n in font['name'].names if n.platformID == 3]
    if 'ltag' in font:
        del font['ltag']


def add_instances(vf):
    """Named instances shown in design tools: the 9 weights at the default messiness, plus Clean and Wild."""
    from fontTools.ttLib.tables._f_v_a_r import NamedInstance
    fvar, name = vf['fvar'], vf['name']
    fvar.instances = []
    for w, st in WEIGHTS + [(400, 'Clean'), (400, 'Wild')]:
        inst = NamedInstance()
        inst.coordinates = {'wght': w, 'MESS': {'Clean': 0, 'Wild': 100}.get(st, 60)}
        inst.subfamilyNameID = name.addName(st, platforms=((3, 1, 0x409),), minNameID=256)     # Windows names only: no Mac names, no ltag
        fvar.instances.append(inst)


def finish_static(inst, fam, fa_fam, w, st):
    set_names(inst, fam, fa_fam, st)
    os2 = inst['OS/2']
    os2.usWeightClass = w
    sel = os2.fsSelection & ~0b1100001
    sel |= 0x20 if st == 'Bold' else 0x40
    os2.fsSelection = sel
    inst['head'].macStyle = 1 if st == 'Bold' else 0
    if 'STAT' in inst:
        del inst['STAT']
    strip_mac_names(inst)


def main():
    for suffix, fn in (('', None), (' FaNum', make_fanum), (' NoEn', make_noen)):
        fam, fa_fam = 'Badkhat' + suffix, FA_NAME + suffix
        vf = TTFont(VF)
        if fn:
            fn(vf)
        set_names(vf, fam, fa_fam, variable=True)
        if 'STAT' in vf:
            del vf['STAT']
        add_stat(vf)
        add_instances(vf)
        strip_mac_names(vf)
        sub = {'': 'Main', ' FaNum': 'FaNum', ' NoEn': 'NoEn'}[suffix]
        group = os.path.join(OUT, sub, nospace(fam))
        for d in ('Variable', 'TTF', 'Webfonts'):
            os.makedirs(os.path.join(group, d), exist_ok=True)
        vpath = os.path.join(group, 'Variable', f'{nospace(fam)}[MESS,wght].ttf')
        vf.save(vpath)
        woff2.compress(vpath, os.path.join(group, 'Webfonts', f'{nospace(fam)}-Variable.woff2'))
        if sub != 'NoEn':                    # NoEn is already small
            core = make_core(TTFont(vpath))
            cpath = os.path.join(group, 'Variable', f'{nospace(fam)}-core[MESS,wght].ttf')
            core.save(cpath)
            woff2.compress(cpath, os.path.join(group, 'Webfonts', f'{nospace(fam)}-Variable-core.woff2'))
            os.remove(cpath)
        for w, st in WEIGHTS:
            inst = instancer.instantiateVariableFont(TTFont(vpath), {'wght': w, 'MESS': 60}, inplace=False)
            finish_static(inst, fam, fa_fam, w, st)
            p = os.path.join(group, 'TTF', f'{nospace(fam)}-{st}.ttf')
            inst.save(p)
            woff2.compress(p, os.path.join(group, 'Webfonts', f'{nospace(fam)}-{st}.woff2'))
        print('built', fam)


if __name__ == '__main__':
    main()
