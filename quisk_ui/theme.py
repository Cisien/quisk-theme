"""Design tokens for the Quisk UI themes.

Each theme is a palette of semantic colors plus fonts, a waterfall gradient and
a layout.  Every color Quisk reads from its config (the color_* names) is
derived from the active palette, so retheming means editing a THEMES entry.

Palette roles:
  accent / accent_dim   primary toggles (the dim fill of a checked button)
  signal / signal_dim   spectrum trace, cycle buttons
  alt_dim               adjustable buttons
  ok / ok_dim           receive line, power on
  tx                    transmit line, clipping, errors
  freq                  frequency digits
"""

# Near-black floor so noise reads as texture, navy -> cyan for weak signals,
# amber -> white for strong ones.  Shared by both themes.
WATERFALL_COOL = (
  (  0,   4,   6,  10),
  ( 40,   8,  18,  38),
  ( 80,  10,  48,  96),
  (120,  20,  98, 150),
  (155,  48, 170, 210),
  (185, 150, 220, 200),
  (210, 255, 190,  60),
  (235, 255, 120,  30),
  (255, 255, 250, 240),
)

THEMES = {
  # Restyle only: Quisk's stock layout with graphite panels, amber and cyan.
  'panel': {
    'layout': None,
    'palette': {
      'bg':          '#0e1116',
      'surface':     '#191e26',
      'surface_hi':  '#232a34',
      'card':        '#141920',
      'border':      '#2a323e',
      'inset':       '#07090c',
      'text':        '#d5dce5',
      'text_dim':    '#7c8795',
      'text_off':    '#4a5361',
      'accent':      '#ffb224',
      'accent_dim':  '#3a2a0c',
      'signal':      '#3fd0ff',
      'signal_dim':  '#0e2f3b',
      'alt_dim':     '#271f40',
      'ok':          '#4ade80',
      'ok_dim':      '#11301d',
      'tx':          '#ff5a5f',
      'freq':        '#ffb224',
      'grid':        '#1a212b',
    },
    'waterfall': WATERFALL_COOL,
  },
  # New layout: band ladder, receiver cards, hero frequency bar.  Warm
  # charcoal with signal orange and teal.
  'console': {
    'layout': 'console',
    'palette': {
      'bg':          '#0f0f13',
      'surface':     '#1f1f27',
      'surface_hi':  '#2a2a34',
      'card':        '#17171d',
      'border':      '#2d2d38',
      'inset':       '#08080b',
      'text':        '#e7e7ee',
      'text_dim':    '#8b8b9c',
      'text_off':    '#4d4d5b',
      'accent':      '#ff8a3d',
      'accent_dim':  '#3d2213',
      'signal':      '#5eead4',
      'signal_dim':  '#103430',
      'alt_dim':     '#2c1f40',
      'ok':          '#7ee787',
      'ok_dim':      '#15311c',
      'tx':          '#ff4d6d',
      'freq':        '#f5f5ff',
      'grid':        '#1c1c24',
    },
    'waterfall': WATERFALL_COOL,
  },
}

# The active theme.  select() mutates these in place so modules holding a
# reference to PALETTE see the change.
NAME = 'panel'
PALETTE = dict(THEMES['panel']['palette'])
WATERFALL = WATERFALL_COOL
LAYOUT = None

# Typography.  These faces are installed on this machine; empty string falls
# back to the GTK default.
FONT_UI = 'Noto Sans'
FONT_MONO = 'Noto Sans Mono'


def select(name):
  global NAME, WATERFALL, LAYOUT
  t = THEMES[name]
  NAME = name
  PALETTE.clear()
  PALETTE.update(t['palette'])
  WATERFALL = t['waterfall']
  LAYOUT = t['layout']


def conf_values():
  """All config names this theme sets, for injecting into Quisk's conf."""
  P = PALETTE
  return {
    'color_scheme':       'A',	# 'A' means "use the color_* values as they are"
    'waterfall_palette':  'A',	# 'A' reads waterfallPalette
    'waterfallPalette':   WATERFALL,
    'color_bg':           P['bg'],
    'color_bg_txt':       P['text'],
    'color_graph':        P['inset'],
    'color_config2':      P['surface'],
    'color_gl':           P['grid'],
    'color_graphticks':   P['border'],
    'color_graphline':    P['signal'],
    'color_graphlabels':  P['text_dim'],
    'color_btn':          P['surface'],
    'color_check_btn':    P['accent_dim'],
    'color_cycle_btn':    P['signal_dim'],
    'color_adjust_btn':   P['alt_dim'],
    'color_test':         '#3d1420',
    'color_freq':         P['inset'],
    'color_freq_txt':     P['freq'],
    'color_entry':        P['inset'],
    'color_entry_txt':    P['text'],
    'color_enable':       P['text'],
    'color_disable':      P['text_off'],
    'color_popchoice':    P['accent'],
    'color_bandwidth':    P['signal_dim'],
    'color_txline':       P['tx'],
    'color_rxline':       P['ok'],
    'color_graph_msg_fg': P['accent'],
    'color_graph_msg_bg': P['inset'],
    'color_onoff':        P['ok_dim'],
    'color_onoff_text':   P['ok'],
  }
