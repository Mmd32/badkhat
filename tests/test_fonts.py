"""Release-file checks. Usage: python3 test_fonts.py <release_dir> <Dastkhat[wght].ttf>"""
import sys, os, glob
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

REL, ORIG = sys.argv[1], sys.argv[2]
errors = []
o = TTFont(ORIG)
ocmap = o.getBestCmap()


def check(cond, msg):
    if not cond:
        errors.append(msg)


for fam, sub in (('Badkhat', 'Main'), ('BadkhatFaNum', 'FaNum'), ('BadkhatNoEn', 'NoEn')):
    g = os.path.join(REL, sub, fam)
    vf = TTFont(os.path.join(g, 'Variable', f'{fam}[MESS,wght].ttf'))
    cm = vf.getBestCmap()
    check([a.axisTag for a in vf['fvar'].axes] == ['wght', 'MESS'], f'{fam}: axes')
    check(len(vf['fvar'].instances) == 11, f'{fam}: named instances')
    check('STAT' in vf and 'avar' in vf and 'gvar' in vf, f'{fam}: STAT/avar/gvar')
    check('ltag' not in vf and not any(n.platformID == 1 for n in vf['name'].names), f'{fam}: Mac names / ltag')
    check(vf['name'].getName(1, 3, 1, 0x429) is not None, f'{fam}: Persian family name missing')
    check(vf['name'].getDebugName(1).startswith('Badkhat'), f'{fam}: family name')
    check(vf['OS/2'].fsType == 0, f'{fam}: fsType (embedding) must be installable/0')
    check(vf['OS/2'].usWinAscent >= vf['head'].yMax and vf['OS/2'].usWinDescent >= -vf['head'].yMin, f'{fam}: win metrics clip')
    check(vf['OS/2'].fsSelection & 128, f'{fam}: USE_TYPO_METRICS')
    check(vf['hhea'].ascent == o['hhea'].ascent and vf['hhea'].descent == o['hhea'].descent and vf['head'].unitsPerEm == 2048, f'{fam}: vertical metrics changed')
    if sub == 'Main':
        check(cm == ocmap, f'{fam}: cmap differs from Dastkhat')
        check(all(vf['hmtx'][n][0] == o['hmtx'][n][0] for n in o.getGlyphOrder()), f'{fam}: advance widths differ')
    if sub == 'FaNum':
        check(cm[0x31] == ocmap[0x06F1], f'{fam}: digits not mapped to Persian')
    if sub == 'NoEn':
        check(0x41 not in cm and 0x0628 in cm, f'{fam}: Latin letters should be gone, Persian kept')
    # extremes of the design space must keep sane bounds (no exploded outlines)
    for w, m in ((100, 0), (100, 100), (900, 0), (900, 100)):
        inst = instancer.instantiateVariableFont(TTFont(os.path.join(g, 'Variable', f'{fam}[MESS,wght].ttf')), {'wght': w, 'MESS': m}, inplace=False)
        check(inst['head'].yMax <= inst['OS/2'].usWinAscent and -inst['head'].yMin <= inst['OS/2'].usWinDescent, f'{fam} wght{w} MESS{m}: outlines exceed win metrics')
    ttfs = glob.glob(os.path.join(g, 'TTF', '*.ttf'))
    check(len(ttfs) == 9, f'{fam}: expected 9 statics, got {len(ttfs)}')
    for p in ttfs:
        f = TTFont(p)
        check('fvar' not in f, f'{p}: static has fvar')
        check(f['OS/2'].usWeightClass in range(100, 901, 100), f'{p}: weight class')
print('ERRORS' if errors else 'OK')
for e in errors:
    print(' ', e)
sys.exit(1 if errors else 0)
