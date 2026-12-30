#!/usr/bin/env python3
"""Render Caelestia's scheme.json into the palette sheet the mod imports.

Caelestia writes one scheme at a time to ~/.local/state/caelestia/scheme.json
(honours XDG_STATE_HOME):

    { "name": "caelestia", "flavour": "default", "mode": "dark",
      "colours": { "primary": "9bd0cc", "surface": "0a0f0f", ... } }

The mod's colors.css holds the --m3-light-*, --m3-dark-* and active --m3-* roles
plus --m3e-scheme. Caelestia only writes the active mode, so both light and dark
sets receive its colours and --m3e-scheme carries its mode.

install.sh runs this for the initial colors.css. m3e.uc.js performs the same
conversion in the browser for live updates while Zen runs (when the mod script
is allowed); keep the fallback chains in both in sync.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import tempfile

# Same roles, in the same order, as build.py and m3e.uc.js.
ROLES = [
    "primary", "on_primary", "primary_container", "on_primary_container",
    "primary_fixed", "primary_fixed_dim", "on_primary_fixed", "on_primary_fixed_variant",
    "secondary", "on_secondary", "secondary_container", "on_secondary_container",
    "tertiary", "on_tertiary", "tertiary_container", "on_tertiary_container",
    "error", "on_error", "error_container", "on_error_container",
    "background", "on_background",
    "surface", "surface_dim", "surface_bright",
    "surface_container_lowest", "surface_container_low", "surface_container",
    "surface_container_high", "surface_container_highest",
    "on_surface", "surface_variant", "on_surface_variant",
    "outline", "outline_variant",
    "inverse_surface", "inverse_on_surface", "inverse_primary",
    "shadow", "scrim",
]

# Caelestia's scheme.json has all of these except surface_variant, shadow and scrim.
# The chains also cover older or trimmed scheme files: each entry is either another
# Caelestia camelCase key to try or a literal #rrggbb colour.
FALLBACKS = {
    "primary": ["secondary", "tertiary"],
    "on_primary": ["on_surface", "surface"],
    "primary_container": ["surface_container_high", "surface_container", "primary"],
    "on_primary_container": ["on_surface", "on_primary"],
    "primary_fixed": ["primary"],
    "primary_fixed_dim": ["primary"],
    "on_primary_fixed": ["on_primary", "on_primary_container"],
    "on_primary_fixed_variant": ["on_primary_container", "on_primary"],
    "secondary": ["primary"],
    "on_secondary": ["on_primary", "on_surface", "surface"],
    "secondary_container": ["surface_container_high", "surface_container", "secondary"],
    "on_secondary_container": ["on_surface", "on_secondary"],
    "tertiary": ["primary", "secondary"],
    "on_tertiary": ["on_primary", "on_surface", "surface"],
    "tertiary_container": ["surface_container_high", "surface_container", "tertiary"],
    "on_tertiary_container": ["on_surface", "on_tertiary"],
    "error": ["#ba1a1a"],
    "on_error": ["#ffffff"],
    "error_container": ["#ffdad6"],
    "on_error_container": ["#410002"],
    "background": ["surface"],
    "on_background": ["on_surface"],
    "surface_dim": ["surface"],
    "surface_bright": ["surface"],
    "surface_container_lowest": ["surfaceContainerLowest", "surface_container"],
    "surface_container_low": ["surfaceContainerLow", "surface_container"],
    "surface_container": ["surface"],
    "surface_container_high": ["surfaceContainerHigh", "surface_container"],
    "surface_container_highest": ["surfaceContainerHighest", "surface_container"],
    "on_surface": ["on_background"],
    # Not in Caelestia's scheme: the highest container is the closest tonal match.
    "surface_variant": ["surfaceContainerHighest", "surfaceContainerHigh", "surfaceContainer", "surface"],
    "on_surface_variant": ["on_surface"],
    "outline": ["outlineVariant", "onSurfaceVariant", "on_surface"],
    "outline_variant": ["outline", "onSurfaceVariant", "on_surface"],
    "inverse_surface": ["onSurface", "on_surface"],
    "inverse_on_surface": ["surface"],
    "inverse_primary": ["primary"],
    "shadow": ["#000000"],
    "scrim": ["#000000"],
}

HEX_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")


def default_scheme_path() -> pathlib.Path:
    """~/.local/state/caelestia/scheme.json, honouring XDG_STATE_HOME."""
    state = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return pathlib.Path(state) / "caelestia" / "scheme.json"


def camel(role: str) -> str:
    """surface_container_high -> surfaceContainerHigh (Caelestia's key style)."""
    first, *rest = role.split("_")
    return first + "".join(word[:1].upper() + word[1:] for word in rest)


def hex_colour(value) -> str:
    """A Caelestia colour (with or without '#') as lowercase #rrggbb, or ''."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not HEX_RE.match(text):
        return ""
    if not text.startswith("#"):
        text = "#" + text
    return text.lower()


def role_value(colours: dict, role: str) -> str:
    value = hex_colour(colours.get(camel(role)))
    if value:
        return value
    for alt in FALLBACKS.get(role, ()):
        if alt.startswith("#"):
            return alt
        value = hex_colour(colours.get(camel(alt)))
        if value:
            return value
    return ""


def is_dark(hex_colour_value: str) -> bool:
    n = int(hex_colour_value[1:], 16)
    r, g, b = (n >> 16) & 255, (n >> 8) & 255, n & 255
    return (max(r, g, b) + min(r, g, b)) / 510 < 0.5


def scheme_mode(data: dict, colours: dict) -> str:
    mode = data.get("mode")
    if mode in ("light", "dark"):
        return mode
    surface = role_value(colours, "surface") or role_value(colours, "background")
    return "dark" if not surface or is_dark(surface) else "light"


def caelestia_css(data: dict, header: bool = True) -> str:
    """The palette sheet for a parsed scheme.json. Raises ValueError if unusable."""
    colours = data.get("colours") if isinstance(data, dict) else None
    if not isinstance(colours, dict) or not colours:
        raise ValueError("not a Caelestia scheme.json (no 'colours' object)")
    if not role_value(colours, "primary"):
        raise ValueError("the Caelestia scheme has no usable primary colour")
    mode = scheme_mode(data, colours)
    lines = []
    if header:
        name = str(data.get("name") or "caelestia")
        flavour = str(data.get("flavour") or "default")
        lines += [
            "/* Caelestia palette for M3 Expressive for Zen - generated by tools/caelestia_to_css.py. Do not edit. */",
            f"/* scheme: {name} / {flavour} / {mode} */",
        ]
    lines += [":root {", f"  --m3e-scheme: {mode};"]
    count = 0
    for role in ROLES:
        value = role_value(colours, role)
        if not value:
            continue
        css_role = role.replace("_", "-")
        lines.append(f"  --m3-light-{css_role}: {value};")
        lines.append(f"  --m3-dark-{css_role}: {value};")
        lines.append(f"  --m3-{css_role}: {value};")
        count += 1
    if not count:
        raise ValueError("the Caelestia scheme contains no usable colours")
    lines.append("}")
    return "\n".join(lines) + "\n"


def render_file(path: pathlib.Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return caelestia_css(data)


def write_atomic(path: pathlib.Path, text: str) -> None:
    """Replace path in one step so Zen never reads a half-written colors.css."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Render Caelestia's scheme.json into colors.css for Caelestia M3 Expressive.")
    parser.add_argument("--scheme", type=pathlib.Path, default=None,
                        help="Caelestia scheme file (default: $XDG_STATE_HOME/caelestia/scheme.json, "
                             "else ~/.local/state/caelestia/scheme.json)")
    parser.add_argument("--output", "-o", type=pathlib.Path, default=None,
                        help="write the sheet here instead of stdout")
    parser.add_argument("--quiet", "-q", action="store_true", help="no success message on stderr")
    args = parser.parse_args(argv)

    scheme = args.scheme or default_scheme_path()
    try:
        css = render_file(scheme)
    except FileNotFoundError:
        print(f"caelestia_to_css: no scheme at {scheme}", file=sys.stderr)
        return 1
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"caelestia_to_css: cannot use {scheme}: {exc}", file=sys.stderr)
        return 1

    if args.output:
        write_atomic(args.output, css)
        if not args.quiet:
            data = json.loads(scheme.read_text(encoding="utf-8"))
            print(f"caelestia_to_css: {scheme} ({data.get('mode', '?')}) -> {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(css)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
