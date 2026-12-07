"""Runtime restyling of Quisk's self-drawn widgets.

Quisk draws its buttons, frequency display, S-meter and spectrum itself in
Python, so we can restyle them by replacing drawing methods on the classes
before any widgets are created.  Behavior (events, commands, layout) is left
to Quisk; only painting changes.

install() must run from the user's config file, which Quisk executes inside
App.OnInit before it builds any widgets.
"""

import sys
import wx
import wx.lib.buttons

from . import theme

P = theme.PALETTE


def _colour(c):
  return c if isinstance(c, wx.Colour) else wx.Colour(c)


def _alpha(c, a):
  c = _colour(c)
  return wx.Colour(c.Red(), c.Green(), c.Blue(), a)


def _lighten(c, amount):
  c = _colour(c)
  return wx.Colour(min(255, c.Red() + amount), min(255, c.Green() + amount), min(255, c.Blue() + amount))


def _is_tinted(c):
  """True for a colored fill (a toggled or highlighted state), False for neutral gray."""
  c = _colour(c)
  ch = (c.Red(), c.Green(), c.Blue())
  return max(ch) - min(ch) > 24	# the neutral surfaces differ by ~13


def _vivid(c):
  """Brighten a dim tinted fill into its accent color: #3a2a0c -> amber."""
  c = _colour(c)
  ch = (c.Red(), c.Green(), c.Blue())
  k = 255.0 / max(1, max(ch))
  return wx.Colour(*[min(255, int(v * k)) for v in ch])


def _find_module(*names):
  """Find a loaded module that defines all the given names.

  Quisk is imported both as a package (quisk.quisk) and with its directory on
  sys.path (quisk_widgets, configure), so look modules up by content.
  """
  # Several modules can expose the same names: when Quisk runs from source,
  # quisk.py is __main__ and does "from quisk_widgets import *", so __main__ has
  # copies of the classes but not the runtime globals (button_uline_font,
  # application, ...) that quisk_widgets sets later.  Prefer the module that
  # actually defines the first name.
  for mod in list(sys.modules.values()):
    if mod is None or not all(hasattr(mod, n) for n in names):
      continue
    home = sys.modules.get(getattr(getattr(mod, names[0]), '__module__', None))
    if home is not None and all(hasattr(home, n) for n in names):
      return home
    return mod
  raise ImportError("Quisk module with %s not loaded" % (names,))


# ---------------------------------------------------------------- buttons

def _btn_background(self, dc):
  # Corners outside the rounded rect show the parent, not the button color.
  return wx.Brush(self.GetParent().GetBackgroundColour())


def _btn_bezel(self, dc, x1, y1, x2, y2):
  pass	# no 3D bezel; the rounded fill in DrawLabel is the whole button


