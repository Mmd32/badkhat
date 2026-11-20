"""Write Webfonts/badkhat.css. Usage: python3 -I gen_css.py <Webfonts dir>"""
import sys, os
OUT = sys.argv[1]
VER = '1.000'
RANGE = ('U+0020-007E,U+00A0-00FF,U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,'
         'U+200C-200F,U+2010-2027,U+20AC,U+E000-E002')
W = [(100, 'Thin'), (200, 'ExtraLight'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'),
     (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Black')]
o = f'''/*!
 * Badkhat v{VER} (بدخط) - a deliberately messy, hand-scrawled Persian/Latin typeface with a MESS axis.
 * SIL Open Font License 1.1, see OFL.txt. Derived from Dastkhat, which is derived from Vazirmatn by Saber Rastikerdar.
 *
 * Variable families (recommended): 'Badkhat', 'Badkhat FaNum', 'Badkhat NoEn'   axes: wght 100-900, MESS 0-100 (default 60)
 *   font-variation-settings: 'MESS' 30;   (0 = clean, 60 = default, 100 = wild)
 * Static families: same names + ' Static' (cut at MESS 60)
 * 'Badkhat' and 'Badkhat FaNum' load a lighter core file for Persian + Basic Latin + punctuation, and the full file
 * only when a page uses other characters (unicode-range). Bump the ?v= on every URL on each release.
 */
'''
for fam in ('Badkhat', 'Badkhat FaNum', 'Badkhat NoEn'):
    f = fam.replace(' ', '')
    o += f"\n/* ---------- {fam} ---------- */\n"
    o += (f"@font-face {{\n  font-family: '{fam}';\n  src: url('fonts/{f}-Variable.woff2?v={VER}') format('woff2-variations'),\n"
          f"       url('fonts/{f}-Variable.woff2?v={VER}') format('woff2');\n  font-weight: 100 900; font-style: normal; font-display: swap;\n}}\n")
    if fam != 'Badkhat NoEn':      # declared last, so it wins for the characters in its range
        o += (f"@font-face {{\n  font-family: '{fam}';\n  src: url('fonts/{f}-Variable-core.woff2?v={VER}') format('woff2-variations'),\n"
              f"       url('fonts/{f}-Variable-core.woff2?v={VER}') format('woff2');\n  font-weight: 100 900; font-style: normal; font-display: swap;\n"
              f"  unicode-range: {RANGE};\n}}\n")
    for w, s in W:
        o += (f"@font-face {{ font-family: '{fam} Static'; src: url('fonts/{f}-{s}.woff2?v={VER}') format('woff2'); "
              f"font-weight: {w}; font-style: normal; font-display: swap; }}\n")
o += '''
:root {
  --font-badkhat: 'Badkhat', system-ui, sans-serif;
  --font-badkhat-fanum: 'Badkhat FaNum', 'Badkhat', system-ui, sans-serif;
  --font-badkhat-noen: 'Badkhat NoEn', system-ui, sans-serif;
}

/* messiness presets (variable families only) */
.badkhat-clean { font-variation-settings: 'MESS' 0; }
.badkhat-soft  { font-variation-settings: 'MESS' 30; }
.badkhat-wild  { font-variation-settings: 'MESS' 100; }
'''
open(os.path.join(OUT, 'badkhat.css'), 'w', encoding='utf-8').write(o)
