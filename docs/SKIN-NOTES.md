# White Ink — implementation notes / traps

Hard-won details from building this skin against Poweramp build 1039 resources.

## Packaging

* A skin is a normal APK. The only contract is the
  `com.maxmpz.PowerampSkins` meta-data pointing at `res/xml/skins.xml`.
* **`--package-id 0x80` is mandatory.** The skin's resources must not live in
  `0x7f`, because `0x7f` is Poweramp's own package id and the two resource tables
  are merged at runtime (Poweramp adds the skin APK to its AssetManager and
  applies the skin style to its own theme). The official sample does the same.
* `stable-ids.txt` keeps resource ids stable across builds. Poweramp persists
  skin options by style/attr id, so re-generating ids resets user options. The
  build script passes `--stable-ids` when the file exists and `--emit-ids` always.
* Only a handful of ids actually need stability; the important one is the skin
  style itself, e.g. `…:style/WhiteInk = 0x80060001`.

## Trap 1 — `@+id` inside `res/xml/skins.xml` becomes a dynamic reference

The sample skins wire a font-size slider like this:

```xml
<seekbar key="font" id="@+id/titleLine2FontSize" …/>
```

```xml
<style name="ItemTrackTitle_Text" parent="com.maxmpz.audioplayer:ItemTrackTitle_Text">
    <item name="com.maxmpz.audioplayer:textSizeMultiplierPref">@+id/titleLine2FontSize</item>
</style>
```

Built with Gradle/AGP that works. Built with plain `aapt2 compile` + `aapt2 link`
(both the Debian 2.19 and Google 2.20 binaries), the same `@+id` reference is
emitted as **`0x7f800000`** — a dynamic reference, not the real id
(`0x80030000`) — *even when the id is declared in `res/values/ids.xml` and
referenced as `@id/…`*. Verified with a minimal standalone project, so it is not
caused by the Poweramp `-I` package.

Consequence: White Ink does **not** use the pref-linked slider. It re-derives the
`*_Text` text appearances with bigger fixed `android:textSize` values, and exposes
three presets (Large / Extra large / Huge) as `multiSwitch` options that swap
those styles. If you build with AGP and verify the ids resolve, the seekbar route
is nicer (continuous scale) and is documented in the official readme.

## Trap 2 — attributes/styles that do not exist or are private

Link errors you will hit, and the fix:

| Error | Reality |
|---|---|
| `style attribute '…:attr/list_buttons_outline_provider' is private` | cannot be referenced from a skin; drop it |
| `style '…:style/ItemPopupMenuItem_Text' not found` | the style is `PopupMenuItem_Text` while the theme attr is `ItemPopupMenuItem_Text` |
| `style '…:style/ItemMiniplayerTitle_Text' not found` | `ItemMiniplayerTitle_Text` exists only as a **theme attr** that resolves to `ItemGenericTitle_Text`; there is no style of that name in the default config |
| `resource …:style/Foo not found` for a style that *is* in the APK | it only exists in a qualified folder (e.g. `values-sw800dp`) — aapt2 cannot resolve it from the default config |

Rule of thumb: after `aapt2 dump resources Poweramp-resources.zip`, grep the exact
`style/Name` you intend to parent on.

## Trap 3 — `listMilkMode` is the only reliable "no album art background" switch

* `aaBlurIntensity`, `aaBlurSaturation`, `aaBlurScaleSize` are **user-preference
  overridden**; a skin cannot force them off from the theme.
* What works: override `TopListWidget` with a style deriving from
  `com.maxmpz.audioplayer:TopListWidget` and set `listMilkMode=none` (0 = no AA
  image is applied to the background). This is exactly what the official sample's
  "No AA blur option" does.
* Keep the `aaEffect*` styles neutral anyway (`aaBlurPinLight=1`,
  `aaBlurLighten=1`, `aaBlurDarken=1`) — belt and braces, and it also affects the
  lyrics/lock-screen effects.

## Trap 4 — the real background is `colorAABgColor`

`android:windowBackground` is `@null`. The whole-screen background is painted by
the Milk widget whose `aaBgColor` = `?colorAABgColor`. `colorBgPrimary` only feeds
panels/buttons/dialogs. Set **both** to white; set `colorAABgColor` if you only do
one.

## Trap 5 — flat means zeroing many elevations and corners

The Light theme ships shadows on the album art (4dp), list AA (2dp), overlays
(4dp), popups (8dp), dialogs (16dp), navbar (1.25dp), bars/toasts (2dp), controls
(4dp). Set all of them to `0dp` or e-ink turns them into grey halos that ghost.

Corner defaults are large (popup 24dp, medium 28dp, navbar 22dp, search 24dp,
nav button 100dp). `corners_nav_button=100dp` is what makes navbar buttons round;
`0dp` makes them square.

## Trap 6 — do not touch row heights

`itemSize` (96dp for two-line rows) drives Poweramp's FastLayout math and the AA
scene animations. Growing rows is done by increasing the text size and
`ItemTrackTitle_paddingTB` (8dp → 11dp here), not by editing `itemSize`.

## Trap 7 — skin verification

Builds signed with a debug key are **unverified**: `[unverified]` prefix, options
not persisted, no in-app options page, auto-deselected after 48 h. The sample's
`build.gradle` comment shows the pattern of reusing a release signing config for
debug builds so you test the exact certificate that gets allowlisted. Allowlisting
is requested by e-mail with the package name + Play App Signing SHA-256.

## Testing loop

