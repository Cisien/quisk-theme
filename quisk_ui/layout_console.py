"""Console layout: a different arrangement of Quisk's own controls.

    +-----------------------------------------------------------------------+
    | (On) 14 074 000 Hz  USB 2.8 kHz 20 m  [S-meter] (PWR) (SWR) entry/RIT |  hero
    +------+-------------------------------------------------+--------------+
    | BAND |                                                 | MODE         |
    |  80  |              spectrum / waterfall               | FILTER       |
    |  60  |                                                 | RECEIVE      |
    |  ..  |                                                 | TRANSMIT     |
    |  ^ v |                                                 | LEVELS       |
    +------+-------------------------------------------------+--------------+
    | VIEW  | MEMORY | FAVORITES | RECORD | MORE                            |  dock
    | RADIO (hardware widgets, e.g. Hermes-Lite PS/ATU/LNA)                 |
    +-----------------------------------------------------------------------+

Quisk builds its controls into one grid; after it has built them (and before
the window is shown) we move each control into a card.  The controls are
Quisk's own objects, so their commands, shortcuts, MIDI and remote control
all keep working.  Anything we don't recognize lands in the dock, so nothing
is lost when Quisk or the hardware adds a control.
"""

import time
import traceback

import wx

from . import gauges, skin, theme

P = theme.PALETTE

GAP = 8			# space between regions
LEFT_W = 84		# band ladder card width
RIGHT_W = 312		# receiver cards width
RESERVE = LEFT_W + RIGHT_W + 4 * GAP	# width taken from the graph

RX_NAMES = {'AGC', 'Sqlch', 'NB', 'NR2', 'Notch', 'Mute', 'RfGain', 'ANF', 'NR'}
TX_NAMES = {'Spot', 'Split', 'FDX', 'PTT', 'VOX', 'IMD', 'Tune', 'Mic'}


def install(qw, qk, cfg, conf):
  skin.FREQ_SCALE = 2.0
  cfg.Configuration.UpdateConf = _make_update_conf(cfg.Configuration.UpdateConf, conf)
  qk.App.OpenSound = _make_open_sound(qk.App.OpenSound, qw, qk, conf)


# ---------------------------------------------------------------- reserve width

def _make_update_conf(orig, conf):
  def UpdateConf(self):
    orig(self)
    # Quisk fixes the graph width from the window size before building
    # anything, so make the graph narrower by the width of the side rails.
    # conf is never saved, so this doesn't accumulate across restarts; the
    # guard handles a config-file radio where settings don't reset the value.
    prev = getattr(conf, '_qui_reserved', None)
    if prev and getattr(conf, prev[0]) == prev[2]:
      setattr(conf, prev[0], prev[1])
    if conf.window_width > 0:
      conf._qui_total_width = conf.window_width
      new = conf.window_width - RESERVE
      conf._qui_reserved = ('window_width', conf.window_width, new)
      conf.window_width = new
    else:
      conf._qui_total_width = None
      screen_w = wx.Display().GetGeometry()[2]
      new = conf.graph_width - float(RESERVE) / screen_w
      conf._qui_reserved = ('graph_width', conf.graph_width, new)
      conf.graph_width = new
  return UpdateConf


def _make_open_sound(orig, qw, qk, conf):
  def OpenSound(self):
    # Runs after every control exists and before the window is shown.
    try:
      _build(self, qw, qk, conf)
    except Exception:
      traceback.print_exc()		# a layout bug must not keep the radio from starting
    return orig(self)
  return OpenSound


# ---------------------------------------------------------------- cards

def _title_font(size=8):
  return wx.Font(size, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, theme.FONT_UI)


