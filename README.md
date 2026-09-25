# quisk-ui

A dark, radio-panel theme for [Quisk](https://james.ahlstrom.name/quisk/): graphite
panels, an amber frequency readout, a cyan filled spectrum, a segmented S-meter and
LED-strip toggle buttons.

It restyles Quisk's own wxPython UI at runtime. No Quisk files are modified, and
behavior, layout and settings are unchanged. Only colors, fonts and drawing change.

## Install

```sh
ln -s ~/src/quisk-ui/quisk_conf.py ~/.quisk_conf.py
~/src/quisk-ui/bin/quisk-themed        # = GTK_THEME=Adwaita:dark uv run quisk, from ~
```

`quisk-themed` sets a dark GTK theme so the native controls (sliders, text entry,
menus, config tabs) match. Plain `uv run quisk` still gets the theme, just with light
native controls.

To uninstall, remove `~/.quisk_conf.py`.

## How it works

Quisk runs `~/.quisk_conf.py` at startup, before it builds any widgets. The stub
calls `quisk_ui.install()`, which:

- sets every `color_*` value and the waterfall palette from `quisk_ui/theme.py`
- reapplies them after the radio profile loads, so the profile's color scheme and
  empty typeface don't override the theme
- replaces paint methods on Quisk's self-drawn classes (`QuiskButtons`,
  `FrequencyDisplay`, `QuiskText1`, `GraphDisplay`, `Spacer`) and softens the
  band plan strip

To retheme, edit `PALETTE` in `quisk_ui/theme.py`.

## Preview without a radio

```sh
bin/quisk-preview              # interactive window with fake signals
bin/quisk-preview shot.png     # screenshot after ~6 s, then exit
```

The preview uses its own config (`preview/preview_conf.py`) and keeps all state in
`$QUISK_PREVIEW_DIR` (default `/tmp/quisk-ui-preview`). It opens no sound devices,
serial ports or network ports, and never touches `~/quisk_settings.json`.

## Limits

- Tested against Quisk 4.2.51. The patches replace internal methods, so a Quisk
  upgrade can break them. If Quisk fails to start after an upgrade, remove
  `~/.quisk_conf.py` and rerun it to see whether the theme is the cause.
- While installed, the theme overrides the color scheme chosen in Quisk's config
  screen.
- If you edit the band plan in Quisk's config dialog, the strip shows full-strength
  colors until the next restart.
