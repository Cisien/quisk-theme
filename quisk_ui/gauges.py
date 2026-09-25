"""Arc gauges for transmit power and SWR.

Each gauge is a ring of LED segments over a 220 degree sweep, with a large
center readout and a peak-hold marker.  Data comes from read_tx(), which
knows how to get forward/reflected power from the Hermes-Lite 2 widgets file;
other radios return None and get no gauges.
"""

import math

import wx

from . import theme

P = theme.PALETTE

SWEEP = 220.0				# degrees of arc
START = 90 + SWEEP / 2		# angle of the zero end, measured counterclockwise from 3 o'clock
POWER_SCALES = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 1500)
SWR_LABELS = (1.0, 1.5, 2.0, 3.0, 5.0)


def available(app):
  """True if the radio can report power: the HL2 widgets file with a power calibration."""
  hw = getattr(app, 'Hardware', None)
  bw = getattr(app, 'bottom_widgets', None)
  return hasattr(bw, 'Code2FwdRevWatts') and bool(getattr(hw, 'power_interpolator', None))


def read_tx(app):
  """Return (watts, swr or None) from the hardware, or None if it can't report power."""
  if not available(app):
    return None
  hw = app.Hardware
  bw = app.bottom_widgets
  # The hermes_* readings only exist after the radio's first power report.
  fwd, rev = bw.Code2FwdRevWatts(getattr(hw, 'hermes_fwd_peak', 0), getattr(hw, 'hermes_rev_peak', 0))
  watts = max(0.0, fwd - rev)
  fwd, rev = bw.Code2FwdRevWatts(getattr(hw, 'hermes_fwd_power', 0), getattr(hw, 'hermes_rev_power', 0))
  swr = None
  if fwd >= 0.05:		# same threshold and math as the HL2 widgets file
    gamma = math.sqrt(rev / fwd)
    swr = (1.0 + gamma) / (1.0 - gamma) if gamma < 0.98 else 99.0
  return watts, swr


def _swr_fraction(swr):
  # Reflection coefficient, scaled so SWR 5 is full scale.
  gamma = (swr - 1.0) / (swr + 1.0)
  return min(1.0, gamma / (4.0 / 6.0))


class ArcGauge(wx.Window):
  def __init__(self, parent, kind, size):
    wx.Window.__init__(self, parent, style=wx.NO_BORDER, size=size)
    self.kind = kind		# 'power' or 'swr'
    self.SetMinSize(size)
    self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
    self.Bind(wx.EVT_PAINT, self.OnPaint)
    self.value = None		# watts or SWR; None when idle
    self.shown = 0.0		# smoothed needle fraction
    self.peak = 0.0
    self.full = 5		# power full scale in watts; grows to fit
    h = size[1]
    self.big = wx.Font(max(9, h // 5), wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, theme.FONT_MONO)
    self.small = wx.Font(max(7, h // 12), wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, theme.FONT_UI)

  def SetValue(self, value):
    self.value = value
    if value is None:
      target = 0.0
    elif self.kind == 'power':
      while value > self.full and self.full != POWER_SCALES[-1]:
        self.full = next(s for s in POWER_SCALES if s >= min(value, POWER_SCALES[-1]))
      target = min(1.0, value / float(self.full))
    else:
      target = _swr_fraction(value)
    # Fast attack, slow release, like a real meter ballistic.
    self.shown += (target - self.shown) * (0.7 if target > self.shown else 0.25)
    self.peak = max(target, self.peak - 0.012)
    self.Refresh(False)

  def _zone(self, f):
    if self.kind == 'power':
      return P['signal'] if f < 0.8 else P['accent']
    swr = (1 + f * 4 / 6.0) / (1 - f * 4 / 6.0)
    return P['ok'] if swr <= 1.5 else (P['accent'] if swr <= 2.5 else P['tx'])

  def OnPaint(self, event):
    dc = wx.AutoBufferedPaintDC(self)
    w, h = self.GetClientSize()
    dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    gc.SetBrush(wx.Brush(P['inset']))
    gc.SetPen(wx.Pen(P['border'], 1))
    gc.DrawRoundedRectangle(0.5, 0.5, w - 1.0, h - 1.0, 8.0)
    label_h = h * 0.16
    r = min(w / 2.0 - 8, (h - label_h - 10) / (1 + math.sin(math.radians((SWEEP - 180) / 2))))
    cx, cy = w / 2.0, 6 + r
    idle = self.value is None
    # LED ring
    n = 30
    for i in range(n):
      f = (i + 0.5) / n
      a = math.radians(START - SWEEP * f)
      c, s = math.cos(a), -math.sin(a)
      color = self._zone(f)
      lit = not idle and f <= self.shown
      gc.SetPen(wx.Pen(wx.Colour(color) if lit else _alpha(color, 34), 3))
      gc.StrokeLine(cx + c * (r - 7), cy + s * (r - 7), cx + c * r, cy + s * r)
    # Peak marker, outside the ring
    if not idle and self.peak > 0.01:
      a = math.radians(START - SWEEP * self.peak)
      c, s = math.cos(a), -math.sin(a)
      gc.SetPen(wx.Pen(P['text'], 2))
      gc.StrokeLine(cx + c * (r + 1), cy + s * (r + 1), cx + c * (r + 5), cy + s * (r + 5))
    # Readout
    if idle:
      text = u'—'
    elif self.kind == 'power':
      text = '%.1f' % self.value if self.value < 10 else '%.0f' % self.value
    else:
      text = '%.2f' % self.value if self.value < 10 else '%.0f' % self.value
    gc.SetFont(self.big, wx.Colour(P['text_dim'] if idle else P['text']))
    tw, th = gc.GetTextExtent(text)
    gc.DrawText(text, cx - tw / 2, cy - th * 0.62)
    # Label and scale end
    label = 'PWR' if self.kind == 'power' else 'SWR'
    gc.SetFont(self.small, wx.Colour(P['text_dim']))
    lw, lh = gc.GetTextExtent(label)
    gc.DrawText(label, cx - lw / 2, h - lh - 5)
    end = '%d W' % self.full if self.kind == 'power' else '5'	# SWR full scale is 5:1
    ew, eh = gc.GetTextExtent(end)
    a = math.radians(START - SWEEP)
    gc.DrawText(end, min(w - ew - 6, cx + math.cos(a) * r - ew / 2), h - eh - 5)
    gc.DrawText('0' if self.kind == 'power' else '1', max(6, cx - math.cos(a) * r - 3), h - eh - 5)


def _alpha(c, a):
  c = wx.Colour(c)
  return wx.Colour(c.Red(), c.Green(), c.Blue(), a)


class TxGauges(wx.BoxSizer):
  """Power and SWR gauges side by side, refreshed from read_tx()."""
  def __init__(self, parent, app, height):
    wx.BoxSizer.__init__(self, wx.HORIZONTAL)
    self.app = app
    size = (int(height * 1.3), height)
    self.power = ArcGauge(parent, 'power', size)
    self.swr = ArcGauge(parent, 'swr', size)
    self.Add(self.power, 0, wx.RIGHT, 6)
    self.Add(self.swr, 0)
    self.timer = wx.Timer(self.power)
    self.power.Bind(wx.EVT_TIMER, self.OnTimer)
    self.timer.Start(100)

  def OnTimer(self, event):
    try:
      data = read_tx(self.app)
    except Exception:
      data = None		# a bad reading shows as idle rather than raising every 100 ms
    if data is None or data[0] < 0.05:
      self.power.SetValue(None)
      self.swr.SetValue(None)
    else:
      self.power.SetValue(data[0])
      self.swr.SetValue(data[1])

