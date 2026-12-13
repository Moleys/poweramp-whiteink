# White Ink — a white skin for Poweramp v3 on e-ink screens

A **pure white/black** skin for Poweramp v3, optimized for e-ink displays (Boox, Hisense,
Bigme, Moaan…): flat paper background, black ink, no blur/transparency/shadows, square
corners, heavier rules and a larger type scale.

This is a real **skin APK** (not a Poweramp mod): install it like a normal app, and Poweramp
discovers and lists it under *Settings → Look and Feel → Skin*.

> **Status:** Built and **tested working on a BOOX Palma 2 Pro**. The APK structure was also
> verified with `aapt2` (link, style, `xml/skins.xml`, signature). Other e-ink devices are
> expected to work but have not been tested yet. All style behavior is based on the official
> Poweramp *reference resources* for build 1039.

---

## Changelog

* **1.4** — built with a modern SDK (platform 36/37, `d8`), added 4 framework attributes to
  fight the system's "grey chrome" on e-ink: `forceDarkAllowed=false`,
  `windowLightNavigationBar=true`, `enforceNavigationBarContrast=false`,
  `navigationBarDividerColor=#00000000`. Verified working on a **BOOX Palma 2 Pro**.
* **1.3** — **black-and-white icon set**: 21 library icons (album, artist, folder, playlist,
  genre, queue…) that Poweramp used to tint a different color each now use the original
  glyphs (`*_alt` masks) tinted pure black. See [docs/SKIN-NOTES.md](docs/SKIN-NOTES.md),
  section "Trap 9".
* **1.2** — added an **automatic color audit** (`scripts/audit-colors.py`, run during the
  build): it scans all Poweramp styles and fails if any text/icon comes out light. The
  "Album art background" option now automatically returns the inverse color system to white.
  See [docs/COLOR-CONTRACT.md](docs/COLOR-CONTRACT.md).
* **1.1** — fixed white text on a white background on the player screen: when the album art
  background is removed, Poweramp still draws the title / artist / elapsed / grid labels in
  the "inverse" color (white by default because it assumes they sit on the cover). 1.1 flips
  the inverse color pair to **black ink on white paper**. Launcher icon changed to PNG,
  `minSdk 21`, `targetSdk 29`.
* **1.0** — initial release.


## 1. What this skin changes

| Aspect | Poweramp Light (default) | White Ink |
|---|---|---|
| Main background | white + blurred cover/gradient behind | flat white `#FFFFFF`, album art background fully disabled (`listMilkMode=none`) |
| Track title text | 16.5dp × 0.9 | **19.5dp** (presets Extra large: 22dp, Huge: 25dp) |
| Artist line / meta | 14.5dp / 11dp | 16dp / 13dp |
| Divider | `#888888`, `#bbbbbb` | **black `#000000`** (option: grey / none) |
| Corner radius | 22–28dp | **0dp** (including album art) |
| Elevation | 1.25–16dp | **0dp** everywhere |
| Navbar | translucent white `#7fff` | opaque white, black icons |
| System status bar / nav bar | transparent | opaque white, dark icons |
| Seek bar | animated wave | **static bar** (enabled by default) |
| Cover blur / alpha | yes | neutralized |

Options in the skin app: **Text size** (Large / Extra large / Huge), **List rules**
(black / grey / none), **Secondary text** (dark grey / pure black), **Static seek bar**,
**Album art background**.

---

## 2. Build

### Option A — no Android Studio needed (tested)

```bash
./scripts/build-apk.sh
# -> dist/WhiteInk-1.4.apk
```

The script needs: a JDK, Android build-tools (`aapt2`, `zipalign`, `apksigner`), a
`platforms/android-*/android.jar`, and **Poweramp's resource APK** (by default taken from
`../paapi/Poweramp-build-1039-resources.zip`, or pass `POWERAMP_APK=/path/to/base.apk`).

It runs exactly this chain: `aapt2 compile` → `aapt2 link -I android.jar -I poweramp-res` →
`javac` → `dx` → `zipalign` → `apksigner`. The first build generates a new signing key at
`keystore/whiteink-debug.keystore` (password `whiteink`) — this key is **not** allowlisted
by Poweramp, see section 4.

### Option B — Android Studio

Open this folder in Android Studio (AGP 8.7, JDK 17+, SDK 35). Create `local.properties`:

```properties
poweramp.apk=/path/to/Poweramp-build-1039-resources.zip
```

then Run. `build.gradle` already configures `androidResources.additionalParameters` exactly
like the official sample (`-I` to Poweramp resources, `--package-id 0x80`, `stable-ids`).

### Option C — GitHub Actions (release)

Pushing a `v*` tag (for example `git tag v1.4.0 && git push origin v1.4.0`) runs
[`.github/workflows/release.yml`](.github/workflows/release.yml). The workflow downloads the
official Poweramp resources, builds the APK, attaches it plus `SHA256SUMS` to the GitHub
Release, and uploads it as a workflow artifact. Manual runs (`workflow_dispatch`) produce an
artifact only.

The APK is signed with a throwaway debug key unless these repository secrets are configured:

