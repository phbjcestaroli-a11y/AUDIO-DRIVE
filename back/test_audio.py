import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from back.main import app, make_filename

class AudioTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_filename(self):
        self.assertEqual(make_filename('Nota: teste/um?'), 'Nota testeum.txt')

    def test_fail_closed(self):
        with patch.dict(os.environ, APP_PASSWORD=''):
            self.assertEqual(self.client.post('/save', json={}).status_code, 503)

    def test_access(self):
        with patch.dict(os.environ, APP_PASSWORD='local-test'):
            self.assertEqual(self.client.get('/').status_code, 401)
            self.assertEqual(self.client.get('/', auth=('admin','local-test')).status_code, 200)
            self.assertEqual(self.client.post('/transcribe',files={'file':('a.wav',b'x')}).status_code,401)
