#!/usr/bin/env node
// Checks that m3e.uc.js's in-browser Caelestia conversion matches
// tools/caelestia_to_css.py (the installer's initial colors.css) byte for byte,
// across the dark fixture and a few light / fallback variations.
//
// Needs Node.js and Python 3. Run from the repo root:
//   node tests/test_caelestia_js.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SOURCE = fs.readFileSync(path.join(ROOT, "m3e.uc.js"), "utf8");
const FIXTURE = path.join(ROOT, "tests", "fixtures", "caelestia-scheme-dark.json");

// The pure functions live between these markers inside the IIFE. COLOR_ROLES,
// HEX_RE and isDarkHex are defined just above them; take those from the real file too.
const START = "// --- caelestia palette ---";
const END = "// --- end caelestia palette ---";
const start = SOURCE.indexOf(START);
const end = SOURCE.indexOf(END);
assert.ok(start > 0 && end > start, "caelestia palette block markers missing in m3e.uc.js");

const rolesStart = SOURCE.indexOf("const COLOR_ROLES = [");
const rolesEnd = SOURCE.indexOf("];", rolesStart) + 2;
assert.ok(rolesStart > 0 && rolesEnd > 2, "COLOR_ROLES not found");
const hexStart = SOURCE.indexOf("function isDarkHex(hex)");
const hexEnd = SOURCE.indexOf("\n  }", hexStart) + 4;
assert.ok(hexStart > 0 && hexEnd > 4, "isDarkHex not found");

const context = vm.createContext({});
vm.runInContext(
  [
    SOURCE.slice(rolesStart, rolesEnd),
    `const HEX_RE = /^#[0-9a-f]{6}$/i;`,
    SOURCE.slice(hexStart, hexEnd),
    SOURCE.slice(start, end),
  ].join("\n"),
  context,
);

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "caelestia-js-"));
let checks = 0;

function pythonCss(schemePath) {
  const out = execFileSync("python3", [path.join(ROOT, "tools", "caelestia_to_css.py"), "--scheme", schemePath], {
    encoding: "utf8",
  });
  return out.slice(out.indexOf(":root {")).trimEnd();
}

function compare(name, scheme) {
  const file = path.join(scratch, `${checks}.json`);
  fs.writeFileSync(file, JSON.stringify(scheme));
  const js = context.cssFromCaelestia(JSON.stringify(scheme));
  const py = pythonCss(file);
  assert.equal(js, py, `JS and Python output differ for ${name}`);
  checks++;
  return js;
}

try {
  const dark = JSON.parse(fs.readFileSync(FIXTURE, "utf8"));
  const base = compare("dark fixture", dark);
  assert.match(base, /--m3e-scheme: dark;/);
  assert.match(base, /--m3-primary: #9bd0cc;/);
  assert.match(base, /--m3-surface-variant: #1d2827;/);
  assert.match(base, /--m3-shadow: #000000;/);

  const light = structuredClone(dark);
  light.mode = "light";
  light.colours = { ...light.colours, surface: "f6faf9", onSurface: "191c1c", primary: "336764" };
  const lightCss = compare("light mode", light);
  assert.match(lightCss, /--m3e-scheme: light;/);
  assert.match(lightCss, /--m3-primary: #336764;/);
  assert.match(lightCss, /--m3-light-primary: #336764;/);
  assert.match(lightCss, /--m3-dark-primary: #336764;/);

  const noMode = structuredClone(light);
  delete noMode.mode;
  assert.match(compare("inferred light mode", noMode), /--m3e-scheme: light;/);

  const pruned = structuredClone(dark);
  for (const key of ["surfaceContainerHighest", "primaryContainer", "onTertiary", "outline", "inverseSurface"]) {
    delete pruned.colours[key];
  }
  compare("missing roles use fallbacks", pruned);

  const hashed = structuredClone(dark);
  hashed.colours.primary = "#AABBCC";
  hashed.colours.surface = "#112233";
  hashed.colours.surfaceContainer = "#445566";
  const hashedCss = compare("hash and uppercase normalised", hashed);
  assert.match(hashedCss, /--m3-primary: #aabbcc;/);
  assert.match(hashedCss, /--m3-surface: #112233;/);

  // Invalid or unrelated JSON must yield "" so refresh() falls back to the quickshell
  // parser / static palette instead of loading a broken sheet.
  assert.equal(context.cssFromCaelestia("{}"), "");
  assert.equal(context.cssFromCaelestia(JSON.stringify({ colours: {} })), "");
  assert.equal(context.cssFromCaelestia(JSON.stringify({ colours: { primary: "nope" } })), "");
  assert.equal(context.cssFromCaelestia(JSON.stringify({ primary: "#aabbcc", darkmode: true })), "");

  console.log(`ok: m3e.uc.js and caelestia_to_css.py agree on ${checks} schemes`);
} finally {
  fs.rmSync(scratch, { recursive: true, force: true });
}
