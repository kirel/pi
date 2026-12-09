"""Run inside the built MCP runtime; no network or production credentials."""
import asyncio
import base64
import importlib.util
import io
import os
import pathlib
import unittest
from PIL import Image

os.environ['MEALIE_API_TOKEN'] = 'synthetic-test'
os.environ['MEALIE_BASE_URL'] = 'https://mealie.kirelabs.org'
os.environ['MEALIE_INCLUDE_TAGS'] = 'recipes'
p = pathlib.Path('/opt/better-mealie/image-upload.py')
if not p.exists():
    p = pathlib.Path(__file__).parents[1] / 'roles/mealie/files/image-upload.py'
spec = importlib.util.spec_from_file_location('image_upload', p)
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)


def png(size=(128, 128)):
    out = io.BytesIO()
    Image.new('RGB', size, (239, 31, 57)).save(out, format='PNG')
    return out.getvalue()


class UploadTest(unittest.TestCase):
    def test_validation(self):
        data = png(); encoded = base64.b64encode(data).decode()
        self.assertEqual(upload.decode_image('fixture', encoded, 'png'), data)
        for slug, image, ext in [('../admin', encoded, 'png'), ('fixture', '/etc/passwd', 'png'),
                                 ('fixture', 'https://invalid/image.png', 'png'),
                                 ('fixture', encoded, 'jpg'), ('fixture', 'abcd', 'png'),
                                 ('fixture', 'A' * (4 * ((upload.MAX_BYTES + 2) // 3) + 1), 'png'),
                                 ('fixture', base64.b64encode(png((5001, 5000))).decode(), 'png')]:
            with self.assertRaises(ValueError):
                upload.decode_image(slug, image, ext)

    def test_native_multipart(self):
        async def run():
            import httpx2
            from better_mealie_mcp.server import mcp
            from fastmcp import Client
            original = next(t for t in await mcp.list_tools() if t.name == 'update_recipes_by_slug_image')
            requests = []
            def handler(request):
                requests.append(request)
                return httpx2.Response(200, json={'ok': True})
            original._client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
            await upload.install(mcp)
            data = png((1600, 1200))
            async with Client(mcp) as client:
                tools = await client.list_tools()
                self.assertEqual(sum(t.name == original.name for t in tools), 1)
                await client.call_tool(original.name, {'slug': 'fixture', 'image': base64.b64encode(data).decode(), 'extension': 'png'})
            self.assertEqual(len(requests), 1)
            r = requests[0]
            self.assertEqual(r.method, 'PUT')
            self.assertEqual(str(r.url), upload.ORIGIN + '/api/recipes/fixture/image')
            self.assertIn(b'filename="image.png"', r.content)
            self.assertIn(data, r.content)
        asyncio.run(run())


if __name__ == '__main__':
    unittest.main()