def _make_btn_label(qw):
  def DrawLabel(self, dc, width, height, dx=0, dy=0):
    fill = (self.up_brush if self.up else self.down_brush).GetColour()
    active = _is_tinted(fill)
    if getattr(self, '_qui_hover', False) and self.IsEnabled() and self.up:
      fill = _lighten(fill, 10)
    radius = min(5.0, height / 4.0)
    gc = wx.GraphicsContext.Create(dc)
    gc.SetBrush(wx.Brush(fill))
    gc.SetPen(wx.Pen(_lighten(fill, 14) if active else P['border'], 1))
    gc.DrawRoundedRectangle(0.5, 0.5, width - 1.0, height - 1.0, radius)
    if active and self.IsEnabled():		# LED strip along the bottom edge
      gc.SetPen(wx.TRANSPARENT_PEN)
      gc.SetBrush(wx.Brush(_vivid(fill)))
      inset = radius + 2
      gc.DrawRoundedRectangle(inset, height - 4.0, width - 2 * inset, 2.0, 1.0)
    gc.Flush()
    del gc
    # Text: the label, with Quisk's red record dot, shortcut underline and decoration.
    if not self.IsEnabled():
      text_color = self.color_disable
    elif active:
      text_color = _vivid(fill)
    else:
      text_color = self.text_color
    dc.SetFont(self.GetFont())
    label = self.GetLabel()
    tw, th = dc.GetTextExtent(label)
    self.label_width = tw
    x = (width - tw) // 2
    y = (height - th) // 2 - 1
    for part in qw.re.split('(' + u'●' + ')', label):
      dc.SetTextForeground(P['tx'] if part == u'●' and self.IsEnabled() else text_color)
      scut = part.split(self.char_shortcut, 1) if self.char_shortcut else [part]
      if len(scut) == 2:
        dc.DrawText(scut[0], x, y)
        x += dc.GetTextExtent(scut[0])[0]
        dc.SetFont(qw.button_uline_font)
        dc.DrawText(self.char_shortcut, x, y)
        x += dc.GetTextExtent(self.char_shortcut)[0]
        dc.SetFont(self.GetFont())
        dc.DrawText(scut[1], x, y)
        x += dc.GetTextExtent(scut[1])[0]
      else:
        dc.DrawText(part, x, y)
        x += dc.GetTextExtent(part)[0]
    dc.SetTextForeground(text_color)	# DrawGlyphCycle draws with the current color
    if self.decoration and qw.conf.decorate_buttons:
      wd, ht = dc.GetTextExtent(self.decoration)
      dc.DrawText(self.decoration, width - wd * 15 // 10, (height - ht) // 2)
  return DrawLabel


def _make_init_buttons(orig):
  def InitButtons(self, text, text_color=None):
    orig(self, text, text_color)
    self._qui_hover = False
    self.Bind(wx.EVT_ENTER_WINDOW, _on_hover)
    self.Bind(wx.EVT_LEAVE_WINDOW, _on_hover)
  return InitButtons


def _on_hover(event):
  btn = event.GetEventObject()
  btn._qui_hover = event.Entering()
  btn.Refresh()
  event.Skip()


def _bitmap_btn_bezel(self, dc, x1, y1, x2, y2):
  gc = wx.GraphicsContext.Create(dc)
  gc.SetBrush(wx.Brush(P['surface']))
  gc.SetPen(wx.Pen(P['border'], 1))
  gc.DrawRoundedRectangle(0.5, 0.5, x2 - 0.5, y2 - 0.5, 4.0)


# ---------------------------------------------------------------- frequency display

FREQ_SCALE = 1.0	# layouts can ask for a taller frequency display


def _make_freq_init(orig):
  def __init__(self, frame, width, height):
    height = int(height * FREQ_SCALE)
    orig(self, frame, width, height)
    # Same fitting loop as Quisk, but with a monospaced face so digits don't
    # jitter as they change.  GetIndex() measures with this same font, so
    # click-to-tune still lands on the right digit.
    for points in range(30, 6, -1):
      font = wx.Font(points, wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_MEDIUM, False, theme.FONT_MONO)
      self.SetFont(font)
      w, h = self.GetTextExtent('333 444 555 Hz')
      if w < width and h < height - 8:
        break
    self.SetSizeHints(w, h, w * 5, h)
    self.height = h
    self.points = points
    self.border = (height - h) // 2
    self.height_and_border = h + self.border * 2
  return __init__


def _freq_paint(self, event):
  dc = wx.BufferedPaintDC(self)
  width, height = self.GetClientSize()
  if not width or not height:
    return
  dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
  dc.Clear()
  gc = wx.GraphicsContext.Create(dc)
  gc.SetBrush(wx.Brush(self.GetBackgroundColour()))
  gc.SetPen(wx.Pen(P['border'], 1))
  gc.DrawRoundedRectangle(0.5, 0.5, width - 1.0, height - 1.0, 6.0)
  gc.Flush()
  del gc
  label = self.GetLabel()			# "14 074 000 Hz"
  dc.SetFont(self.GetFont())
  tw, th = dc.GetTextExtent(label)
  x = (width - tw) // 2
  y = (height - th) // 2
  digits = label[:-3]
  # MHz and kHz groups bright, the Hz group dimmed, the unit dimmer still.
  fg = self.GetForegroundColour()
  hz = wx.Colour(fg.Red() * 6 // 10, fg.Green() * 6 // 10, fg.Blue() * 6 // 10)
  for text, color in ((digits[:-3], fg), (digits[-3:], hz), (label[-3:], P['text_dim'])):
    dc.SetTextForeground(color)
    dc.DrawText(text, x, y)
    x += dc.GetTextExtent(text)[0]


def _make_freq_clip(conf):
  def Clip(self, clip):
    self.SetBackgroundColour('#3a0d12' if clip else conf.color_freq)
    self.Refresh()
  return Clip


# ---------------------------------------------------------------- text panels and S-meter

S_MAX = 19.0	# meter full scale in S units: S9 + 60 dB


def _make_text_paint(qw):
  def OnPaint(self, event):
    dc = wx.BufferedPaintDC(self)
    width, height = self.GetClientSize()
    if not width or not height:
      return
    dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    gc.SetBrush(wx.Brush(P['inset']))
    gc.SetPen(wx.Pen(P['border'], 1))
    gc.DrawRoundedRectangle(0.5, 0.5, width - 1.0, height - 1.0, 5.0)
    app = qw.application
    s_units = getattr(self, '_qui_s', None)
    if s_units is not None and getattr(app, 'smeter_usage', '') == 'smeter':
      _draw_smeter(self, dc, gc, width, height, s_units)
      return
    gc.Flush()
    del gc
    label = self.GetLabel()
    if not label:
      return
    if self.size_text:
      self._MeasureFont(dc, width - 2, height - 2)
    dc.SetFont(self.GetFont())
    dc.SetTextForeground(self.GetForegroundColour() if self.IsEnabled() else P['text_off'])
    w, h = dc.GetTextExtent(label)
    style = self.GetWindowStyleFlag()
    if style & wx.ALIGN_RIGHT:
      x = width - w - 6
    elif style & wx.ALIGN_CENTER:
      x = (width - w) // 2
    else:
      x = 6
    dc.DrawText(label, x, max(0, (height - h) // 2))
  return OnPaint


def _draw_smeter(self, dc, gc, width, height, s_units):
  # Segmented bar on the left, numeric readout on the right.  Tall meters
  # also get an S-unit scale under the bar.
  scaled = height >= 44
  font = wx.Font(min(18, max(7, height * 4 // 10)), wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL,
      wx.FONTWEIGHT_MEDIUM, False, theme.FONT_MONO)
  dc.SetFont(font)
  if s_units >= 9.5:
    text = 'S9+%d' % int((s_units - 9) * 6 + 0.5)
  else:
    text = 'S%d' % int(s_units + 0.5)
  tw, th = dc.GetTextExtent('S9+60')
  bar_x0 = 10
  bar_x1 = width - tw - 20
  if scaled:
    bar_h = max(6, height * 3 // 10)
    bar_y = height * 2 // 10
  else:
    bar_h = max(4, height - 12)
    bar_y = (height - bar_h) // 2
  seg_w, gap = 3, 1
  nseg = max(1, (bar_x1 - bar_x0) // (seg_w + gap))
  lit = int(nseg * min(s_units, S_MAX) / S_MAX + 0.5)
  s9 = nseg * 9 / S_MAX
  s9_20 = nseg * 12.33 / S_MAX
  gc.SetPen(wx.TRANSPARENT_PEN)
  for i in range(nseg):
    color = P['signal'] if i < s9 else (P['accent'] if i < s9_20 else P['tx'])
    gc.SetBrush(wx.Brush(color if i < lit else _alpha(color, 38)))
    gc.DrawRectangle(bar_x0 + i * (seg_w + gap), bar_y, seg_w, bar_h)
  if scaled:
    small = wx.Font(max(7, height // 7), wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL,
        wx.FONTWEIGHT_NORMAL, False, theme.FONT_MONO)
    span = (nseg * (seg_w + gap)) / S_MAX
    for units, label in ((1, '1'), (3, '3'), (5, '5'), (7, '7'), (9, '9'),
                         (9 + 20 / 6.0, '+20'), (9 + 40 / 6.0, '+40'), (S_MAX, '+60')):
      x = bar_x0 + units * span
      color = P['text_dim'] if units <= 9 else P['tx']
      gc.SetPen(wx.Pen(color, 1))
      gc.StrokeLine(x - 0.5, bar_y + bar_h + 2, x - 0.5, bar_y + bar_h + 5)
      gc.SetFont(small, wx.Colour(color))
      lw, lh = gc.GetTextExtent(label)
      gc.DrawText(label, min(x - lw / 2, bar_x1 - lw), bar_y + bar_h + 6)
  gc.Flush()
  del gc
  dc.SetTextForeground(P['text'])
  w, h = dc.GetTextExtent(text)
  dc.DrawText(text, width - w - 10, (height - h) // 2)


def _make_new_smeter(orig):
  def NewSmeter(self):
    orig(self)
    s = self.smeter_sunits / 6.0 + self.Hardware.correct_smeter
    self.smeter.TextCtrl._qui_s = max(0.0, s)
  return NewSmeter


# ---------------------------------------------------------------- spectrum

def _make_graph_paint(qk):
  def OnPaint(self, event):
    dc = wx.AutoBufferedPaintDC(self)
    width, height = self.GetClientSize()
    gc = wx.GraphicsContext.Create(dc)
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(gc.CreateLinearGradientBrush(0, 0, 0, height, wx.Colour(P['inset']), _lighten(P['inset'], 5)))
    gc.DrawRectangle(0, 0, width, height)
    # Horizontal dB grid
    gc.SetPen(wx.Pen(P['grid'], 1))
    for y in self.parent.y_ticks:
      gc.StrokeLine(0, y + 0.5, width, y + 0.5)
    _draw_passband(self, gc)
    # Trace: soft gradient fill under a crisp line
    if len(self.line) > 1:
      path = gc.CreatePath()
      path.MoveToPoint(self.line[0][0], height)
      for x, y in self.line:
        path.AddLineToPoint(x, y)
      path.AddLineToPoint(self.line[-1][0], height)
      path.CloseSubpath()
      top = min(y for x, y in self.line)
      gc.SetPen(wx.TRANSPARENT_PEN)
      gc.SetBrush(gc.CreateLinearGradientBrush(0, top, 0, height, _alpha(P['signal'], 90), _alpha(P['signal'], 6)))
      gc.FillPath(path)
      line = gc.CreatePath()
      line.MoveToPoint(*self.line[0])
      for x, y in self.line[1:]:
        line.AddLineToPoint(x, y)
      gc.SetPen(wx.Pen(qk.conf.color_graphline, 1))
      gc.SetBrush(wx.TRANSPARENT_BRUSH)
      gc.StrokePath(line)
    # Messages
    y = 4
    for text, color, show in ((self.display_text, qk.conf.color_graph_msg_fg, bool(self.display_text)),
                              (' Tx Inhibit ', P['tx'], qk.application.tx_inhibit)):
      if not show:
        continue
      gc.SetFont(self.font, wx.Colour(color))
      tw, th = gc.GetTextExtent(text)
      gc.SetPen(wx.Pen(P['border'], 1))
      gc.SetBrush(wx.Brush(_alpha(P['bg'], 220)))
      gc.DrawRoundedRectangle(4.5, y + 0.5, tw + 12, th + 6, 4)
      gc.DrawText(text, 10, y + 3)
      y += th + 12
  return OnPaint


def _draw_passband(self, gc):
  # Mirrors GraphDisplay.DrawFilter, but translucent so the trace stays visible.
  parent = self.parent
  h = self.height
  def band(x, w):
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(_alpha(P['signal'], 26)))
    gc.DrawRectangle(x, 0, w, h)
    gc.SetPen(wx.Pen(_alpha(P['signal'], 70), 1))
    gc.StrokeLine(x + 0.5, 0, x + 0.5, h)
    gc.StrokeLine(x + w - 0.5, 0, x + w - 0.5, h)
  if self.tune_rx:		# split: separate Rx and Tx
    x, w, rit = parent.GetFilterDisplayXWR(rx_filters=False)
    band(self.tune_tx + x, w)
    x, w, rit = parent.GetFilterDisplayXWR(rx_filters=True)
    band(self.tune_rx + rit + x, w)
    gc.SetPen(wx.Pen(P['ok'], 1))
    gc.StrokeLine(self.tune_rx + 0.5, 0, self.tune_rx + 0.5, h)
    tune_color = P['tx']
  else:
    x, w, rit = parent.GetFilterDisplayXWR(rx_filters=True)
    band(self.tune_tx + rit + x, w)
    tune_color = P['accent']
  gc.SetPen(wx.Pen(tune_color, 1))
  gc.StrokeLine(self.tune_tx + 0.5, 0, self.tune_tx + 0.5, h)


def _graph_set_tuning(self, tune_tx, tune_rx):
  # Stock code XOR-draws lines onto the window; with a gradient background
  # that leaves streaks, so just repaint.
  self.tune_tx = tune_tx
  self.tune_rx = tune_rx
  self.Refresh()


# ---------------------------------------------------------------- spacer

def _spacer_paint(self, event):
  # A hairline instead of the stock 3D groove between graph and controls.
  dc = wx.PaintDC(self)
  w, h = self.GetClientSize()
  dc.SetBackground(wx.Brush(P['bg']))
  dc.Clear()
  dc.SetPen(wx.Pen(P['border'], 1))
  dc.DrawLine(0, h // 2, w, h // 2)


# ---------------------------------------------------------------- config

def _apply_conf(conf):
  for k, v in theme.conf_values().items():
    setattr(conf, k, v)
  if not getattr(conf, 'quisk_typeface', ''):
    conf.quisk_typeface = theme.FONT_UI


def _mute(color):
  """Blend a band plan color 45% toward the background, as '#RRGGBB'."""
  if not color or color == 'None':
    return color
  c, bg = _colour(color), _colour(P['inset'])
  mix = [int(a * 0.55 + b * 0.45) for a, b in ((c.Red(), bg.Red()), (c.Green(), bg.Green()), (c.Blue(), bg.Blue()))]
  return '#%02X%02X%02X' % tuple(mix)


def _make_update_globals(orig, qw):
  def UpdateGlobals(self):
    orig(self)
    # Soften the band plan strip.  The hover tooltip finds the band segment by
    # reading the pixel color, so the color -> mode table is rebuilt to match.
    app = qw.application
    app.BandPlan = [[freq, _mute(color)] for freq, color in app.BandPlan]
    app.BandPlanC2T = {_mute(color): mode for color, mode in app.BandPlanC2T.items()}
  return UpdateGlobals


def _make_update_conf(orig, conf):
  def UpdateConf(self):
    orig(self)
    _apply_conf(conf)		# the radio's saved settings load after our config file
  return UpdateConf


# ---------------------------------------------------------------- install

_installed = False


def install(conf_globals=None, theme_name='panel'):
  """Apply a theme from theme.THEMES.  Call from the Quisk config file with globals()."""
  global _installed
  theme.select(theme_name)
  if conf_globals is not None:
    conf_globals.update(theme.conf_values())
  if _installed:
    return
  _installed = True
  qw = _find_module('QuiskButtons', 'FrequencyDisplay', 'QuiskText1')
  qk = _find_module('GraphDisplay', 'App', 'WaterfallDisplay')
  cfg = _find_module('Configuration', 'ComboCtrl')
  conf = qw.conf
  _apply_conf(conf)

  qw.QuiskButtons.DrawLabel = _make_btn_label(qw)
  qw.QuiskButtons.InitButtons = _make_init_buttons(qw.QuiskButtons.InitButtons)
  for cls in (qw.QuiskPushbutton, qw.QuiskRepeatbutton, qw.QuiskCheckbutton):
    cls.GetBackgroundBrush = _btn_background
    cls.DrawBezel = _btn_bezel
  qw.QuiskBitmapButton.GetBackgroundBrush = _btn_background
  qw.QuiskBitmapButton.DrawBezel = _bitmap_btn_bezel

  qw.FrequencyDisplay.__init__ = _make_freq_init(qw.FrequencyDisplay.__init__)
  qw.FrequencyDisplay.OnPaint = _freq_paint
  qw.FrequencyDisplay.Clip = _make_freq_clip(conf)
  qw.QuiskText1.OnPaint = _make_text_paint(qw)

  qk.App.NewSmeter = _make_new_smeter(qk.App.NewSmeter)
  qk.GraphDisplay.OnPaint = _make_graph_paint(qk)
  qk.GraphDisplay.SetTuningLine = _graph_set_tuning
  qk.Spacer.OnPaint = _spacer_paint

  cfg.Configuration.UpdateConf = _make_update_conf(cfg.Configuration.UpdateConf, conf)
  cfg.Configuration.UpdateGlobals = _make_update_globals(cfg.Configuration.UpdateGlobals, qw)

  from . import gtk_css
  gtk_css.apply()

  if theme.LAYOUT == 'console':
    from . import layout_console
    layout_console.install(qw, qk, cfg, conf)
