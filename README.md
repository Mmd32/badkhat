# بدخط · Badkhat

![Badkhat](Demos/images/badkhat-github-cover.png)

![Badkhat preview](Demos/badkhat-preview.png)

> **نوشتن هنر است، چه بدخط چه خوش‌خط**
> *Writing is an art, whether the handwriting is bad or good.*

**بدخط**، ساخته‌ی [پسر استیو](LAUNCH.md)، یک فونت فارسی و لاتین با ظاهر «دست‌خطِ بد» است، با یک محور متغیر برای تنظیم میزان شلختگی. این فونت **نمایشی (Display)** است: برای عنوان، لوگو، دکمه، پوستر و متن‌های کوتاه در وب و اپ. برای متن‌های بلند، `MESS` را پایین بیاورید (۲۰ تا ۳۰) و اندازه را ۱۶ پیکسل یا بیشتر بگیرید؛ زیر ۱۴ پیکسل پیشنهاد نمی‌شود.

**Badkhat** (بدخط, "bad handwriting") is a deliberately messy, hand-scrawled Persian and Latin display typeface for the web and apps, with a **MESS** (messiness) axis from clean to wild. Made by Pesar-e Steve. Derived from [Dastkhat](https://github.com/dastyar-io/dastkhat-font), which is derived from [Vazirmatn](https://github.com/rastikerdar/vazirmatn). SIL OFL 1.1.

![نمونه‌ی حروف](Demos/images/badkhat-specimen.png)
![نمونه‌ی کاربرد](Demos/images/badkhat-mockups.png)

## محورها / Axes

| Axis | Range | Default | |
|---|---|---|---|
| `wght` | 100–900 | 400 | Thin … Black |
| `MESS` | 0–100 | 60 | 0 = clean Dastkhat outlines, 60 = Badkhat, 100 = wild |

```css
.title { font-family: 'Badkhat'; font-weight: 800; }                      /* MESS 60 */
.body  { font-family: 'Badkhat'; font-variation-settings: 'MESS' 20; }    /* neater, for longer text */
.wild  { font-family: 'Badkhat'; font-variation-settings: 'MESS' 100; }
```

## نصب سریع / Quick start

```html
<!-- self-hosted, or: https://cdn.jsdelivr.net/gh/Mmd32/badkhat@v1.000/Webfonts/badkhat.css (pin a tag) -->
<link rel="stylesheet" href="/Webfonts/badkhat.css">
<style>
  body   { font-family: var(--font-badkhat), system-ui, sans-serif; }
  .price { font-family: var(--font-badkhat-fanum); }   /* 0-9 shown as ۰-۹ */
</style>
<p dir="rtl" lang="fa">این متن خیلی بدخط است</p>
```

| Need | Use |
|---|---|
| Website / web app | `Webfonts/badkhat.css` + `Webfonts/fonts/*.woff2` |
| Design tool / desktop app | `fonts/Main/Badkhat/TTF/*.ttf` (9 weights, cut at MESS 60) |
| One file, all weights and messiness | `fonts/Main/Badkhat/Variable/Badkhat[MESS,wght].ttf` |

Web files: `Badkhat-Variable-core.woff2` (Persian + Basic Latin + punctuation, lighter) is loaded first; the full `Badkhat-Variable.woff2` only if a page uses other characters (`unicode-range` in `badkhat.css`).

Builds: **Main** (Persian + Latin), **FaNum** (Latin digits display as ۰-۹, for prices), **NoEn** (no Latin letters, pair with your own Latin font). Do not install static and variable files of one family together. Usual Persian rules apply: `dir="rtl"`, `lang="fa"`, no `letter-spacing` on Persian, `line-height` ≥ 1.8, ZWNJ in compounds.

## چطور ساخته شده / How it is made

`sources/make_badkhat.py` derives 9 UFO masters (3 weights × 3 MESS levels) from Dastkhat's round-dot cut (`DastkhatDots`), deterministically (seeded by glyph name):

- **a pen, not just noise:** a broad nib held at 45° gives the strokes thick and thin directions (strokes going one way swell, the other way thin), like a qalam; this is what makes it read as handwriting instead of a wobbly sans;
- **round, hand-dotted dots** that are rotated, stretched and slightly lumpy;

- smooth outline wobble, a faint shaky layer, rough ink edges;
- glyphs that do not connect (Latin, digits, isolated letters) get their own rotation, size, baseline bounce and a shared forward lean;
- **joining edges of cursive letters are pinned**, so Persian still connects;
- strength is set per class: Persian most, Latin less, digits least;
- every distortion goes through an **integrity check** (rendered and compared with the clean letter): same number of parts, dots kept apart, same ink area, same shape. A glyph that fails is backed off step by step until it passes.

The MESS masters are point-compatible, so the axis is a clean interpolation. Metrics, advance widths, kerning, anchors and all OpenType features are Dastkhat's.

## تست‌ها / Tests

```bash
pip install -r requirements.txt
git clone https://github.com/dastyar-io/dastkhat-font ../dastkhat-font
sh tests/run_all.sh ../dastkhat-font        # regenerates masters, builds, runs everything
```

- `test_sources.py`: all masters point-compatible, widths/unicodes unchanged, join edges pinned (≈330 edge points per master).
- `test_shaping.py` (also run on the light web file): 7096 shaping runs (all letter pairs, random words, diacritics, each with default, `liga`/`ss01`, `ss02` and `ss03` settings) shape **identically** to Dastkhat: same glyphs, same advances, and every diacritic stays attached to its (moved) letter (400+ attachments compared).
- `legibility.py`: every letter/digit is matched against the clean shapes; ≥ 95% (default range) must still be recognised; digits and Persian letters are 100% at the default.
- `test_fonts.py`: axes, STAT, named instances, names (incl. Persian), metrics, cmap, no Mac names/ltag.
- Also checked: OTS sanitizer passes on all 60 TTF/WOFF2 files; FontBakery universal profile (remaining warnings are inherited from Dastkhat, e.g. unreachable glyphs).

## محدودیت‌ها / Known limits

- **نقطه‌های چسبیده در تست رندر:** در وزن Black ممکن است یکی از نقطه‌های «ث» در تست رندر به نقطه‌ی کناری بچسبد؛ با چشم دیده می‌شود که نقطه‌ها جدا خوانده می‌شوند، ولی تست آن را ادغام ثبت می‌کند. *وضعیت آخرین اجرا (نسخه‌ی نقطه‌گرد): همه‌ی گروه‌ها در MESS=۶۰ و همه‌ی وزن‌ها ۱۰۰٪ هستند؛ این مورد دیگر دیده نشد، ولی تست آن را حفظ می‌کند.*
- **MESS=۱۰۰ فقط برای تیتر:** در انتهای «وحشی» محور، بعضی حروف در وزن‌های نازک ممکن است شکسته شوند (قبلاً ع، س، گ در Thin). برای متن پیشنهاد نمی‌شود. *آخرین اجرا: Persian و Thin در MESS=۱۰۰ ۱۰۰٪ شد؛ تنها مورد باقی‌مانده‌ی تست، حرف لاتین K در Black است (۹۶٪، یک حرف از ۲۶).*
- **شکل جایگزین (calt) ندارد:** هر حرف یک شکل ثابت دارد و حرف تکراری دقیقاً شبیه هم دیده می‌شود. ساختنش نیاز به گسترش lookupهای GSUB/GPOS دارد.
- **بازبینی دستی گلیف‌ها انجام نشده:** فونت با الگوریتم ساخته و با تست کنترل شده؛ طراح فونت هیچ گلیفی را دستی اصلاح نکرده است. یک بازبینی روی حدود ۱۰۰ حرف پرکاربرد بیشترین بهبود بعدی است.
- **CDN تست نشده:** آدرس jsDelivr را نتوانستم از محیط ساخت تست کنم. در محصول، تگ نسخه را در آدرس بگذارید (`@v1.000`) و قبل از استفاده یک بار باز کنید.

- Display font. Below 14 px or for long text keep MESS at 20-30 and size ≥ 16 px (checked by eye at 14/16/18 px).
- Dots may touch in the test render at heavy weights, and letters can break at MESS 100 in thin weights (see the notes above for the latest run).
- No contextual alternates (calt) yet, and no hand pass over the glyphs by a type designer.
- jsDelivr URL not tested from the build environment: pin a tag in production.
- Unhinted (like Dastkhat); it relies on grayscale/subpixel rendering. Vendor ID `BDKH` is unregistered.

## سایت و لانچ / Site and launch

`index.html` is the landing page (GitHub Pages workflow in `.github/workflows/pages.yml`), `Demos/` holds the full demo and the OG image, tags `v*` build and publish the release zip (`release.yml`). Launch plan and draft posts: [LAUNCH.md](LAUNCH.md).

## مجوز / License

[SIL Open Font License 1.1](OFL.txt): free to use, embed and modify, including commercially; not to be sold by itself. See [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt), [AUTHORS.txt](AUTHORS.txt), [FONTLOG.txt](FONTLOG.txt).
