# Research: building a white skin for Poweramp v3 on Android e-ink

This document records the research behind the **White Ink** skin: Poweramp's skin mechanism,
the map of attributes to touch, the white skins that already exist, design principles for
e-ink screens, and distribution constraints.

Sources: the official readme + sample + reference resources in
<https://github.com/maxmpz/powerampapi> (build 1039), Onyx's e-ink guide, Android
accessibility documentation, and Google Play listings.

---

## 1. How a Poweramp v3 skin works

Poweramp has no Substratum-style "theme engine". A skin is **a normal Android APK** containing:

1. `<meta-data android:name="com.maxmpz.PowerampSkins" android:resource="@xml/skins"/>`
   in `AndroidManifest.xml`;
2. `res/xml/skins.xml` declaring the skin list (`name`, `author`, `description`, `style`,
   `lightMode`/`darkMode`) and the **options**;
3. an `Activity` (optional, but recommended) to apply the skin / open skin settings;
4. one or more **theme styles** plus accompanying drawable/dimen/font resources.

Poweramp **does not use the skin's layouts**. It only loads resources and applies styles to
its single activity. The only exception is a few `merge_*` layouts injected at predefined
places. So a skin can change: colors, text, dimens, drawables, button shapes, display
order/type within style limits — but **cannot change the screen structure**.

Theme application order (per the comment in `default-styles.xml`, lines 36-52):

```
BasePoweruiStyles → TopPoweruiStyles
  → global Option* styles (if forceGlobalOptions=false)
    → skin theme (Base_ActivityTheme_Default + White/Black + …)
      → global Option* styles (if forceGlobalOptions=true)
        → skin options (skins.xml, applied in declaration order)
          → skin globalOption styles
```

Practical consequences:

* every skin style **must** have `parent="com.maxmpz.audioplayer:style/…"`, and every
  Poweramp attribute must be written `com.maxmpz.audioplayer:attr`;
* do not copy values instead of deriving them — if Poweramp changes the base style, the skin
  breaks silently;
* options are applied **sequentially**, so an option declared later overrides an earlier one
  (used to build "layout", "album art background", … presets).

Option types (`skins.xml`): `option` (switch), `radio`, `popup`, `multiSwitch`, `seekbar`,
`seekbarOptions`, `category`, `page` (hierarchical), `msg`, `globalOption`. `targetBuild` on
the root tag tells Poweramp which build the skin was written for; without it, Poweramp applies
an extra compatibility layer for old skins (<948).

---

## 2. Important attribute map (verified against build 1039 reference resources)

| Purpose | Attribute / style | Default value (Light) | Source |
|---|---|---|---|
| **Whole-app background** (main + list) | `colorAABgColor` | `#fff` | `default-styles.xml:183`, `attrs-colors.xml:39` |
| Panels, buttons, dialogs | `colorBgPrimary` | `#fff` | `default-styles.xml:144` |
| Blurred background behind the UI | `listMilkMode` in `TopListWidget` | `mainAA\|list\|lyrics` | `styles-top.xml:127` |
| Primary / secondary / tertiary text | `android:textColorPrimary/Secondary/Tertiary` | `#000` / `#444` / `#656565` | `default-styles.xml:133-136` |
| Meta, track number | `colorTrackMeta`, `colorTrackNum` | `#999` | `:243-244` |
| Rules | `colorSeparator`, `colorSeparatorLight` | `#888888`, `#bbb` | `:245-246` |
| Navbar | `colorBgNavbar`, `colorNavbarIcons`, `colorBgTransparentNavbar` | `#fff`, `#f333`, `#7fff` | `:250-252` |
| Elevation | `*_elevation`, `modal_translationZ` | 1.25–16dp | `default-styles.xml:603-624` |
| Corner radius | `corners_*` | popup 24dp, medium 28dp, navbar 22dp, `aa_tracks` 18dp, `nav_button` 100dp | `:626-652` |
| Track title text | `ItemTrackTitle_Text` (16.5dp, bold) × `ItemTrackTitle_scale` (0.9) | 16.5dp | `styles-item-track.xml:748-751`, `default-styles.xml:769` |
| Row height | `itemSize` (2 lines) / `itemSize1SmallNoAA` (1 line) | 96dp / 43.64sp | `styles-top.xml:174,181` |
| Seek bar | `waveseek_bar`, `waveseek_elapsedbar` (drawable) | `@drawable/bar`, `@drawable/elapsedbar` | `default-styles.xml:346-347` |

Three things worth remembering:

1. **`colorAABgColor` is the real background.** `android:windowBackground` is `@null`; the
   background color is painted by the full-screen "Milk" widget, and `TopMilk.aaBgColor`
   points to `colorAABgColor`.
