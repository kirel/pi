#!/usr/bin/env python3
"""Native FastMCP override for the generated image PUT; no file/URL inputs."""
import asyncio
import base64
import binascii
import io
import re
import warnings

from PIL import Image, UnidentifiedImageError

MAX_BYTES = 3_000_000
MAX_PIXELS = 25_000_000
ORIGIN = 'https://mealie.kirelabs.org'


def decode_image(slug, image, extension):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,199}', slug):
        raise ValueError('Invalid recipe slug')
    if extension not in ('png', 'jpg', 'jpeg'):
        raise ValueError('Only PNG/JPEG supported')
    if len(image) > 4 * ((MAX_BYTES + 2) // 3):
        raise ValueError('Image exceeds 3 MB')
    try:
        data = base64.b64decode(image, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError('Expected plain base64 image data') from None
    if not data or len(data) > MAX_BYTES:
        raise ValueError('Invalid image size')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as decoded:
                expected = 'PNG' if extension == 'png' else 'JPEG'
                if decoded.format != expected or decoded.width * decoded.height > MAX_PIXELS:
                    raise ValueError('Image format or dimensions rejected')
                if getattr(decoded, 'n_frames', 1) != 1:
                    raise ValueError('Animated images unsupported')
                decoded.verify()
            with Image.open(io.BytesIO(data)) as decoded:
                decoded.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError('Invalid or oversized image') from None
    return data


async def install(mcp):
    from better_mealie_mcp.server import BASE_URL, VERIFY_SSL
    if BASE_URL != ORIGIN or not VERIFY_SSL:
        raise RuntimeError('Image upload requires the managed HTTPS origin')
    original = next(t for t in await mcp.list_tools() if t.name == 'update_recipes_by_slug_image')
    client = original._client

    async def update_recipes_by_slug_image(slug: str, image: str, extension: str) -> dict:
        """Upload PNG/JPEG bytes encoded as plain base64. No paths or URLs. Maximum 3 MB/25 MP. Supply bytes programmatically, never transcribe base64 manually."""
        data = decode_image(slug, image, extension)
        content_type = 'image/png' if extension == 'png' else 'image/jpeg'
        try:
            response = await client.put(
                ORIGIN + '/api/recipes/' + slug + '/image',
                data={'extension': extension},
                files={'image': ('image.' + extension, data, content_type)},
                follow_redirects=False,
            )
        except Exception:
            raise ValueError('Image upload transport failed') from None
        if response.status_code != 200:
            raise ValueError('Image upload rejected (HTTP %d)' % response.status_code)
        return {'uploaded': True, 'status': response.status_code}

    mcp.add_tool(update_recipes_by_slug_image)


if __name__ == '__main__':
    from better_mealie_mcp.server import mcp
    asyncio.run(install(mcp))
    mcp.run()
