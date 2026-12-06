"""`faceframe` / `python -m faceframe`: start the app and open it in your browser."""
import argparse, threading, webbrowser
import uvicorn

def main():
    a = argparse.ArgumentParser(prog="faceframe", description="Sort photos and videos by face, locally.")
    a.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1, this machine only)")
    a.add_argument("--port", type=int, default=8000)
    a.add_argument("--no-open", action="store_true", help="don't open the browser")
    a = a.parse_args()
    if not a.no_open: threading.Timer(1.5, webbrowser.open, [f"http://{'localhost' if a.host in ('127.0.0.1', '0.0.0.0') else a.host}:{a.port}"]).start()
    uvicorn.run("faceframe.server:app", host=a.host, port=a.port, log_level="warning")

if __name__ == "__main__": main()