class Card(wx.Panel):
  """A rounded panel with a small spaced-caps title."""
  def __init__(self, parent, title='', pad=8):
    wx.Panel.__init__(self, parent, style=wx.NO_BORDER | wx.TAB_TRAVERSAL)
    self.title = title.upper()
    self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
    self.SetBackgroundColour(P['card'])
    self.SetForegroundColour(P['text'])
    self.Bind(wx.EVT_PAINT, self.OnPaint)
    self.font = _title_font()
    head = self.GetTextExtent('X')[1] + 12 if title else pad
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.AddSpacer(head)
    self.body = wx.BoxSizer(wx.VERTICAL)
    outer.Add(self.body, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, pad)
    self.SetSizer(outer)

  def adopt(self, obj):
    """Move a Quisk control (window or sizer of windows) into this card."""
    for w in _windows(obj):
      w.Reparent(self)
    return obj

  def OnPaint(self, event):
    dc = wx.AutoBufferedPaintDC(self)
    w, h = self.GetClientSize()
    dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    gc.SetBrush(wx.Brush(P['card']))
    gc.SetPen(wx.Pen(P['border'], 1))
    gc.DrawRoundedRectangle(0.5, 0.5, w - 1.0, h - 1.0, 8.0)
    if self.title:
      gc.SetPen(wx.TRANSPARENT_PEN)
      gc.SetBrush(wx.Brush(P['accent']))
      gc.DrawRoundedRectangle(10, 10, 3, 9, 1.5)
      gc.SetFont(self.font, wx.Colour(P['text_dim']))
      x = 19.0
      for ch in self.title:		# letter-spaced caps
        gc.DrawText(ch, x, 7)
        x += gc.GetTextExtent(ch)[0] + 1.6


class InfoStrip(wx.Window):
  """Mode, bandwidth, band, split, RX/TX state and UTC time, for the hero bar."""
  def __init__(self, parent, app, qk):
    wx.Window.__init__(self, parent, style=wx.NO_BORDER)
    self.app = app
    self.qs = qk.QS
    self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
    self.SetMinSize((260, -1))
    self.big = wx.Font(20, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, theme.FONT_UI)
    self.mid = wx.Font(12, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL, False, theme.FONT_UI)
    self.mono = wx.Font(11, wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL, False, theme.FONT_MONO)
    self.pill = _title_font(8)
    self.state = None
    self.Bind(wx.EVT_PAINT, self.OnPaint)
    self.timer = wx.Timer(self)
    self.Bind(wx.EVT_TIMER, self.OnTimer)
    self.timer.Start(250)

  def _state(self):
    app = self.app
    try:
      tx = bool(self.qs.is_key_down())
    except Exception:
      tx = False
    bw = getattr(app, 'filter_bandwidth', 0) or 0
    bw = '%.1f kHz' % (bw / 1000.0) if bw >= 1000 else '%d Hz' % bw
    band = str(getattr(app, 'lastBand', ''))
    if band.isdigit():
      band += ' m'
    return (getattr(app, 'mode', ''), bw, band, bool(getattr(app, 'split_rxtx', False)), tx,
            time.strftime('%H:%M:%S', time.gmtime()))

  def OnTimer(self, event):
    state = self._state()
    if state != self.state:
      self.state = state
      self.Refresh(False)

  def OnPaint(self, event):
    dc = wx.AutoBufferedPaintDC(self)
    w, h = self.GetClientSize()
    dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
    dc.Clear()
    if self.state is None:
      self.state = self._state()
    mode, bw, band, split, tx, utc = self.state
    gc = wx.GraphicsContext.Create(dc)
    # Row 1: mode, bandwidth, band
    gc.SetFont(self.big, wx.Colour(P['accent']))
    mw, mh = gc.GetTextExtent(mode)
    y1 = h / 2.0 - mh + 2
    gc.DrawText(mode, 4, y1)
    x = 4 + mw + 14
    gc.SetFont(self.mid, wx.Colour(P['text']))
    tw, th = gc.GetTextExtent(bw)
    gc.DrawText(bw, x, y1 + mh - th - 3)
    x += tw + 14
    gc.SetFont(self.mid, wx.Colour(P['text_dim']))
    gc.DrawText(band, x, y1 + mh - th - 3)
    # Row 2: RX/TX pill, split pill, UTC clock
    y2 = h / 2.0 + 6
    x = 4
    for text, fg, bg, show in (('TX' if tx else 'RX', P['bg'] if tx else P['ok'], P['tx'] if tx else P['ok_dim'], True),
                               ('SPLIT', P['accent'], P['accent_dim'], split)):
      if not show:
        continue
      gc.SetFont(self.pill, wx.Colour(fg))
      pw, ph = gc.GetTextExtent(text)
      gc.SetPen(wx.TRANSPARENT_PEN)
      gc.SetBrush(wx.Brush(bg))
      gc.DrawRoundedRectangle(x, y2, pw + 16, ph + 6, (ph + 6) / 2.0)
      gc.DrawText(text, x + 8, y2 + 3)
      x += pw + 24
    gc.SetFont(self.mono, wx.Colour(P['text_dim']))
    gc.DrawText(utc + ' UTC', x + 2, y2 + 1)


