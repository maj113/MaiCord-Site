#!/usr/bin/env python3
"""Self-check for theme_tokens.py: the site's brand tokens. The flat themes' primary buttons fill with the brand violet
(#7C3AED) and keep white text at AA, with hover and active shades darker still; links read at 4.5:1 on every backdrop of
every theme; the client palettes the maths is ported from keep the client's accent. Offline:

    python3 test_theme_tokens.py
"""
import sys

import theme_tokens as t


def main():
    assert t.DARK["accent"] == (.3451, .3961, .9490), "the ported client accent must stay the client's"
    for name in t.FLAT:
        light, tokens, backdrop = t.theme(name)
        assert t.hexa(tokens["accent"]) == "#7c3aed", f"{name}: the primary button fill is the brand violet"
        for key in ("accent", "accent_hover", "accent_active"):
            ratio = t.contrast(tokens["on_accent"], tokens[key])
            assert ratio >= 4.5, f"{name}: white on {key} is {ratio:.2f}:1"
        assert t.luminance(tokens["accent_hover"]) < t.luminance(tokens["accent"]), f"{name}: hover is darker"
        assert t.luminance(tokens["accent_active"]) < t.luminance(tokens["accent_hover"]), f"{name}: active is darker"
        assert t.contrast(tokens["focus"], tokens["bg"]) >= 3, f"{name}: the focus ring reads at 3:1"
    assert t.contrast((1, 1, 1), t.BRAND_FILL) >= 5.6, "white on #7C3AED is about 5.7:1"
    for name in t.THEMES:
        light, tokens, backdrop = t.theme(name)
        grounds = backdrop + [t.composite(backdrop[i], .5, backdrop[i + 1]) for i in range(2)] + [tokens["bg"]]
        surfaces = [t.composite(tokens["surface"], .74 if name not in t.FLAT else 1, g) for g in grounds]
        worst = min(t.contrast(tokens["link"], g) for g in grounds + surfaces)
        assert worst >= 4.5, f"{name}: links read at {worst:.2f}:1"
        ratio = t.contrast(tokens["on_accent"], tokens["accent"])
        assert ratio >= 4.5, f"{name}: the on-accent text reads at {ratio:.2f}:1"
    print("Theme tokens: ok")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        sys.exit(f"Theme tokens: FAILED: {error}")
