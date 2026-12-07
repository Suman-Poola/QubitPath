"""Serve web/ at http://localhost:8000 for trying the JavaScript site, with the headers Cloudflare sends (web/_headers)
and no stale browser cache. Usage: python tools/serve_web.py [port]"""

import functools
import http.server
import sys

from web_check import WEB, _Quiet


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(_Quiet, directory=str(WEB)))
    print(f"Serving the site at http://localhost:{port} (Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
