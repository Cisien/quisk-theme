"""Design tokens for the Quisk UI theme.

Every color Quisk reads from its config (the color_* names) is derived from the
small palette below, so retheming means editing PALETTE and nothing else.
"""

# Core palette: graphite panels, amber "rig display" accent, cyan spectrum.
PALETTE = {
  'bg':          '#0e1116',	# window background
  'surface':     '#191e26',	# buttons, raised panels
  'surface_hi':  '#232a34',	# hover / pressed
  'border':      '#2a323e',	# hairlines around panels
  'inset':       '#07090c',	# recessed displays (frequency, meters, graph)
  'text':        '#d5dce5',
  'text_dim':    '#7c8795',
  'text_off':    '#4a5361',	# disabled
  'amber':       '#ffb224',	# frequency digits, primary toggles
  'amber_dim':   '#3a2a0c',	# toggled button fill
  'cyan':        '#3fd0ff',	# spectrum trace, cycle buttons
  'cyan_dim':    '#0e2f3b',
  'violet_dim':  '#271f40',	# adjustable buttons
  'green':       '#4ade80',	# rx line, power on
  'green_dim':   '#11301d',
  'red':         '#ff5a5f',	# tx line, clip, errors
  'grid':        '#1a212b',
}

# Typography.  These faces are installed on this machine; empty string falls
# back to the GTK default.
FONT_UI = 'Noto Sans'
FONT_MONO = 'Noto Sans Mono'

P = PALETTE

# Quisk config names -> values.  These are the exact names Quisk reads.
CONF_COLORS = {
  'color_bg':           P['bg'],
  'color_bg_txt':       P['text'],
  'color_graph':        P['inset'],
  'color_config2':      P['surface'],
  'color_gl':           P['grid'],
  'color_graphticks':   P['border'],
  'color_graphline':    P['cyan'],
  'color_graphlabels':  P['text_dim'],
  'color_btn':          P['surface'],
  'color_check_btn':    P['amber_dim'],
  'color_cycle_btn':    P['cyan_dim'],
  'color_adjust_btn':   P['violet_dim'],
  'color_test':         '#3d1420',
  'color_freq':         P['inset'],
  'color_freq_txt':     P['amber'],
  'color_entry':        P['inset'],
  'color_entry_txt':    P['text'],
  'color_enable':       P['text'],
  'color_disable':      P['text_off'],
  'color_popchoice':    P['amber'],
  'color_bandwidth':    '#15313d',
  'color_txline':       P['red'],
  'color_rxline':       P['green'],
  'color_graph_msg_fg': P['amber'],
  'color_graph_msg_bg': P['inset'],
  'color_onoff':        P['green_dim'],
  'color_onoff_text':   P['green'],
}

# Waterfall: (level 0-255, r, g, b).  Near-black floor so the noise reads as
# texture, then navy -> cyan for weak signals and amber -> white for strong ones.
WATERFALL = (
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


def conf_values():
  """All config names this theme sets, for injecting into Quisk's conf."""
  d = dict(CONF_COLORS)
  d['color_scheme'] = 'A'		# 'A' means "use the color_* values as they are"
  d['waterfall_palette'] = 'A'	# 'A' reads waterfallPalette below
  d['waterfallPalette'] = WATERFALL
  return d