# ---------------------------------------------------------------- classify

def _windows(obj):
  if isinstance(obj, wx.Window):
    return [obj]
  out = []
  for c in obj.GetChildren():
    if c.IsWindow():
      out.append(c.GetWindow())
    elif c.IsSizer():
      out += _windows(c.GetSizer())
  return out


def _is_in(obj, seq):
  return any(obj is x for x in seq)


def _classify(app, qw, row, obj):
  """Return (region, key) for one item from Quisk's control grid."""
  if obj is app.freqDisplay:
    return 'hero', 'freq'
  sliders = [getattr(app, n, None) for n in ('sliderVol', 'sliderSto', 'ritScale', 'sliderYs', 'sliderYz', 'sliderZo')]
  if _is_in(obj, [s for s in sliders if s is not None]):
    return 'levels', None
  if row >= app.widget_row:
    return 'radio', None		# hardware widgets from the widgets file
  wins = _windows(obj)
  if any(isinstance(w, qw.QuiskText1) for w in wins):
    return 'hero', 'smeter'
  if any(isinstance(w, wx.TextCtrl) for w in wins):
    return 'hero', 'entry'
  btns = [w for w in wins if isinstance(w, qw.QuiskButtons)]
  if not btns:
    return 'more', None
  b = btns[0]
  label = b.GetLabel()
  name = b.idName or ''
  if not label.strip() and not name.strip():
    return 'hidden', None		# grid placeholders
  if b is getattr(app, 'ritButton', None):
    return 'hero', 'rit'
  if name == 'On':
    return 'hero', 'on'
  if isinstance(b, qw.QuiskRepeatbutton):
    return 'bandstep', None
  if _is_in(b, app.bandBtnGroup.GetButtons()):
    return 'bands', None
  if _is_in(b, app.modeButns.GetButtons()):
    return 'mode', None if label.strip() else 'hidden'
  if _is_in(b, app.screenBtnGroup.GetButtons()):
    return 'view', None
  if name.startswith('Filter'):
    return 'filter', None
  word = (name or label).split()[0]
  if word in RX_NAMES:
    return 'rx', None
  if word in TX_NAMES:
    return 'tx', None
  if u'Ⓜ' in label:
    return 'memory', None
  if u'★' in label:
    return 'favorites', None
  if u'●' in label or u'►' in label:
    return 'record', None
  return 'more', None


# ---------------------------------------------------------------- build

def _grid(card, objs, cols, flag=wx.EXPAND):
  g = wx.GridSizer(0, cols, 6, 6)
  for o in objs:
    g.Add(card.adopt(o), 0, flag)
  card.body.Add(g, 0, wx.EXPAND)
  return card


