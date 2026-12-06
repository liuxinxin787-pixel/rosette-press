import http.client
import re
import threading
import unittest
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer

from rosette_press.studio import StudioHandler


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def get(self, path):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_download_uses_the_selected_geometry_and_transparency(self):
        url = "/plate.svg?pattern=ripple&lobes=6&layers=11&twist=18&palette=carbon&transparent=1&download=1"
        status, headers, body = self.get(url)
        self.assertEqual(status, 200)
        self.assertIn("attachment", headers["Content-Disposition"])
        self.assertIn("ripple-6l-11p-18d-carbon.svg", headers["Content-Disposition"])
        root = ET.fromstring(body)
        self.assertEqual(len(root.findall(".//{*}path")), 11)
        self.assertIsNone(root.find("{*}rect"))

    def test_invalid_geometry_is_a_client_error(self):
        status, _, message = self.get("/plate.svg?layers=0")
        self.assertEqual(status, 400)
        self.assertIn(b"layers", message)

    def test_control_and_icon_ids_do_not_collide(self):
        _, _, page = self.get("/")
        ids = re.findall(rb'\bid="([^"]+)"', page)
        self.assertCountEqual(ids, set(ids))

    def test_bookmarked_plate_opens_with_its_controls(self):
        status, _, page = self.get("/?pattern=orbit&layers=18&palette=carbon&transparent=1")
        self.assertEqual(status, 200)
        self.assertIn(b'name="pattern" value="orbit" checked', page)
        self.assertIn(b'name="palette" value="carbon" checked', page)
        self.assertIn(b'value="18" style="--progress:', page)
        self.assertNotIn(b'id="paper" type="checkbox" checked', page)
