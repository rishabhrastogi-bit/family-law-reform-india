#!/usr/bin/env python3
"""Look at the site on this computer before it goes live.

    python3 scripts/preview.py           then open http://127.0.0.1:8765/
    python3 scripts/preview.py --phone   also lets a phone on the same Wi-Fi open it

It behaves like the live site: addresses without .html work, a wrong address shows the
404 page, and a form goes to the thank-you page. Nothing is sent or saved. Ctrl+C stops it.
"""
import argparse
import http.server
import os
import socket
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIDDEN = ("/content/", "/scripts/", "/.", "/CLAUDE.md")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def send_head(self):
        path = urllib.parse.urlsplit(self.path).path
        rel = urllib.parse.unquote(path).lstrip("/")
        full = os.path.normpath(os.path.join(ROOT, rel))
        if path != "/" and "." not in os.path.basename(path) and os.path.isfile(full + ".html"):
            self.path = self.path.replace(path, path + ".html", 1)
        elif path != "/" and (path.startswith(HIDDEN) or not os.path.isfile(full)):
            return self.not_found()
        return super().send_head()

    def not_found(self):
        with open(os.path.join(ROOT, "404.html"), "rb") as f:
            body = f.read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
        return None

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.send_response(303)
        self.send_header("Location", "/thanks")
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser(description="Preview the FLRN website on this computer.")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--phone", action="store_true", help="let phones on the same Wi-Fi open it")
    a = ap.parse_args()
    server = http.server.ThreadingHTTPServer(("0.0.0.0" if a.phone else "127.0.0.1", a.port), Handler)
    print("On this computer: http://127.0.0.1:%d/" % a.port)
    if a.phone:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            print("On your phone:    http://%s:%d/" % (s.getsockname()[0], a.port))
        finally:
            s.close()
    print("Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