```bash
adb install -r dist/WhiteInk-1.4.apk
# Poweramp: Settings → Misc → Always reload skin
adb shell am start -n com.poweramp.v3.skins.whiteink/.SkinInfoActivity
adb logcat -s Poweramp   # skin load errors are logged with detail
```

`Apply Changes` in Android Studio does not reload resources reliably — do a full
install.

White Ink 1.4 has been verified working on a **BOOX Palma 2 Pro**.

## targetBuild

`<skins targetBuild="1039">`. Unset means "built before 948" and Poweramp adds a
compatibility layer. Values below 1003 add legacy SubAA button compatibility,
below 866 disables seekbar options / `textSizeMultiplierPref` / corner seekbars.
Lower it deliberately if you want to support old Poweramp builds, and retest.

## Trap 8 — "inverse" means "drawn on top of the album art", not "on a dark surface"

If you flatten the album-art background (`listMilkMode=none`), you must also flip the
inverse colour pair, otherwise the player title, artist line, elapsed/duration labels,
grid labels and the list header are painted **white on white**.

Poweramp wires all of those to `?android:textColorPrimaryInverse` (and
`colorIconInverse`), which is `#fff` in the Light theme precisely because they normally
sit on the blurred cover. Fixes applied in White Ink (theme):

```xml
<item name="android:textColorPrimaryInverse">@color/ink</item>
<item name="com.maxmpz.audioplayer:colorIconInverse">@color/ink</item>
<item name="com.maxmpz.audioplayer:colorIconInverseForced">@color/ink</item>
<item name="com.maxmpz.audioplayer:colorInverse">@color/ink</item>
<item name="com.maxmpz.audioplayer:colorBgInverse">@color/paper</item>
<item name="com.maxmpz.audioplayer:colorBgInverseChecked">@color/highlight</item>
<item name="com.maxmpz.audioplayer:colorTextBgAlpha">@color/paper</item>   <!-- pill behind the labels -->
```

Affected on the main screen: `ItemTrackTitle_scene_aa`, `ItemTrackLine2_scene_aa`
(`styles-item-track.xml:932,1210`), `TopTrackElapsed`/`TopTrackDuration`
(`styles-top.xml:322,357`), `ItemTrack_scene_header_textColor` and
`ItemTrack_labels_scene_grid_textColor` (`default-styles.xml:756,761`).

Do not "fix" this by editing only `ItemTrackTitle` — the `scene_aa` variants override the
colour, and the player screen uses the `scene_aa` variant.

## Trap 9 — the coloured library icons are bitmap *tints* of a mask you can reuse

Poweramp's Light theme ships the library category icons as tiny wrappers, not artwork:

```xml
<!-- drawable-sw2dp/albums_colored.xml -->
<bitmap android:src="@drawable/albums_alt" android:tint="#5858ae" />
```

So there is nothing to redraw: the untinted mask (`albums_alt`, `artists_alt`, …) lives in the
Poweramp APK, and a skin can reference it cross-package and tint it ink:

```xml
<!-- our res/drawable/whiteink_icon_albums.xml -->
<bitmap xmlns:android="http://schemas.android.com/apk/res/android"
    android:src="@com.maxmpz.audioplayer:drawable/albums_alt"
    android:tint="#FF000000" />
```

```xml
<item name="com.maxmpz.audioplayer:albums">@drawable/whiteink_icon_albums</item>
```

`aapt2` links the cross-package `src` fine (it resolves to `0x7f…`, i.e. Poweramp's table).
White Ink 1.3 does this for all 21 category icons referenced by theme attrs:

`all_songs, folders, folders_hier, albums, albums_by_artist, artists, album_artists,
composers, playlists, genres, years, queue, top_rated, low_rated, most_played,
recently_played, recently_added, long_files, streams, bookmarks, raw_file`

How to find more of them:

```bash
grep -rho 'android:src="@drawable/[a-z0-9_]*"' reference_resources/drawable-sw2dp/*_colored.xml
grep -n '_colored' reference_resources/values/default-styles.xml
```

Icons that are **PNG-only** in Poweramp's APK cannot be recoloured or inspected from the
resources-only APK (play/pause/prev/next, `pre_*` output icons, EQ tab icons, the `*_12dp`
micro icons). They are already monochrome in the Light theme as far as we can tell, but they
are the remaining unknown — verify on device.

Guard: the icon override must keep the **shape** readable; do not tint a multi-tone mask
flat (the category masks are single-colour, safe).

## Build toolchain

`scripts/build-apk.sh` now discovers a modern SDK (it prefers a plain `platforms/android-NN`,
falls back to the newest) and uses `aapt2`/`d8`/`zipalign`/`apksigner` from the newest
build-tools it finds. With platform 36+ available the skin can use framework attributes
that android-23's `android.jar` does not know, e.g.:

```xml
<item name="android:forceDarkAllowed">false</item>              <!-- API 29 -->
<item name="android:windowLightNavigationBar">true</item>       <!-- API 27 -->
<item name="android:enforceNavigationBarContrast">false</item>  <!-- API 29 -->
<item name="android:navigationBarDividerColor">#00000000</item> <!-- API 28 -->
```

They are ignored on older devices. `targetSdk` stays 29 on purpose: sideloaded skins do not
need a higher target, and 29 avoids the whole "targetSdk 30+ ⇒ resources.arsc must be stored
and 4-byte aligned" class of install failures (we satisfy it anyway, but why risk it).

Note: a modern platform stamps `compileSdkVersion`/`platformBuildVersionName` into the
binary manifest. Harmless; older `aapt2` still parses the APK.
