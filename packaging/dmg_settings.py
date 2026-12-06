# dmgbuild settings: python -m dmgbuild -s packaging/dmg_settings.py faceframe dist/<name>.dmg
import os
ROOT = os.getcwd()   # run from the repo root
app = os.path.join(ROOT, "dist", "faceframe.app")
files = [app]
symlinks = {"Applications": "/Applications"}
icon = os.path.join(ROOT, "packaging/assets/faceframe.icns")
background = os.path.join(ROOT, "packaging/assets/dmg-bg.png")
format = "UDZO"
window_rect = ((200, 140), (660, 420))
icon_size = 110
text_size = 13
icon_locations = {"faceframe.app": (170, 230), "Applications": (490, 230)}
show_status_bar = False
show_pathbar = False
show_toolbar = False
show_sidebar = False
