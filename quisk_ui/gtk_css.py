"""Theme GTK's native widgets (sliders, text entry) to match the palette.

wxPython on Linux draws wx.Slider and wx.TextCtrl with GTK 3, which takes CSS
at runtime.  wxPython doesn't expose that API, so call libgtk through ctypes.
Does nothing on other platforms or if GTK can't be loaded.
"""

import ctypes
import sys

import wx

from . import theme

GTK_STYLE_PROVIDER_PRIORITY_APPLICATION = 600


def _css():
  P = theme.PALETTE
  return """
scale trough { background-color: %(surface_hi)s; border: none; min-width: 4px; min-height: 4px; }
scale highlight { background-color: %(accent)s; border: none; }
scale slider { background-color: %(text)s; border: 2px solid %(card)s; box-shadow: none;
               min-width: 14px; min-height: 14px; }
scale slider:hover { background-color: %(accent)s; }
entry { background-color: %(inset)s; color: %(text)s; border: 1px solid %(border)s;
        border-radius: 5px; box-shadow: none; caret-color: %(accent)s; }
entry:focus { border-color: %(accent)s; }
entry selection { background-color: %(accent_dim)s; color: %(text)s; }
""" % P


def apply():
  if not wx.Platform == '__WXGTK__' or 'gtk3' not in wx.version():
    return
  try:
    gtk = ctypes.CDLL('libgtk-3.so.0')
    gdk = ctypes.CDLL('libgdk-3.so.0')
    gtk.gtk_css_provider_new.restype = ctypes.c_void_p
    gtk.gtk_css_provider_load_from_data.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_ssize_t, ctypes.c_void_p]
    gdk.gdk_screen_get_default.restype = ctypes.c_void_p
    gtk.gtk_style_context_add_provider_for_screen.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
    css = _css().encode('utf-8')
    provider = gtk.gtk_css_provider_new()
    gtk.gtk_css_provider_load_from_data(provider, css, len(css), None)
    gtk.gtk_style_context_add_provider_for_screen(gdk.gdk_screen_get_default(), provider,
        GTK_STYLE_PROVIDER_PRIORITY_APPLICATION)
  except Exception as e:
    print('quisk-ui: GTK styling skipped:', e, file=sys.stderr)
