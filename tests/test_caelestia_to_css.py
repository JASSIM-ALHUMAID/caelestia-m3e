#!/usr/bin/env python3
"""Unit tests for tools/caelestia_to_css.py (stdlib only).

Run from the repo root:  python3 -m unittest tests/test_caelestia_to_css.py -v
"""
import copy
import importlib.util
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "caelestia_to_css.py"
FIXTURE = ROOT / "tests" / "fixtures" / "caelestia-scheme-dark.json"

spec = importlib.util.spec_from_file_location("caelestia_to_css", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def variables(css):
    """{(scheme, role): value} for --m3-light-*, --m3-dark-* and --m3-* entries."""
    out = {}
    for line in css.splitlines():
        m = re.match(r"\s*--m3-(?:(light|dark)-)?([a-z-]+):\s*(#[0-9a-f]{6});$", line)
        if m:
            out[(m.group(1) or "active", m.group(2))] = m.group(3)
    return out


class RoleMapping(unittest.TestCase):
    def test_fixture_roles_match_caelestia_colours(self):
        data = fixture()
        css = mod.caelestia_css(data)
        values = variables(css)
        self.assertIn("--m3e-scheme: dark;", css)
        self.assertIn("/* scheme: caelestia / default / dark */", css)
        for scheme in ("light", "dark", "active"):
            for role in mod.ROLES:
                self.assertIn((scheme, role.replace("_", "-")), values)
        # Caelestia writes bare hex; everything is normalised to #rrggbb.
        for role in ("primary", "surface", "surface-container-highest", "on-surface-variant"):
            camel = mod.camel(role.replace("-", "_"))
            self.assertEqual(values[("active", role)], "#" + data["colours"][camel].lower())
        self.assertEqual(values[("active", "primary")], "#9bd0cc")
        self.assertEqual(values[("active", "surface")], "#0a0f0f")
        self.assertEqual(values[("light", "primary")], values[("dark", "primary")])

    def test_missing_roles_use_fallbacks(self):
        data = fixture()
        for key in ("surfaceVariant", "shadow", "scrim"):
            self.assertNotIn(key, data["colours"])
        values = variables(mod.caelestia_css(data, header=False))
        self.assertEqual(values[("active", "surface-variant")], "#1d2827")  # surfaceContainerHighest
        self.assertEqual(values[("active", "shadow")], "#000000")
        self.assertEqual(values[("active", "scrim")], "#000000")

    def test_fallback_chain_when_a_container_is_missing(self):
        data = fixture()
        del data["colours"]["surfaceContainerHighest"]
        values = variables(mod.caelestia_css(data, header=False))
        self.assertEqual(values[("active", "surface-variant")], "#192120")  # surfaceContainerHigh
        del data["colours"]["surfaceContainerHigh"]
        values = variables(mod.caelestia_css(data, header=False))
        self.assertEqual(values[("active", "surface-variant")], "#131b1a")  # surfaceContainer

    def test_missing_primary_container_falls_back(self):
        data = fixture()
        del data["colours"]["primaryContainer"]
        values = variables(mod.caelestia_css(data, header=False))
        self.assertEqual(values[("active", "primary-container")], "#192120")

    def test_incomplete_scheme_still_renders_primary(self):
        css = mod.caelestia_css({
            "mode": "dark",
            "colours": {"primary": "AABBCC", "onPrimary": "112233", "surface": "0a0f0f", "onSurface": "dce8e6"},
        }, header=False)
        values = variables(css)
        self.assertEqual(values[("active", "primary")], "#aabbcc")
        self.assertEqual(values[("active", "on-primary")], "#112233")
        self.assertEqual(values[("active", "on-surface")], "#dce8e6")
        # Roles Caelestia did not supply borrow from the chain instead of coming out empty.
        self.assertEqual(values[("active", "tertiary")], "#aabbcc")  # primary

    def test_mode_field_wins(self):
        data = fixture()
        data["mode"] = "light"
        self.assertIn("--m3e-scheme: light;", mod.caelestia_css(data, header=False))

    def test_mode_is_inferred_when_missing(self):
        dark = {"colours": {"primary": "9bd0cc", "surface": "0a0f0f", "onSurface": "dce8e6"}}
        light = {"colours": {"primary": "336764", "surface": "f6faf9", "onSurface": "191c1c"}}
        self.assertIn("--m3e-scheme: dark;", mod.caelestia_css(dark, header=False))
        self.assertIn("--m3e-scheme: light;", mod.caelestia_css(light, header=False))
        # `background` is used when `surface` is absent.
        self.assertIn("--m3e-scheme: light;", mod.caelestia_css(
            {"colours": {"background": "ffffff", "onBackground": "000000", "primary": "336764"}}, header=False))

    def test_hash_and_case_are_normalised(self):
        css = mod.caelestia_css({"mode": "dark", "colours": {"primary": "#AABBCC", "surface": "#123456"}}, header=False)
        values = variables(css)
        self.assertEqual(values[("active", "primary")], "#aabbcc")
        self.assertEqual(values[("active", "surface")], "#123456")

    def test_rejects_unusable_input(self):
        with self.assertRaises(ValueError):
            mod.caelestia_css({"mode": "dark", "primary": "#aabbcc"})  # not a Caelestia scheme
        with self.assertRaises(ValueError):
            mod.caelestia_css({"colours": {}})
        with self.assertRaises(ValueError):
            mod.caelestia_css({"colours": {"primary": "not-a-colour"}})


class Cli(unittest.TestCase):
    def run_cli(self, *args, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              capture_output=True, text=True, env=env)

    def test_stdout(self):
        r = self.run_cli("--scheme", FIXTURE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, mod.caelestia_css(fixture()))
        self.assertEqual(r.stderr, "")

    def test_output_file_and_atomic_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "colors.css"
            out.write_text("old\n")
            r = self.run_cli("--scheme", FIXTURE, "--output", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("caelestia_to_css:", r.stderr)
            self.assertEqual(out.read_text(), mod.caelestia_css(fixture()))
            self.assertEqual(sorted(p.name for p in pathlib.Path(tmp).iterdir()), ["colors.css"])
            quiet = self.run_cli("--scheme", FIXTURE, "--output", out, "--quiet")
            self.assertEqual(quiet.stderr, "")

    def test_missing_scheme_fails_without_clobbering(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = pathlib.Path(tmp) / "nope.json"
            r = self.run_cli("--scheme", missing)
            self.assertEqual(r.returncode, 1)
            self.assertEqual(r.stdout, "")
            self.assertIn("no scheme", r.stderr)

    def test_invalid_json_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = pathlib.Path(tmp) / "scheme.json"
            bad.write_text("{not json")
            r = self.run_cli("--scheme", bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("cannot use", r.stderr)

    def test_default_path_uses_xdg_state_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "caelestia" / "scheme.json"
            target.parent.mkdir()
            target.write_text(FIXTURE.read_text())
            env = {**os.environ, "XDG_STATE_HOME": tmp}
            r = self.run_cli(env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, mod.caelestia_css(fixture()))

    def test_default_path_without_xdg_state_home(self):
        env = {k: v for k, v in os.environ.items() if k != "XDG_STATE_HOME"}
        with mock.patch.dict(os.environ, {"HOME": "/home/tester"}, clear=True):
            os.environ.pop("XDG_STATE_HOME", None)
            self.assertEqual(mod.default_scheme_path(),
                             pathlib.Path("/home/tester/.local/state/caelestia/scheme.json"))

    def test_main_in_process_matches_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mod.main(["--scheme", str(FIXTURE)])
        self.assertEqual(code, 0)
        self.assertEqual(buf.getvalue(), mod.caelestia_css(fixture()))
        err = io.StringIO()
        with redirect_stderr(err):
            code = mod.main(["--scheme", str(ROOT / "does-not-exist.json")])
        self.assertEqual(code, 1)
        self.assertIn("no scheme", err.getvalue())


if __name__ == "__main__":
    unittest.main()
