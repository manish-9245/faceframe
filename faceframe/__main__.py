"""`faceframe` / `python -m faceframe`: start the app. The packaged Mac app opens a native window; pip installs open your browser."""
import argparse, atexit, multiprocessing, socket, sys, threading, time, webbrowser
import uvicorn

def _stop_running_jobs():
    """Closing the window quits the app, so don't leave scans running invisibly in the background."""
    from . import server
    for d in (server.HOME / "jobs").glob("*"):
        try:
            if server.read_job(d).get("status") == "running": server.cancel(d.name)
        except Exception: pass

def _window(url, srv):
    import webview
    webview.settings["ALLOW_DOWNLOADS"] = True
    atexit.register(_stop_running_jobs)   # Cmd+Q and Dock > Quit skip the code after webview.start()
    webview.create_window("faceframe", url, width=1320, height=880, min_size=(940, 620), background_color="#0e0e10")
    webview.start()   # blocks until the window is closed
    _stop_running_jobs(); srv.should_exit = True

def main():
    multiprocessing.freeze_support()   # needed by the packaged app: pool workers re-launch the executable
    if len(sys.argv) > 2 and sys.argv[1] == "--run-pipeline":   # internal: the packaged app runs jobs as itself
        from .pipeline import cli; return cli(sys.argv[2:])
    a = argparse.ArgumentParser(prog="faceframe", description="Sort photos and videos by face, locally.")
    a.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1, this machine only)")
    a.add_argument("--port", type=int, default=8000)
    a.add_argument("--no-open", action="store_true", help="don't open a window or the browser")
    a.add_argument("--window", action="store_true", help="use a native window (needs: pip install 'faceframe[app]'; the packaged Mac app does this by default)")
    a.add_argument("--browser", action="store_true", help="open the browser even in the packaged app")
    a = a.parse_args()
    for _ in range(20):   # port busy (an older copy, or another app)? use the next free one
        with socket.socket() as t:
            if t.connect_ex(("127.0.0.1", a.port)) != 0: break
        a.port += 1
    from . import server
    from .server import app
    if a.host in ("127.0.0.1", "localhost", "::1"): server.ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
    srv = uvicorn.Server(uvicorn.Config(app, host=a.host, port=a.port, log_level="warning"))
    url = f"http://{'localhost' if a.host in ('127.0.0.1', '0.0.0.0') else a.host}:{a.port}"
    native = not a.no_open and not a.browser and (a.window or getattr(sys, "frozen", False))
    if native:
        try: import webview  # noqa: F401
        except ImportError: native = False
    if native:
        threading.Thread(target=srv.run, daemon=True).start()
        while not srv.started: time.sleep(0.05)
        return _window(url, srv)
    if not a.no_open: threading.Timer(1.5, webbrowser.open, [url]).start()
    srv.run()

if __name__ == "__main__": main()
