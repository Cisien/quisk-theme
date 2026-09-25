# Quisk config file that loads the quisk-ui theme.
#
# Install by copying (or symlinking) this file to ~/.quisk_conf.py.  Quisk runs
# it at startup; the names below start with "_" so Quisk does not copy them into
# its configuration.

import sys as _sys

_QUISK_UI_DIR = '/home/cisien/src/quisk-ui'
_THEME = 'console'		# 'panel' (stock layout, restyled) or 'console' (new layout)

if _QUISK_UI_DIR not in _sys.path:
  _sys.path.insert(0, _QUISK_UI_DIR)

import quisk_ui as _quisk_ui
_quisk_ui.install(globals(), _THEME)
