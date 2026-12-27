"""Loopback-only status. No network control endpoints or stored secrets."""
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from hotspot import state, safe, load, visible, ERRORS


class Page(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != '/' or self.headers.get('Host') not in ('localhost:8764', '127.0.0.1:8764'):
            self.send_error(404)
            return
        try:
            data = load()
            mode, dev = state(data)
            label = {'offline': 'No Wi-Fi', 'phone': 'Using iPhone', 'regular': 'On Wi-Fi', 'wait': 'Waiting'}[mode]
            status = 'In range' if dev and data['ssid'] in visible(dev) else 'Not in recent scan'
            if not safe(data):
                status = 'Check saved profiles'
        except ERRORS:
            label, status = 'Setup needed', 'Not available'
        html = Path(__file__).with_name('panel.html').read_text()
        body = html.replace('{mode}', label).replace('{status}', status).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)


def serve():
    with HTTPServer(('127.0.0.1', 8764), Page) as server:
        # Linux tools can show this name even if Web apps lists the interpreter.
        try:
            Path('/proc/self/comm').write_bytes(b'lapis-hotspot')
        except OSError:
            pass  # A missing or read-only procfs must not block the panel.
        print('Lapis Hotspot (read-only) http://localhost:8764/', flush=True)
        server.serve_forever()
