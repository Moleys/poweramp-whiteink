# White Ink color contract

This document answers the question: **how do we never let the "white text on a white
background" bug happen again** while developing this skin.

---

## 1. Root cause: Poweramp's Light theme has **two color systems**, not one

Poweramp v3 (Light theme) was designed on the assumption that the player screen always has a
**blurred album cover as a dark background**. That is why it has:

* the **ink** system: dark text/fill on a light background (`android:textColorPrimary`,
  `colorTrackMeta`, `colorSeparator`, `colorStroke`…);
* the **inverse** system: light text/icons *drawn over the album art*
  (`android:textColorPrimaryInverse`, `colorIconInverse`, `colorInverse`, `colorOnAABg`…) —
  **white** by default, with a dark "pill" background (`colorTextBgAlpha`, `colorBgInverse`).

This skin **removes the album art** (`listMilkMode=none`). The unavoidable consequence:
**everything in the inverse system now sits on white paper**, so it must be flipped to black
ink. Not flipping = white text on a white background (exactly the 1.0 bug).

## 2. Seven decisive attributes

| Attribute | Light default (because it sits on the cover) | White Ink (white paper) |
|---|---|---|
| `android:textColorPrimaryInverse` | `#fff` | **`#000`** |
| `colorIconInverse` | `#fff` | **`#000`** |
| `colorIconInverseForced` | `#fff` | **`#000`** |
| `colorInverse` | `#fff` | **`#000`** |
| `colorBgInverse` | `#000` | **`#fff`** |
| `colorBgInverseChecked` | `#000` | **light grey** |
| `colorTextBgAlpha` | `#c8000000` | **`#fff`** |
| `colorOnAABg` / `colorOnAABgLessContrast` | `#000` / `#333` | keep **dark** |

Flipping **both** (text + background) is what makes it correct. Flipping only the text → black
text on a black "pill"; flipping only the background → white text on white paper.

## 3. Styles that actually use the inverse system

This is the list the audit found (the 8 places that will "sink" if you forget):

| Style | Role on screen |
|---|---|
| `ItemTrackTitle_scene_aa` | **track title** on the player screen |
| `ItemTrackLine2_scene_aa` | **artist name** on the player screen |
| `TopTrackElapsed` / `TopTrackDuration` | elapsed time on both sides of the seek bar |
| `ItemTrackBackDecorTitle_scene_header_back_decor` | title + back button in the list header |
| `ItemMiniplayerPrevNextDecorText` | "previous/next" labels of the miniplayer |
| `BlackButtonBase` | dark-background button in dialogs/menus |
| `ItemTextBackDecorTitle_scene_header_back_decor` | text-only variant of the header |

Plus two shared theme attrs:
`ItemTrack_scene_header_textColor` and `ItemTrack_labels_scene_grid_textColor` (album/artist
grid labels) — both point to `?android:textColorPrimaryInverse`, so fixing the attribute is
enough.

## 4. Contract by surface

| Surface | Background | Required text/icons |
|---|---|---|
| Paper (player, list, dialog, popup) | `colorBgPrimary`, `colorAABgColor` = `#fff` | ink `#000`, secondary `#333` |
| "Pill" behind text | `colorTextBgAlpha` = `#fff` | ink `#000` |
| Selected/playing chip | `colorBgCheckedLight`, `colorBgPositive`, `colorItemPlayingMark` = light grey | ink, contrast ≥ 4.5:1 |
| Navbar, status bar | `colorBgNavbar`, `statusBarBg` = `#fff` | `colorNavbarIcons` = `#000` |
| Primary button (play) | `colorPlayButtonsBg` = `#000` (Poweramp default) | `colorPlayButtonsTint` = `#fff` |
| Album art background **if** the "Album art background" option is enabled | blurred cover | **automatically** returns the inverse system to white (style `WhiteInk_TopListWidget_ArtBg`) |

Golden rule: **if an option removes or adds a dark background, that option must flip the
corresponding inverse system.** The `art_bg` option is the model example: enable it → white
text on the cover; disable it → black text on paper.

## 5. Automated check (regression guard)

```bash
python3 scripts/audit-colors.py
```

This script:

1. reads the `WhiteInk` theme + `colors.xml`, resolving every `?attr` / `@color` to RGB;
2. checks the **contract**: the lists of attributes that must be dark (`MUST_BE_DARK`), must
   be light (`MUST_BE_LIGHT`), and chips that must be light enough (`MUST_BE_LIGHT_CHIP`);
3. scans **all** `reference_resources/values*/*.xml`, resolves `android:textColor`,
   `drawableTint`, `drawableTintForced` for each style, and reports an error if it resolves
   to a light color (luminance > 0.6);
4. prints the WCAG contrast table of the palette on paper.

`scripts/build-apk.sh` calls it before compiling: audit failure ⇒ build stops (`SKIP_AUDIT=1`
to bypass). If `reference_resources` is absent, the audit skips itself (exit code 2).

### Reverse-verified

Setting `android:textColorPrimaryInverse = @color/paper` again (reproducing the 1.0 bug), the
audit prints:

```
ERR values/styles-item-track.xml:912   ItemTrackTitle_scene_aa    ?android:textColorPrimaryInverse  (lum 1.00)
ERR values/styles-item-track.xml:1188  ItemTrackLine2_scene_aa    ?android:textColorPrimaryInverse  (lum 1.00)
ERR values/styles-top.xml:302          TopTrackElapsed            ?android:textColorPrimaryInverse  (lum 1.00)
… FAILED: 8 violation(s)
```

Meaning if this guard had existed from the start, the bug would not have slipped through.

## 6. Audit limitations

* **Static only**: it reads styles, it does not render. Colors hardcoded in *drawable/PNG*
  are invisible (e.g. `gl_poweramp_logo` used as the cover placeholder — Poweramp's
  resources-only build ships no image files, so brightness cannot be checked).
* **Deliberately excluded**: `styles-blended.xml` (the Blended layout family, used only when
  the skin declares the `overlap_blended_*` option; it intentionally hardcodes `#ffffff`). If
  you add a Blended option later, remove this file from `DORMANT_FILES` and fix those colors.
* Poweramp Equalizer (`styles-peq*`) and the `merge_*` layouts the skin does not use are not
  checked.
* It does not replace **looking at it on a real device**: you should still open the player,
  list, dialog, multi-select menu, EQ, header, miniplayer, and take screenshots.

## 7. Procedure when adding/changing colors

1. Edit `colors.xml` or `styles.xml`.
2. Run `python3 scripts/audit-colors.py` → must be `OK`.
3. Build (`./scripts/build-apk.sh`) — the audit runs again automatically.
4. On device: check 5 screens (player, list, dialog, selection menu, EQ) + toggle each option
   once.
5. If you find a sunken spot: add that attr/style to `MUST_BE_DARK` (or a whitelist with a
   documented reason) **before** fixing it, so it does not happen again.