def _row(card, objs, stretch='all'):
  """Lay objs out in a row.  stretch='all' shares extra width equally (for
  similar items like buttons); stretch='sliders' gives it only to sliders.

  A BoxSizer's minimum is the largest min/proportion ratio times the total
  proportion, so equal proportions on items of very different widths (the
  HL2 widgets) blow the row up to the widest item times the item count.
  """
  r = wx.BoxSizer(wx.HORIZONTAL)
  for i, o in enumerate(objs):
    if stretch == 'all':
      prop = 1
    else:
      prop = 1 if any(isinstance(w, wx.Slider) for w in _windows(o)) else 0
    r.Add(card.adopt(o), prop, wx.EXPAND | (wx.LEFT if i else 0), 6)
  card.body.Add(r, 0, wx.EXPAND)
  return card


def _build(app, qw, qk, conf):
  frame = app.main_frame
  vb = app.vertBox
  gbs = app.gbs
  frame.SetBackgroundColour(P['bg'])

  # Sort the grid contents into regions, keeping grid order within each.
  regions = {}
  hero = {}
  items = []
  for item in gbs.GetChildren():
    obj = item.GetWindow() or item.GetSizer()
    if obj is not None:
      pos = item.GetPos()
      items.append((pos.GetRow(), pos.GetCol(), obj))
  items.sort(key=lambda t: (t[0], t[1]))
  for row, col, obj in items:
    region, key = _classify(app, qw, row, obj)
    if key == 'hidden':
      region = 'hidden'
    if region == 'hero':
      hero[key] = obj
    else:
      regions.setdefault(region, []).append(obj)
  # Create the new widgets and run every check that can fail before moving
  # anything: if this raises, Quisk's own layout is still intact.
  fd = hero.get('freq')
  meter_h = fd.height_and_border if fd is not None else 60
  bar = Card(frame, pad=8)
  try:
    info = InfoStrip(bar, app, qk)
    tx_gauges = gauges.TxGauges(bar, app, meter_h) if gauges.available(app) else None
  except Exception:
    bar.Destroy()
    raise

  # From here on we only move and size existing widgets.
  for row, col, obj in items:
    gbs.Detach(obj)
  for obj in regions.pop('hidden', []):
    for w in _windows(obj):
      w.Hide()

  # Take the screens out of Quisk's vertical box; drop the old divider.
  screens = []
  for c in list(vb.GetChildren()):
    w = c.GetWindow()
    if w is not None and not isinstance(w, qk.Spacer):
      screens.append((w, c.GetProportion()))
  for c in list(vb.GetChildren()):
    w = c.GetWindow()
    if isinstance(w, qk.Spacer):
      w.Hide()
  vb.Detach(gbs)
  vb.Clear(False)

  # ---- hero bar
  row = wx.BoxSizer(wx.HORIZONTAL)
  if 'on' in hero:
    row.Add(bar.adopt(hero['on']), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
  if fd is not None:
    row.Add(bar.adopt(fd), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 16)
  row.Add(info, 1, wx.EXPAND | wx.RIGHT, 12)
  if 'smeter' in hero:		# instrument cluster: S-meter, then power and SWR when the radio reports them
    app.smeter.TextCtrl.SetSizeHints(330, meter_h, 330, meter_h)
    row.Add(bar.adopt(hero['smeter']), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
  if tx_gauges is not None:
    row.Add(tx_gauges, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
  for w in _windows(hero.get('entry', wx.BoxSizer())):
    if isinstance(w, wx.TextCtrl):
      w.SetHint(u'MHz \u00b7 14.074')	# Quisk reads "14.074" as MHz, "14074000" as Hz
  side = wx.BoxSizer(wx.VERTICAL)
  for key in ('entry', 'rit'):
    if key in hero:
      side.Add(bar.adopt(hero[key]), 0, wx.EXPAND | wx.TOP, 4)
  side.SetMinSize((140, -1))
  row.Add(side, 0, wx.ALIGN_CENTER_VERTICAL)
  bar.body.Add(row, 1, wx.EXPAND)

  # ---- band ladder
  left = Card(frame, 'Band')
  left.SetMinSize((LEFT_W, -1))
  for b in regions.pop('bands', []):
    left.body.Add(left.adopt(b), 0, wx.EXPAND | wx.BOTTOM, 5)
  left.body.AddStretchSpacer(1)
  for b in regions.pop('bandstep', []):
    left.body.Add(left.adopt(b), 0, wx.EXPAND | wx.TOP, 5)

  # ---- receiver cards
  right = wx.BoxSizer(wx.VERTICAL)
  for region, title, cols in (('mode', 'Mode', 3), ('filter', 'Filter', 3), ('rx', 'Receive', 3), ('tx', 'Transmit', 3)):
    objs = regions.pop(region, [])
    if objs:
      card = _grid(Card(frame, title), objs, cols)
      card.SetMinSize((RIGHT_W, -1))
      right.Add(card, 0, wx.EXPAND | wx.BOTTOM, GAP)
  levels = regions.pop('levels', [])
  if levels:
    card = Card(frame, 'Levels')
    r = wx.BoxSizer(wx.HORIZONTAL)
    for s in levels:
      r.Add(card.adopt(s), 1, wx.EXPAND)
    card.body.Add(r, 1, wx.EXPAND)
    card.SetMinSize((RIGHT_W, 150))
    right.Add(card, 1, wx.EXPAND)

  # ---- middle: ladder | screens | cards
  center = wx.BoxSizer(wx.VERTICAL)
  for w, prop in screens:
    center.Add(w, prop, wx.EXPAND)
  middle = wx.BoxSizer(wx.HORIZONTAL)
  # The screens have a fixed width (Quisk sizes the FFT at startup), so the
  # center never stretches; any extra window width goes to the cards instead
  # of leaving an empty strip beside the waterfall.
  middle.Add(left, 0, wx.EXPAND | wx.RIGHT, GAP)
  middle.Add(center, 0, wx.EXPAND | wx.RIGHT, GAP)
  middle.Add(right, 1, wx.EXPAND)

  # ---- dock
  dock = wx.BoxSizer(wx.VERTICAL)
  top = wx.BoxSizer(wx.HORIZONTAL)
  # Only View stretches: a BoxSizer's minimum is the largest min/proportion
  # ratio times the total proportion, so extra proportions inflate the width.
  for region, title, grow in (('view', 'View', 1), ('memory', 'Memory', 0), ('favorites', 'Favorites', 0),
                              ('record', 'Record', 0), ('more', 'More', 0)):
    objs = regions.pop(region, [])
    if objs:
      top.Add(_row(Card(frame, title), objs), grow, wx.EXPAND | wx.RIGHT, GAP)
  dock.Add(top, 0, wx.EXPAND)
  radio = regions.pop('radio', [])
  if radio:
    dock.Add(_row(Card(frame, 'Radio'), radio, stretch='sliders'), 0, wx.EXPAND | wx.TOP, GAP)
  for region, objs in regions.items():		# nothing should be left; keep it visible if so
    print('quisk-ui: unplaced controls in', region)
    dock.Add(_row(Card(frame, region), objs, stretch='sliders'), 0, wx.EXPAND | wx.TOP, GAP)

  vb.Add(bar, 0, wx.EXPAND | wx.ALL, GAP)
  vb.Add(middle, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, GAP)
  vb.Add(dock, 0, wx.EXPAND | wx.ALL, GAP)

  # ---- window size: the graph plus the rails, at least the controls' height
  frame.SetMinSize((-1, -1))
  frame.SetMaxSize((-1, -1))
  min_w, min_h = vb.CalcMin()
  total = getattr(conf, '_qui_total_width', None)
  if total and min_w > total:
    print('quisk-ui: controls need %d px, wider than window_width %d' % (min_w, total))
  width = max(min_w, total or 0)
  height = max(min_h, conf.window_height if conf.window_height > 0 else app.screen_height * 6 // 10)
  frame.SetMinClientSize((width, min_h))
  if total:
    frame.SetMaxClientSize((width, -1))
  frame.SetClientSize((width, height))
  frame.Layout()
