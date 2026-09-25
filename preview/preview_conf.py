# Quisk config for previewing the theme without a radio.
#
# Run through bin/quisk-preview, which sets the environment variables below.
# All Quisk state files (settings, log, init, wisdom) go to QUISK_PREVIEW_DIR,
# no sound devices or network ports are opened, and the spectrum is fed
# synthetic signals so the graph and waterfall have something to show.

import os as _os, sys as _sys, math as _math, random as _random, time as _time
import wx as _wx
import _quisk as _QS

_sys.path.insert(0, _os.environ['QUISK_UI_DIR'])
import quisk_ui as _quisk_ui
_quisk_ui.install(globals())

_out = _os.environ['QUISK_PREVIEW_DIR']
settings_file_path = _os.path.join(_out, 'quisk_settings.json')

# Dummy sound-card radio with nothing attached
name_of_sound_capt = ''
name_of_sound_play = ''
microphone_name = ''
hamlib_port = 0
tci_port = 0
sample_rate = 48000
default_screen = _os.environ.get('QUISK_PREVIEW_SCREEN', 'WFall')
window_width = int(_os.environ.get('QUISK_PREVIEW_WIDTH', '1500'))
window_height = int(_os.environ.get('QUISK_PREVIEW_HEIGHT', '900'))

# Start on 20 m with the passband over FT8
bandState['20'] = (14080000, -6000, 'USB')
_wx.CallLater(300, lambda: _wx.GetApp().bandBtnGroup.SetLabel('20', do_cmd=True))

# ---- synthetic spectrum: noise floor, a few SSB voices, some CW carriers
_signals = [	# (position 0..1 across the span, width in bins, peak dB)
  (0.18, 40, -62), (0.31, 3, -58), (0.34, 3, -75), (0.52, 36, -48),
  (0.66, 3, -66), (0.71, 30, -80), (0.84, 3, -70), (0.9, 44, -72),
]
_t0 = _time.time()

def _fake_graph(mode, zoom=1.0, deltaf=0.0):
  n = _wx.GetApp().data_width
  t = _time.time() - _t0
  data = [-118.0 + _random.gauss(0, 2.2) for i in range(n)]
  for k, (pos, width, peak) in enumerate(_signals):
    fade = 0.5 + 0.5 * _math.sin(t * (0.7 + k * 0.3) + k)	# signals come and go
    if width > 5 and fade < 0.25:
      continue
    center = int(pos * n)
    for i in range(max(0, center - width * 2), min(n, center + width * 2)):
      d = (i - center) / float(width)
      level = peak - 6 * (1 - fade) - 30 * d * d + _random.gauss(0, 1.5 if width > 5 else 0.4)
      if level > data[i]:
        data[i] = level
  return tuple(data)

def _fake_smeter():
  return -50 + 14 * _math.sin((_time.time() - _t0) * 1.3)	# about S5 to S9+6

_QS.get_graph = _fake_graph
_QS.get_smeter = _fake_smeter

# ---- optional screenshot, then exit
def _grab():
  app = _wx.GetApp()
  frame = app.main_frame
  w, h = frame.GetClientSize()
  bmp = _wx.Bitmap(w, h)
  mdc = _wx.MemoryDC(bmp)
  mdc.Blit(0, 0, w, h, _wx.ClientDC(frame), 0, 0)
  mdc.SelectObject(_wx.NullBitmap)
  bmp.SaveFile(_os.environ['QUISK_PREVIEW_SHOT'], _wx.BITMAP_TYPE_PNG)
  print('saved', _os.environ['QUISK_PREVIEW_SHOT'])
  _os._exit(0)

if _os.environ.get('QUISK_PREVIEW_SHOT'):
  # Unattended run: log message boxes instead of blocking on them.
  def _no_modal(self):
    print('PREVIEW DIALOG:', self.GetMessage().strip())
    return _wx.ID_OK
  _wx.MessageDialog.ShowModal = _no_modal
  _wx.CallLater(int(float(_os.environ.get('QUISK_PREVIEW_DELAY', '6')) * 1000), _grab)