2. **To fully disable the blurred album-art background, `listMilkMode=none` is the only way.**
   The `aaBlur*` attrs are overridden by user preference, so a skin cannot force them off.
   The official sample does exactly this (`sample_skin_styles.xml`, section "No AA blur
   option").
3. **Increasing text size** has two routes: (a) `textSizeMultiplierPref` pointing to the id
   of a `<seekbar>` — the route the sample uses; (b) re-derive the `*_Text` styles with a
   larger `textSize` — the route White Ink uses, for the technical reasons in
   [SKIN-NOTES.md](SKIN-NOTES.md).

---

## 3. White skins already on the market

* **Poweramp ships Light and Dark skins** (official readme; the build 1035 and 1037 changelogs
  mention "the built-in Light and Dark skins"), with sub-options such as *More Light*,
  *Pro Buttons*, *Static Seekbar*. That means the basic "white UI" need is already met; a
  custom skin is only worth making when you need something Light does not have: **larger
  text, absolutely flat, no alpha, low information density**.
* Third-party skins worth checking:
  * [Luminous](https://play.google.com/store/apps/details?id=com.poweramp.v3.luminous) —
    "material white", many background/accent colors, but heavy blur/transparency/gradient;
  * [Aurora](https://play.google.com/store/apps/details?id=com.poweramp.v3.aurora) —
    both Dark + Light;
  * [Proxima](https://play.google.com/store/apps/details?id=com.poweramp.v3.proxima),
    [Melodi](https://play.google.com/store/apps/details?id=com.poweramp.v3.melodi) —
    many options, gradient-leaning;
  * [YAPS](https://play.google.com/store/apps/details?id=skins.v3.poweramp.apowerampskin) —
    200+ colors, often recommended by the community when you need **to change text size**.
  All of them are paid (~1–1.5 USD). **No skin advertises itself as made for e-ink.**
* The gap: e-ink users report exactly this problem — for example, an e-ink phone review says
  Poweramp is "fine but I wish there were a skin better optimized for e-ink". That is exactly
  why White Ink exists.

---

## 4. Design principles for e-ink (used to settle the skin's values)

Onyx's official guide for apps on Boox
(<https://github.com/onyx-intl/onyxandroiddemo/blob/master/doc/Eink-Develop-Guide.md>):

* use **black/white on 16 grey levels** as the primary palette; if you need status colors,
  keep them within the 256-level grey scale;
* **do not put transparent layers over images or text**;
* load content "page-based", **avoid animation** (scroll/drag);
* **font no smaller than 14sp**, prefer bold;
* icons in the middle area ≥ **36×36dp**, at the edges ≥ **48×48dp**.

Additions from the Android accessibility documentation
(<https://developer.android.com/guide/topics/ui/accessibility/apps>): touch targets ≥ 48dp,
text contrast ≥ 4.5:1 (large text/UI ≥ 3:1). White `#FFFFFF` on black `#000000` gives maximum
contrast.

Why use `#FFFFFF` instead of `#FAFAFA`: e-ink is **reflective**, white is "the white of
paper", and it costs no energy. `#FAFAFA` must be quantized into the grey scale, producing
light grey → lower contrast with no benefit. Grey should only be used to **separate** (rules,
the background of the currently playing cell).

Accent color is nearly meaningless on a grey Carta panel; on Kaleido it fades. So White Ink
uses accent = black and does not convey state through color.

Device side (Boox/Hisense): refresh mode (Normal / Fast / **Regal**), ghosting is normal for
e-ink; Boox's App optimisation has DPI, bold font, contrast, "auto full refresh on page turn".
Sometimes the vendor's "optimisation" itself breaks third-party app rendering → try disabling
it for Poweramp if something looks odd.

---

## 5. Distribution constraint: `[unverified]` skins

Since **build 1026-beta**, the official readme describes the trust mechanism: a skin whose
certificate is not in the allowlist still installs/runs but is "soft-degraded" — it shows
`[unverified]`, options are **kept in memory only** (not persisted, no export/import), there
is **no options page inside the app**, and it is **auto-deselected after 48 hours**.

Getting allowlisted: publish the skin (Google Play internal/closed testing is enough), get the
**SHA-256 of the Play App Signing key** (not the upload key), and send it with the package name
to `gpmaxmpz@gmail.com`. For APKs released outside Play: `apksigner verify --print-certs`.
There is no "developer mode": the unverified path is the development path.

---

## 6. White Ink's design conclusions

Chosen:

* derive from **`Base_ActivityTheme_Default`** (Poweramp's Light theme) — do not rewrite from
  scratch, so Poweramp updates do not break it;
* **flat white + album art background disabled** (`listMilkMode=none`), no
  gradient/alpha/shadows/corners;
* **1px black rules** instead of light grey, because on e-ink grey rules are easily quantized
  into broken segments;
* **significantly larger text** (19.5dp title), plus 3 presets for the user to choose;
* **static seek bar enabled by default** — the animated wave repaints the whole row every
  frame;
* **opaque white navbar/status bar**, dark icons;
* minimal options (5 items) for easy maintenance and because unverified skins do not save
  options.

Considered but rejected:

* text-size slider via `textSizeMultiplierPref` (see SKIN-NOTES: aapt2 encodes `@id` in
  `res/xml` as a dynamic reference);
* changing `itemSize` (row height) — drives all of Poweramp's layout/animation math, high
  risk; replaced by increasing text padding;
* forcing album-art grayscale — there is no attribute for it;
* changing the player layout — the skin is not allowed to.
