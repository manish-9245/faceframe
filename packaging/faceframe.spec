# Build: pyinstaller packaging/faceframe.spec   (run from the repo root)
import os, sys
ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
from PyInstaller.utils.hooks import collect_all, collect_data_files
datas, binaries, hidden = [(os.path.join(ROOT, "faceframe/web"), "faceframe/web")], [], ["uvicorn.logging", "uvicorn.protocols.http.auto", "uvicorn.protocols.websockets.auto", "uvicorn.lifespan.on"]
for pkg in ("insightface", "onnxruntime", "imageio_ffmpeg", "pillow_heif", "gdown", "sklearn", "cv2", "webview"):
    d, b, h = collect_all(pkg); datas += d; binaries += b; hidden += h
a = Analysis([os.path.join(ROOT, "packaging/entry.py")], pathex=[ROOT], datas=datas, binaries=binaries, hiddenimports=hidden, excludes=["tkinter", "matplotlib", "torch", "tensorflow", "pytest"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="faceframe", console=False, icon=os.path.join(ROOT, "packaging/assets/faceframe.icns"))
coll = COLLECT(exe, a.binaries, a.datas, name="faceframe")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="faceframe.app", icon=os.path.join(ROOT, "packaging/assets/faceframe.icns"), bundle_identifier="dev.buildwithmanish.faceframe",
             info_plist={"CFBundleName": "faceframe", "CFBundleDisplayName": "faceframe", "CFBundleShortVersionString": "0.2.2", "NSHighResolutionCapable": True, "LSMinimumSystemVersion": "12.0",
                         "LSApplicationCategoryType": "public.app-category.photography", "NSHumanReadableCopyright": "MIT License. Made by Manish.",
                         "NSCameraUsageDescription": "faceframe uses the camera only when you tap Find me, to match your face against the gallery on this Mac."})
