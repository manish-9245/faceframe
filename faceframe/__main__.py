"""`faceframe` / `python -m faceframe`: start the app and open it in your browser."""
import argparse, multiprocessing, socket, sys, threading, webbrowser
import uvicorn

def main():
    multiprocessing.freeze_support()   # needed by the packaged app: pool workers re-launch the executable
    if len(sys.argv) > 2 and sys.argv[1] == "--run-pipeline":   # internal: the packaged app runs jobs as itself
        from .pipeline import cli; return cli(sys.argv[2:])
    a = argparse.ArgumentParser(prog="faceframe", description="Sort photos and videos by face, locally.")
    a.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1, this machine only)")
    a.add_argument("--port", type=int, default=8000)
    a.add_argument("--no-open", action="store_true", help="don't open the browser")
    a = a.parse_args()
    for _ in range(20):   # port busy (an older copy, or another app)? use the next free one
        with socket.socket() as t:
            if t.connect_ex(("127.0.0.1", a.port)) != 0: break
        a.port += 1
    if not a.no_open: threading.Timer(1.5, webbrowser.open, [f"http://{'localhost' if a.host in ('127.0.0.1', '0.0.0.0') else a.host}:{a.port}"]).start()
    from .server import app
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")

if __name__ == "__main__": main()
