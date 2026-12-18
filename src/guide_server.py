"""Serve the built user guide to the browser from this computer only (127.0.0.1).

Some browsers and managed university PCs download a local .html file, or block file:// pages, instead of
showing them. A page served over http://127.0.0.1 is always shown, and a #section in its address works
without a forwarding page. The server listens on this computer only, serves only the help folder, and stops
with the app. If it cannot start, the guide opens as local files, and the online guide is the last resort.
"""

import functools
import http.server
import socket
import threading
from pathlib import Path
from urllib.parse import quote

ONLINE = 'https://github.com/MAHanafy/ADELA/blob/main/docs/guide/'
# The same port each time when it is free, so a guide tab left open works again once ADELA is reopened.
PORT = 51735

_servers = {}
_lock = threading.Lock()


class _Server(http.server.ThreadingHTTPServer):
    # Never share a port. Python's HTTP server asks for SO_REUSEADDR, which on Windows lets a second server
    # bind a port that is already in use; the old server would then answer with another folder's pages.
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):  # Windows only
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # the app has its own log; requests are not worth recording
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')  # a rebuilt page is never served stale
        super().end_headers()


def start(folder):
    """Start (once per folder) and return the base address, such as http://127.0.0.1:50123/."""
    folder = str(Path(folder).resolve())
    with _lock:
        server = _servers.get(folder)
        if server is None:
            handler = functools.partial(_Quiet, directory=folder)
            try:
                server = _Server(('127.0.0.1', PORT), handler)
            except OSError:  # taken, for example by a second ADELA window
                server = _Server(('127.0.0.1', 0), handler)
            server.daemon_threads = True
            threading.Thread(target=server.serve_forever, name='guide-server', daemon=True).start()
            _servers[folder] = server
    return f'http://127.0.0.1:{server.server_address[1]}/'


def address(folder, html_name, section=None):
    """The address of one built page (inside folder/guide), with its section if given."""
    url = start(folder) + 'guide/' + quote(html_name)
    return url + '#' + quote(section) if section else url


def online(page='README.md'):
    """The same page in the online guide on GitHub."""
    return ONLINE + quote(page)


def stop_all():
    with _lock:
        for server in _servers.values():
            server.shutdown()
            server.server_close()
        _servers.clear()
