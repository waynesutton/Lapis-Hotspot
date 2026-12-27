import subprocess
import sys
import unittest
from unittest.mock import patch
import hotspot as h
from configure import settings
from prompt import Menu, render
from panel import Page, serve
from http.server import HTTPServer
import threading
import http.client

DATA = {'ssid': 'Demo Phone', 'id': 'demo'}
OFF = ('offline','wifi0')


class Controls(unittest.TestCase):
    def test_menu(self):
        for seq, answer in [([1,2],False), ([5,1,2],True), ([7,3,4],True),
                            ([5,6,3,4],False), ([7,8,1,2],False), ([7,4],None),
                            ([7,3,260,4],None), ([7,3,2],None), ([7,9,10],None)]:
            menu = Menu()
            for code in seq:
                result = menu.handle(code)
            self.assertIs(result, answer)

    def test_frame(self):
        self.assertEqual(len(render(True)), 12000)
        self.assertNotEqual(render(False), render(False, True))

    def test_practice_has_no_network_calls(self):
        with patch.object(sys,'argv',['hotspot.py','practice']), patch.object(h.sp,'run') as child, patch.object(h,'nm') as nm:
            h.main()
            self.assertIn('--preview', child.call_args.args[0])
            nm.assert_not_called()


class Network(unittest.TestCase):
    def test_profile(self):
        conn = settings(DATA, '')['connection']
        self.assertFalse(conn['autoconnect'].value)
        self.assertEqual(conn['metered'].value, 1)

    def test_bad_names(self):
        for name in ('', ' spaced', 'a'+chr(10)+'b', 'é'*17):
            self.assertFalse(h.valid_name(name))

    def test_duplicate(self):
        with patch.object(h,'profiles',return_value=[('demo','no','Demo Phone'), ('other','yes','Demo Phone')]):
            self.assertFalse(h.safe(DATA))

    def test_no_radio_or_connected_ethernet(self):
        for text in ('', 'eth0:ethernet:connected:x'+chr(10)+'wifi0:wifi:disconnected:'):
            with patch.object(h,'nm',return_value=text):
                self.assertEqual(h.state(DATA)[0], 'wait')

    def test_approval(self):
        for yes, end, count in [(True,OFF,1),(False,OFF,0),(True,('regular','wifi0'),0)]:
            with patch.object(h,'load',return_value=DATA), patch.object(h,'state',side_effect=[OFF,end]), patch.object(h,'safe',return_value=True), patch.object(h,'prompt',return_value=yes), patch.object(h,'nm') as nm:
                h.request(DATA)
                self.assertEqual(nm.call_count,count)

    def test_retry_needs_new_approval(self):
        with patch.object(h,'load',return_value=DATA), patch.object(h,'state',return_value=OFF), patch.object(h,'safe',return_value=True), patch.object(h,'prompt',side_effect=[True,False]), patch.object(h,'nm',side_effect=subprocess.TimeoutExpired('nmcli',25)) as nm:
            self.assertFalse(h.request(DATA))
            self.assertEqual(nm.call_count,1)

    def test_return_excludes_hotspot(self):
        self.assertIsNone(h.candidate(dict(DATA,return_to=DATA['ssid']), 'wifi0'))

    def test_no_changed_profile(self):
        with patch.object(h,'load',return_value={}), patch.object(h,'state',return_value=OFF), patch.object(h,'safe',return_value=True), patch.object(h,'prompt',return_value=True), patch.object(h,'nm') as nm:
            self.assertFalse(h.request(DATA))
            nm.assert_not_called()


class Panel(unittest.TestCase):
    def test_panel_name_is_optional(self):
        for error in (None, PermissionError(), FileNotFoundError()):
            with self.subTest(error=error), patch('panel.HTTPServer') as server, \
                    patch('panel.Path') as path, patch('builtins.print'):
                write = path.return_value.write_bytes
                write.side_effect = error
                serve()
                path.assert_called_once_with('/proc/self/comm')
                write.assert_called_once_with(b'lapis-hotspot')
                server.assert_called_once_with(('127.0.0.1', 8764), Page)
                server.return_value.__enter__.return_value.serve_forever.assert_called_once()

    def test_local_status_only(self):
        with HTTPServer(('127.0.0.1',0), Page) as server, patch('panel.load',side_effect=OSError):
            for method, host, expected in [('GET','localhost:8764',200),('GET','other.invalid',404),('POST','localhost:8764',501)]:
                t = threading.Thread(target=server.handle_request)
                t.start()
                client = http.client.HTTPConnection(*server.server_address,timeout=3)
                client.request(method,'/',headers={'Host':host})
                response = client.getresponse()
                self.assertEqual(response.status,expected)
                if expected == 200:
                    self.assertIn('default-src',response.getheader('Content-Security-Policy'))
                    self.assertIn(b'<title>Lapis Hotspot</title>', response.read())
                else:
                    response.read()
                client.close()
                t.join()
