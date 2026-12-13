#!/usr/bin/env python3
"""
White Ink colour audit — the regression guard for the bug that made the player
title white-on-white.

Background: Poweramp's Light theme paints everything that normally sits on top of
the album art with light colours (textColorPrimaryInverse = #fff, colorIconInverse
= #fff, colorBgInverse = #000 …). A skin that removes the artwork background turns
those into white-on-white. This script resolves the effective colour of every text
and icon in Poweramp's style graph under *this* skin and fails if any of them is
still light, or if the "inverse" contract is broken.

Usage:
    python3 scripts/audit-colors.py
    REF=/path/to/reference_resources python3 scripts/audit-colors.py

Exit code 0 = clean, 1 = violations.
No third-party dependencies.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.environ.get(
    "REF",
    os.path.join(HERE, "..", "paapi", "poweramp_skin_sdk", "reference_resources"),
)
RES = os.path.join(HERE, "src", "main", "res")

# Styles that are only reachable through a skin option we do not ship (or a
# Poweramp layout we do not enable). They hardcode white text on purpose, because
# they draw over artwork. Keep this list short and justified.
DORMANT_FILES = {
    "styles-blended.xml",  # Blended layout family, only used by an overlap_blended_* option
}

# attrs that must resolve DARK under this skin (ink on paper)
MUST_BE_DARK = [
    "android:textColorPrimary", "android:textColorSecondary", "android:textColorTertiary",
    "android:textColorPrimaryInverse",
    "colorIconPrimary", "colorIconPrimaryForced", "colorIconLessContrast",
    "colorIconInverse", "colorIconInverseForced", "colorIconDisabled",
    "colorInverse", "colorOnAABg", "colorOnAABgLessContrast",
    "colorTrackMeta", "colorTrackNum", "colorMetaInfo", "colorLessContrast",
    "colorTextDisabled", "colorTextDisabledSecondary", "colorPlaceholder",
    "colorSeparator", "colorSeparatorLight", "colorStroke", "colorStrokeHelp",
    "colorNavbarIcons", "colorNavbarIconsLessContrast",
    "colorFastScroller", "colorFastScrollerPressed", "colorAZPressed",
    "colorFrs", "colorFrsBackline", "colorFrsTone",
]

# attrs that must resolve LIGHT (paper surfaces)
MUST_BE_LIGHT = [
    "colorBgPrimary", "colorBgPrimaryAlpha", "colorBgPlayerButton", "colorBgLessAlpha",
    "colorBgPrimaryStrictAlpha", "colorAABgColor", "colorBgLight", "colorBgHelp",
    "colorBgHelpEnd", "colorBgNavbar", "colorBgTransparentNavbar", "colorBgInverse",
    "colorScrollPopupBg", "colorAZBg", "colorTextBgAlpha",
    "statusBarBg", "navigationBarBg",
    "android:statusBarColor", "android:navigationBarColor",
    "android:colorBackground", "android:windowBackground",
]

# Light chips that carry ink text (checked / playing / positive states). They are
# intentionally grey, not paper, but they still must stay light enough for ink.
MUST_BE_LIGHT_CHIP = [
    "colorBgPositive", "colorBgCheckedLight", "colorItemPlayingMark",
]

DARK_LUM_MAX = 0.5     # below this = ink
LIGHT_LUM_MIN = 0.85   # above this = paper


def short(name):
    return name.split(":")[-1].replace("attr/", "")


def parse_hex(value):
    if not isinstance(value, str):
        return None
    v = value.strip()
    if not v.startswith("#"):
        return None
    h = v[1:]
    if not re.fullmatch(r"[0-9A-Fa-f]+", h):
        return None
    if len(h) == 8:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
    if len(h) == 6:
        return (255, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    if len(h) == 4:
        return (int(h[0], 16) * 17, int(h[1], 16) * 17, int(h[2], 16) * 17, int(h[3], 16) * 17)
    if len(h) == 3:
        return (255, int(h[0], 16) * 17, int(h[1], 16) * 17, int(h[2], 16) * 17)
    return None


def luminance(rgb):
    """Relative luminance (WCAG), ignores alpha (alpha 0 handled by caller)."""
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(rgb1, rgb2):
    l1, l2 = luminance(rgb1), luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        return fh.read()


def items_from(body):
    out = {}
    for m in re.finditer(r'<item name="([^"]+)">\s*([^<]+?)\s*</item>', body):
        out[short(m.group(1))] = m.group(2).strip()
    return out


def load_own_theme():
    colors = {}
    for cname, cval in re.findall(
        r'<color name="([^"]+)">\s*(#[0-9A-Fa-f]+)', read(os.path.join(RES, "values", "colors.xml"))
    ):
        colors[cname] = cval
    styles = read(os.path.join(RES, "values", "styles.xml"))
    m = re.search(r'<style name="WhiteInk"[^>]*>(.*?)</style>', styles, re.S)
    if not m:
        sys.exit("FATAL: cannot find <style name=\"WhiteInk\"> in values/styles.xml")
    theme = items_from(m.group(1))
    # mode-specific overlays (android:textColorPrimary = paper when on art) live in
    # their own styles; collect them so the audit can resolve them too.
    overlays = {}
    for om in re.finditer(r'<style name="(WhiteInk_[A-Za-z0-9_]+)"[^>]*>(.*?)</style>', styles, re.S):
        overlays[om.group(1)] = items_from(om.group(2))
    return colors, theme, overlays, styles


def load_light_defaults():
    path = os.path.join(REF, "values", "default-styles.xml")
    if not os.path.exists(path):
        print(f"SKIP: reference resources not found at {REF} (set REF=...)")
        sys.exit(2)
    txt = read(path)
    out = {}
    for name in ("Base_ActivityTheme_Core", "Base_ActivityTheme_Default", "ActivityTheme_White"):
        m = re.search(r'<style name="%s"[^>]*>(.*?)</style>' % name, txt, re.S)
        if m:
            out.update(items_from(m.group(1)))
    return out


class Resolver:
    def __init__(self, colors, theme, defaults):
        self.colors = colors
        self.theme = theme
        self.defaults = defaults

    def rgb(self, value, depth=0):
        if value is None or depth > 8:
            return None
        v = value.strip()
        c = parse_hex(v)
        if c:
            return c
        if v.startswith("@color/"):
            name = v[7:]
            return parse_hex(self.colors.get(name))
        if "android:color/white" in v:
            return (255, 255, 255, 255)
        if "android:color/black" in v:
            return (255, 0, 0, 0)
        if v.startswith("?") or v.startswith("@"):
            name = short(v)
            if name in self.theme:
                return self.rgb(self.theme[name], depth + 1)
            if name in self.defaults:
                return self.rgb(self.defaults[name], depth + 1)
        return None


def main():
    colors, theme, overlays, _ = load_own_theme()
    defaults = load_light_defaults()
    resolver = Resolver(colors, theme, defaults)
    paper = resolver.rgb(theme.get("colorBgPrimary", "#ffffffff")) or (255, 255, 255, 255)

    errors = []
    warnings = []

    # ---------------------------------------------------------------- contract --
    print("== contract: attributes that must be ink ==")
    for name in MUST_BE_DARK:
        raw = theme.get(name)
        if raw is None:
            continue
        c = resolver.rgb(raw)
        if c is None:
            warnings.append(f"{name}: cannot resolve ({raw})")
            print(f"  ?  {name:34s} {raw:24s} unresolved")
            continue
        lum = luminance(c[1:])
        mark = "ok " if lum <= DARK_LUM_MAX else "ERR"
        if lum > DARK_LUM_MAX:
            errors.append(f"{name} = {raw} resolves to luminance {lum:.2f} (must be ink)")
        print(f"  {mark} {name:34s} {raw:24s} lum={lum:.2f}")

    print("\n== contract: attributes that must be paper ==")
    for name in MUST_BE_LIGHT:
        raw = theme.get(name)
        if raw is None:
            continue
        c = resolver.rgb(raw)
        if c is None:
            warnings.append(f"{name}: cannot resolve ({raw})")
            print(f"  ?  {name:34s} {raw:24s} unresolved")
            continue
        lum = luminance(c[1:])
        mark = "ok " if lum >= LIGHT_LUM_MIN else "ERR"
        if lum < LIGHT_LUM_MIN:
            errors.append(f"{name} = {raw} resolves to luminance {lum:.2f} (must be light)")
        print(f"  {mark} {name:34s} {raw:24s} lum={lum:.2f}")

    print("\n== contract: light chips behind ink text ==")
    for name in MUST_BE_LIGHT_CHIP:
        raw = theme.get(name)
        if raw is None:
            continue
        c = resolver.rgb(raw)
        if c is None:
            warnings.append(f"{name}: cannot resolve ({raw})")
            continue
        lum = luminance(c[1:])
        ratio = contrast(c[1:], (0, 0, 0))
        ok = lum >= 0.5 and ratio >= 4.5
        if not ok:
            errors.append(f"{name} = {raw} is not a light chip (lum {lum:.2f}, ink contrast {ratio:.1f})")
        print(f"  {'ok ' if ok else 'ERR'} {name:34s} {raw:24s} lum={lum:.2f} ink={ratio:.1f}:1")

    # ------------------------------------------------------------- style graph --
    print("\n== styles in Poweramp's style graph that would paint light text ==")
    hits = 0
    values_dirs = [os.path.join(REF, d) for d in os.listdir(REF) if d.startswith("values")]
    for vdir in sorted(values_dirs):
        for fname in sorted(os.listdir(vdir)):
            if not fname.endswith(".xml") or fname in DORMANT_FILES:
                continue
            path = os.path.join(vdir, fname)
            txt = read(path)
            for sm in re.finditer(r'<style name="([^"]+)"[^>]*>(.*?)</style>', txt, re.S):
                style, body = sm.group(1), sm.group(2)
                for im in re.finditer(
                    r'<item name="(android:textColor|drawableTint|drawableTintForced)">\s*([^<]+?)\s*</item>', body
                ):
                    prop, raw = im.group(1), im.group(2).strip()
                    c = resolver.rgb(raw)
                    if c is None or c[0] == 0:
                        continue
                    lum = luminance(c[1:])
                    if lum > 0.6:
                        line = txt[: sm.start()].count("\n") + 1
                        hits += 1
                        errors.append(
                            f"{os.path.relpath(path, REF)}:{line} style {style} {prop}={raw} -> light text"
                        )
                        print(f"  ERR {os.path.relpath(path, REF)}:{line}  {style}  {prop}={raw} (lum {lum:.2f})")
    if hits == 0:
        print("  none")

    # ---------------------------------------------------------------- contrast --
    print("\n== contrast of the ink palette on paper ==")
    pairs = [
        ("ink", "ink"), ("ink_secondary", "ink_secondary"), ("ink_disabled", "ink_disabled"),
    ]
    for label, color_name in pairs:
        raw = colors.get(color_name)
        c = parse_hex(raw) if raw else None
        if not c:
            continue
        ratio = contrast(c[1:], paper[1:])
        verdict = "ok" if ratio >= 4.5 else ("large-only" if ratio >= 3.0 else "low")
        if ratio < 3.0:
            warnings.append(f"{label} on paper = {ratio:.1f}:1 (low)")
        print(f"  {verdict:10s} {label:14s} {raw} on paper = {ratio:5.1f}:1")

    # ------------------------------------------------------------------ report --
    print()
    for w in warnings:
        print(f"WARN  {w}")
    if errors:
        print(f"\nFAILED: {len(errors)} violation(s)")
        for e in errors[:20]:
            print(f"  - {e}")
        return 1
    print(f"OK: no light-on-light text found (scanned {len(values_dirs)} values dirs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
