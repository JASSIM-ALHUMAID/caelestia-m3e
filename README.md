# Caelestia M3 Expressive for Zen

**Material 3 Expressive for [Zen Browser](https://zen-browser.app), driving its colours from
[Caelestia](https://github.com/caelestia-dots)'s live colour scheme** — as a
[Sine](https://github.com/CosmoCreeper/Sine) mod.

This is a fork of **[P3DROVFX/zen-m3e](https://github.com/P3DROVFX/zen-m3e)**. The M3 Expressive
interface is upstream's; the fork swaps the colour source to Caelestia's `scheme.json`
(light/dark included), so Zen follows your Caelestia wallpaper and mode without matugen or
any template setup. matugen / Quickshell colours and the built-in palette picker remain
available as alternatives.

## How colours work

```
Caelestia wallpaper / mode ─▶ ~/.local/state/caelestia/scheme.json
                                  │
        install.sh ─▶ tools/caelestia_to_css.py ─▶ sine-mods/caelestia-m3e/colors.css
                                  │
        m3e.uc.js (live, optional) ┘   reads scheme.json every few seconds while Zen runs
```

- **Install time:** `install.sh` renders `colors.css` from the current
  `$XDG_STATE_HOME/caelestia/scheme.json` (default `~/.local/state/caelestia/scheme.json`).
  This works even without the mod's script.
- **Caelestia forks work unchanged** as long as they keep that state path and format.
  [Novae](https://github.com/novae-dots/shell) is verified: its `ConfigPaths::stateDir()`
  still resolves to `.../caelestia` and `toJson` writes the same `name` / `flavour` /
  `mode` / `colours` scheme, so `scheme.json` from Novae is read as-is.
- **Live:** with the mod's script allowed, `m3e.uc.js` watches `scheme.json` and reloads the
  palette within a few seconds of a wallpaper or light/dark switch — in the browser UI,
  `about:` pages and text selection on websites. No restart needed.
- **Caelestia writes one mode at a time**, so both the mod's light and dark role sets receive
  that scheme's colours and `--m3e-scheme` carries Caelestia's `mode` (dark or light).
- **Fallbacks:** Caelestia has no `surfaceVariant`, `shadow` or `scrim`; the first maps to
  `surfaceContainerHighest`, the others are `#000000`. Missing roles borrow from related
  ones (see `tools/caelestia_to_css.py` / `CAELESTIA_FALLBACKS` in `m3e.uc.js`).

Colour source order (`m3e.colour-source = auto`, the default): the palette picker
(`m3e.palette`) or a manual `m3e.colors-path` override first, then **Caelestia's
`scheme.json`**, then Quickshell's `colors.json` / matugen's `colors.css`, then the built-in
palette.

**Floating search works normally** (`zen.urlbar.behavior = floating-on-type`, Zen's
default: the special search sheet on shortcuts and new tabs; `float` makes it always float
when clicking the bar, `default` never floats). The empty startup state below keeps it
quiet at launch, whatever mode is chosen.

**Opening a window stays empty:** if the restored session starts on an empty New Tab, the
window stays on that empty page and the sidebar URL/search field (and the stray extension
strip beside it) is hidden — its row collapses completely, so Essentials sit right under
the top buttons — and Zen's startup focus is dismissed even in floating mode. Start typing and the search opens focused (the floating
search sheet when floating search is enabled) with your text; clicking, scrolling, a
URL-bar shortcut (Ctrl/Cmd+L, Ctrl+K, Alt+D, F6), or a real tab/page selected brings the
normal search/URL bar back. Non-typing keys (Shift, Escape, arrows, …) leave the empty page
alone. This needs the mod's script and is controlled by `m3e.dismiss-startup-urlbar` (on by
default).

## Requirements

| | |
|---|---|
| **Zen Browser** with **[Sine](https://github.com/CosmoCreeper/Sine)** | loads the mod, its preferences and its script |
| **[Caelestia](https://github.com/caelestia-dots)** or a compatible fork ([Novae](https://github.com/novae-dots/shell), …) | writes `scheme.json` for live colours (Linux / Wayland) |
| **matugen** ≥ 4, optional | only without Caelestia, or with `--matugen` / `m3e.colour-source = matugen` |
| **Google Sans Flex** (variable) | installed for you by the installer if missing (SIL OFL 1.1) |
| `bash`, `python3`, `fontconfig`, `curl` | for `install.sh` (`curl` only to fetch the font) |
| `sine.allow-unsafe-js = true` | live palette reload, folder previews, album art, picker, page theming |

The upstream mod was tested on Linux with Zen 1.25b, 1.26b and 1.27b. Caelestia's scheme
format used here is the one in `~/.local/state/caelestia/scheme.json` (`name`, `flavour`,
`mode`, `colours`).

## Install (Linux)

Close Zen first (Sine rewrites `mods.json` while it runs).

```sh
git clone https://github.com/JASSIM-ALHUMAID/caelestia-m3e
cd caelestia-m3e
./install.sh
```

The installer:

1. finds Zen profiles with Sine (native, XDG, Flatpak, Snap) and asks if there is more than
   one; `--profile DIR` picks one explicitly (`about:support → Profile Folder`);
2. links (or with `--copy` copies) the repo into `<profile>/chrome/sine-mods/caelestia-m3e`
   and adds **Caelestia M3 Expressive** to `mods.json`;
3. installs Google Sans Flex if no variable copy is present and copies it into the mod;
4. renders `<mod>/colors.css` from Caelestia's `scheme.json`. If the file is missing it warns
   and leaves the built-in palette; the script picks `scheme.json` up as soon as it exists.

Then start Zen and open **Settings → Sine → Caelestia M3 Expressive**. Allow the mod's
script in `about:config` (`sine.allow-unsafe-js = true`, which permits scripts from all local
Sine mods) and restart Zen for live colour updates, the palette picker, folder previews,
album art and themed browser pages. Without the script the palette still updates on restart.

If the look doesn't appear, open `about:support`, click **Clear Startup Cache** and restart.

### Options

| Option | |
|---|---|
| `--copy` | copy instead of symlinking the repo (needed if you move/delete the clone) |
| `--profile DIR` | install into a specific Zen profile |
| `--scheme FILE` | render the first palette from another Caelestia scheme file |
| `--no-font-download` | don't fetch Google Sans Flex if it is not installed |
| `--glass` | translucent UI with compositor blur (see [Glass](#glass)) |
| `--matugen` | also append the matugen template to `~/.config/matugen/config.toml` and render its first palette (for systems without Caelestia) |
| `--source IMAGE` / `--source '#rrggbb'` | with `--matugen`: generate the palette from this image or colour |
| `--uninstall` | remove the mod and its matugen block (backups are kept) |

Updating: `git pull` (the default install is a symlink, so a restart is enough; with `--copy`
run `./install.sh --copy` again). Uninstalling: `./install.sh --uninstall`; the mod's
prefs in `about:config` (`m3e.*`) can be reset too.

### Manual install

If Sine is already set up and you would rather not run the script:

1. Copy or symlink the repo to `<profile>/chrome/sine-mods/caelestia-m3e`.
2. Add `theme.json` (with `"enabled": true, "origin": "local"`) under its `id`
   (`caelestia-m3e`) in `<profile>/chrome/sine-mods/mods.json`.
3. Render the initial palette:
   `python3 tools/caelestia_to_css.py --output <profile>/chrome/sine-mods/caelestia-m3e/colors.css`
4. Restart Zen. The mod's script reads `~/.local/state/caelestia/scheme.json` live once
   `sine.allow-unsafe-js` is on.

## Colour settings

Everything is in **Settings → Sine → Caelestia M3 Expressive** and applies live where noted.

| Preference | |
|---|---|
| `m3e.colour-source` | `auto` (default): Caelestia, else matugen / Quickshell · `caelestia`: only `scheme.json` · `matugen`: skip Caelestia |
| `m3e.caelestia-path` | another Caelestia scheme file; empty uses `$XDG_STATE_HOME/caelestia/scheme.json` (else `~/.local/state/caelestia/scheme.json`) |
| `m3e.scheme` | light/dark: **Follow the colour source** (default — Caelestia's or matugen's mode), system, or force light/dark. Forcing light/dark only makes sense with a dual-mode palette (matugen or picker presets); Caelestia is single-mode and follows its own `mode` |
| `m3e.colors-path` | manual palette override: a `colors.css`-style file or a JSON palette (Caelestia `scheme.json` or Quickshell `colors.json` shape) |
| `m3e.palette` | set by the palette picker: a preset, your own, or empty for automatic |

Caelestia itself is the switch for light/dark: change the mode in Caelestia (or its
wallpaper) and `scheme.json` carries the new colours and `mode`; the browser follows.

### Using without Caelestia (matugen / Quickshell)

- Pick **matugen / Quickshell only** as the colour source, or install with `--matugen`.
- Quickshell's `~/.local/state/quickshell/user/generated/colors.json` and a matugen-generated
  `colors.css` in the mod folder work as in upstream zen-m3e; whichever is newer wins.
- Run matugen on wallpaper changes (`matugen image ~/wall.jpg -m dark`); `--matugen` adds the
  template to `~/.config/matugen/config.toml`. For a first palette use
  `./install.sh --matugen --source ~/Pictures/wall.jpg` (or `--source '#rrggbb'`).
- On systems with both Caelestia and matugen, keep the source on `auto` (Caelestia wins).

### Windows

Caelestia's shell is Linux-only, so on Windows `install.ps1` (kept from upstream, with the
fork's mod id) uses matugen via `-Source` or the built-in palettes and the palette picker.
See [`docs/windows.md`](docs/windows.md).

## What it themes

All of upstream zen-m3e's Material 3 Expressive interface, with Caelestia colours:

- **Sidebar, reorganised** so tabs start high: URL field · essentials · dashed *New tab* chip ·
  **PINNED** (pinned tabs and folders as rows; a closed folder shows a favicon preview and
  count) · **TABS**. Grouped shapes with a primary pill on the current row, faded list edges,
  compact floating sidebar blurring the page under it, collapsed icon-only variant.
- **Search overlay** sliding from the top with localised sections, relative history dates
  and tab actions; **menus and app menu** as separate rounded rows with Zen icons in badges;
  **Ctrl+Tab switcher** as cards on a sheet; site panel, **Library**, **Little Zen**, find
  popup, status panel, toasts, tooltips, **translations panel**, Android-like **media player**.
- **Browser pages** (Settings, Add-ons, `about:config`, …) and selected text follow the
  palette, light/dark mode and glass; selected text on websites gets a primary tint.
- **Motion**: springs on shape and position, selection pops, folders dealing in, context
  menus growing from the click; reduced motion honoured; no shadows — surfaces separate by tone.
- **Unloaded tabs and unloaded essentials** are neutral black (dark) / white (light) blocks
  with grayscale favicons, so they stand apart from the palette-coloured loaded ones.
  Tab rows show only the normal one-line title (Zen's secondary *Back to pinned url* /
  live-folder subtitle is hidden). Audio-playing **essentials** get a larger 22 px
  playing/muted badge on the favicon's corner.
- **Typography you can size:** Google Sans Flex throughout, with `m3e.font-scale`
  (100–150%) scaling every chrome font size — comfortable on high-DPI panels at scale 1.
- **Pick your own look** in *Palettes and corners*: 51 built-in palettes, light/dark, corner
  radius, custom palettes from a colour or JSON. *Automatic* returns to Caelestia / the
  colour source.

## Glass

On Linux, `./install.sh --glass` (with Zen closed) turns on window alpha, transparent
browser `about:` pages and `m3e.translucent`; the compositor's blur then shows through the
sidebar, top bar, gaps, empty tabs and `about:` pages while web pages and video stay opaque.
It replaces Transparent Zen's `userChrome.css` / `userContent.css` rules that made every page
transparent (backups as `*.bak-zen-m3e`).

- **Sites** decide for themselves — in practice the **Zen Internet** add-on.
- **Tint** — *Glass tint* light / medium / strong; *Solid compact sidebar* for a non-blurred
  compact rail.
- **Menus** stay nearly opaque unless your compositor blurs popups (Hyprland:
  `decoration { blur { popups = true } }`); then lower *Menu tint*.
- Per-compositor notes: [`docs/compatibility.md`](docs/compatibility.md).

## Palettes and corners

App menu → **Palettes and corners** (or its checkbox in the mod's settings). Needs the mod's
script. Choose one of 51 palettes, light or dark, and the corners of every component.
*Automatic* goes back to Caelestia / matugen / Quickshell. Palettes with a single mode set
light or dark themselves.

Add your own with *Create from colour*, *Import JSON* or *Paste JSON*, or put files in
`<profile>/chrome/m3e-palettes`. Only `primary` is required; missing roles are generated:

```json
{ "name": "Mine", "primary": "#8bd5ca", "surface": "#1e2030", "on_surface": "#cad3f5" }
```

Use `{"name": "Mine", "light": {…}, "dark": {…}}` for both modes. Role names are matugen's
(snake_case); its `--json hex` output works as it is.

## Preferences

All in **Settings → Sine → Caelestia M3 Expressive**.

| Preference | |
|---|---|
| `m3e.colour-source` | `auto`, `caelestia` or `matugen` (see above) |
| `m3e.caelestia-path` | Caelestia scheme file (empty = default location) |
| `m3e.font-scale` | UI font size: 100% (default), 110%, 115%, 120%, 125%, 130%, 135%, 140%, 145% or 150%. Scales every browser-chrome text (tab titles, URL bar, menus, panels, popups); web pages are untouched. 120–150% suits a 2560×1600 display running at scale 1. Works without the script. |
| `m3e.dismiss-startup-urlbar` | start on an empty New Tab with the URL/search field hidden and startup focus dismissed until you type, click or open a page; works in every floating-search mode (default on; needs the script) |
| `m3e.scheme` | light/dark: follow the colour source (default), the system, or force one |
| `m3e.palette` | set by the picker: a preset, your own, or empty for automatic |
| `m3e.radius` | corners of every component, 0 to 1.5 (default 1) |
| `m3e.colors-path` | manual palette file override (empty = the mod's `colors.css`) |
| `m3e.translucent`, `m3e.translucent-strength` | glass |
| `m3e.compact-solid` | solid compact sidebar instead of blurring the page under it (off by default) |
| `m3e.menu-tint` | menu tint: nearly solid (default), 85, 75 or 65% |
| `m3e.compact-tint` | compact sidebar tint: 30, 45, 60 (default), 75 or 90% |
| `zen.urlbar.behavior` | floating search: `floating-on-type` = on shortcuts and new tabs (default, Zen's default — the special search sheet); `float` = always, also when clicking the address bar; `default` = never, stay docked. The startup empty state keeps it quiet at launch in every mode |
| `m3e.search-dim-background` | replace the default search blur with a 28% dim layer |
| `m3e.search-show-suggestions` | show Zen's suggestions immediately on open and after clearing the field (off by default) |
| `m3e.page-radius` | page corner radius (0–32 px); keep it ≤ your WM's corner radius minus the gap |
| `m3e.media-expanded` | always show the full media card |
| `m3e.essentials.width` / `.gap` / `.no-grow` / `.transparent` | essentials tiles |
| `m3e.favicon-size` | 16 / 18 / 20 px (default 20) |
| `m3e.dim-unloaded` | fade unloaded tabs further — unloaded tabs are already black & white blocks (neutral row, grayscale favicon) |
| `m3e.show-sidebar-scrollbar` | bring the scrollbar back |
| `m3e.system-font`, `m3e.reduced-motion` | system font; no springs |

## Limitations

- **Caelestia writes one mode per scheme.** While Caelestia is the colour source, the
  *Light / dark* preference cannot conjure the other mode: use *Follow the colour source*
  (default) and switch light/dark in Caelestia. Forcing a mode is for matugen or picker
  palettes that carry both modes.
- **Live updates need the mod's script.** Without `sine.allow-unsafe-js`, `colors.css` is
  refreshed by `install.sh` and on restart only; the dynamic sheet reload, page theming,
  picker, and popup/folder/media extras are off.
- **Caelestia scheme format changes** in future Caelestia releases could require updating
  the role mapping (`tools/caelestia_to_css.py` and `CAELESTIA_FALLBACKS` in `m3e.uc.js`).
- **Zen updates can break parts of it** (upstream was built against Zen 1.25-era markup).
  `docs/compatibility.md` covers the upstream-tested versions and glass per compositor.
- **Glass needs a blurring compositor**; without one the UI turns translucent but unblurred.
- **The compact sidebar's blur covers the page, not the desktop**; under a transparent page
  it shows the palette's surface.
- **The library button is placed in the top bar by CSS**; in compact mode with a separate
  top toolbar it stays in the sidebar's foot.
- **Not everything is themed**: Zen's separate settings window and websites keep their own
  styles (websites only get the selection tint unless a palette is applied via Zen Internet /
  Dark Reader or the picker).

## Tests

```sh
python3 -m unittest tests/test_caelestia_to_css.py -v   # converter: roles, fallbacks, CLI
node tests/test_caelestia_js.mjs                         # JS ⇄ Python parity (needs Node)
```

`tests/README.md` describes the upstream visual-test sandbox; `tests/windows.ps1` tests the
Windows installer.

## Repository layout

```
src/                the stylesheet, one file per area (tokens, sidebar, urlbar, menus, …)
src/content/        styles for about: pages
m3e.uc.js           optional runtime script (live palette, picker, search, extras)
tools/caelestia_to_css.py   Caelestia scheme.json -> colors.css (also run by install.sh)
matugen/            matugen template (optional colour source)
palettes/           the picker's presets (JSON) -> palettes.json
build.py            src/*.css -> chrome.css, src/content/*.css -> content.css, palettes/ -> palettes.json
tests/              converter tests, JS/Python parity, Marionette screenshots, Windows installer test
docs/               design notes, compatibility, Windows
```

Edit `src/`, then run `./build.py --no-matugen` (needs `matugen` without the flag only to
regenerate the built-in fallback palette) — never edit `chrome.css` or `content.css` by hand.

## Credits and license

- **Fork:** [JASSIM-ALHUMAID/caelestia-m3e](https://github.com/JASSIM-ALHUMAID/caelestia-m3e),
  based on [P3DROVFX/zen-m3e](https://github.com/P3DROVFX/zen-m3e) (MIT, © P3DROVFX and
  contributors). Upstream merges can be pulled in with
  `git fetch upstream && git merge upstream/main`.
- **Caelestia** by [caelestia-dots](https://github.com/caelestia-dots) — the colour scheme
  and `scheme.json` format this fork reads.
- **[Zen Browser](https://zen-browser.app)** and **[Sine](https://github.com/CosmoCreeper/Sine)**.
- **[SuperPins](https://github.com/CosmoCreeper/Zen-Themes/tree/main/SuperPins)** (MIT,
  © 2025 JLBlk, CosmoCreeper and contributors), **[Transparent Zen](https://github.com/sameerasw/zen-themes/tree/main/TransparentZen)**
  and **Zen Internet** by sameerasw, **[matugen](https://github.com/InioX/matugen)** by InioX,
  **Google Sans Flex** and **Material 3 Expressive** by Google, and the
  **[illogical-impulse](https://github.com/end-4/dots-hyprland)** shell by end-4.
- **License:** [MIT](LICENSE) for the mod; Google Sans Flex is under the
  [SIL Open Font License 1.1](https://openfontlicense.org) and is not stored in this repo
  (the installer uses your copy or fetches the official one with its `OFL.txt`). See
  [`NOTICE`](NOTICE) and upstream's notices.