| Secret | Description |
|---|---|
| `SIGNING_KEYSTORE_BASE64` | base64 of the keystore file (`base64 -w0 keystore/release.keystore`) |
| `SIGNING_STORE_PASS` | keystore password |
| `SIGNING_KEY_PASS` | key password (optional, defaults to the store password) |
| `SIGNING_KEY_ALIAS` | key alias (optional, defaults to `whiteink`) |

Keep the same keystore across releases so users can update the skin without uninstalling it.

### Structure

```
src/main/AndroidManifest.xml              meta-data com.maxmpz.PowerampSkins -> @xml/skins
src/main/res/xml/skins.xml                declares the skin + its options
src/main/res/values/styles.xml            the whole theme (the most important part)
src/main/res/values/colors.xml            palette: paper / ink / rule / highlight
src/main/res/values/strings.xml           EN, values-vi/ = Vietnamese
src/main/java/.../SkinInfoActivity.java   activity that applies the skin + opens skin settings
scripts/build-apk.sh                      build without Gradle
stable-ids.txt                            stable ids (generated by aapt2) — do not delete
docs/RESEARCH.md                          research: skin mechanism, e-ink, existing white skins
docs/SKIN-NOTES.md                        technical traps when writing a skin
```

---

## 3. Install and enable

```bash
./scripts/install.sh                 # adb install + open the skin app
# or
adb install -r dist/WhiteInk-1.4.apk
```

Then: open the **White Ink → "Apply White Ink in Poweramp"** app, or in Poweramp:
**Settings → Look and Feel → Skin → White Ink**. During development, enable
**Settings → Misc → Always reload skin**.

E-ink checklist (also shown in the app):

* set **Settings Theme = Light** (Poweramp's settings screens are not themed by the skin);
* turn off album-art animation (**Look and Feel → Player UI**) and **Animate Long Labels**;
* on Boox/Hisense: add Poweramp to *App optimisation*, choose **Regal/Fast** refresh, enable
  "auto full refresh on page turn" if you see ghosting;
* if it still looks small: **Extra large / Huge** presets + increase the system font size.

---

## 4. Warning: sideloaded skins will be `[unverified]`

Since **build 1026-beta**, Poweramp has a "trust" layer for third-party skins. Skins not in
the allowlist **still install and run**, but:

* show an `[unverified]` prefix in the skin list;
* options are **not persisted** (kept in RAM only) and cannot be exported/imported;
* **no options page inside the app**;
* **auto-deselected after 48 hours**.

The legitimate way to fix this: build a release, publish to Google Play (internal testing is
enough), get the **SHA-256 of the Play App Signing key** from the Play Console, then send it
with the package name to `gpmaxmpz@gmail.com` to be added to the allowlist. The debug key in
this repo cannot be allowlisted. For personal use only: just reselect the skin every 2 days,
and remember options reset to defaults each time.

---

## 5. Where to change things

| Want to change | Edit |
|---|---|
| Paper/ink/rule colors | `src/main/res/values/colors.xml` |
| Flat background, remove shadows, corners, navbar, system bars | `styles.xml`, the `flatness`, `system bars` blocks |
| Text size | `styles.xml`, `Text appearances` block (and the `XL`/`XXL` presets) |
| Add a new option | `xml/skins.xml` + a `style` overlay in `styles.xml` |
| Target Poweramp build | `targetBuild` at the top of `xml/skins.xml` |
| Option id stability | `stable-ids.txt` (aapt2 updates it automatically; **keep this file**) |

Immutable rule: every style must have `parent="com.maxmpz.audioplayer:style/…"` and every
Poweramp attribute must be prefixed `com.maxmpz.audioplayer:`. Don't copy values without
deriving — a Poweramp update will break the skin.

Technical details + traps: [docs/SKIN-NOTES.md](docs/SKIN-NOTES.md). Full research:
[docs/RESEARCH.md](docs/RESEARCH.md). Color contract + regression checks:
[docs/COLOR-CONTRACT.md](docs/COLOR-CONTRACT.md).

```bash
python3 scripts/audit-colors.py   # fails if any light text on a light background
```

---

## 6. References

* Official Poweramp Skin SDK (readme, sample, reference resources):
  <https://github.com/maxmpz/powerampapi>
* Onyx's guide to developing apps for e-ink screens (B/W 16 grey levels, no transparent
  layers, avoid animation, font ≥14sp, icons ≥36/48dp):
  <https://github.com/onyx-intl/onyxandroiddemo/blob/master/doc/Eink-Develop-Guide.md>
* Reference white skins on Play: [Luminous](https://play.google.com/store/apps/details?id=com.poweramp.v3.luminous),
  [Aurora](https://play.google.com/store/apps/details?id=com.poweramp.v3.aurora),
  [Proxima](https://play.google.com/store/apps/details?id=com.poweramp.v3.proxima),
  [Melodi](https://play.google.com/store/apps/details?id=com.poweramp.v3.melodi),
  [YAPS](https://play.google.com/store/apps/details?id=skins.v3.poweramp.apowerampskin)
* CalmMusic — open-source e-ink player, useful reference for typography/contrast:
  <https://github.com/davidraywilson/CalmMusic>
