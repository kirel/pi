import base64
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('upload', Path(__file__).parents[1] / 'roles/llm_tools/files/mealie-image-upload.py')
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)


class UploadValidation(unittest.TestCase):
    def request(self, slug='test-recipe', data=b'\xff\xd8\xffimage', **extra):
        return json.dumps(dict(slug=slug, image_base64=base64.b64encode(data).decode(), **extra))

    def test_jpeg(self):
        self.assertEqual(upload.decode_request(self.request()), ('test-recipe', b'\xff\xd8\xffimage', 'jpg'))

    def test_rejects_path_traversal_and_extra_fields(self):
        for raw in [self.request(slug='../secret'), self.request(filename='/etc/passwd'), self.request(data=b'not an image')]:
            with self.assertRaises(ValueError):
                upload.decode_request(raw)

    def test_rejects_invalid_base64(self):
        with self.assertRaises(ValueError):
            upload.decode_request('{"slug":"test","image_base64":"!!!"}')
