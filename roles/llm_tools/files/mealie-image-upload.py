#!/usr/bin/python3
"""Restricted SSH image upload; credentials never leave the gateway host."""
import base64
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import uuid

import yaml

MAX_IMAGE = 12 * 1024 * 1024


def decode_request(raw):
    obj = json.loads(raw)
    if set(obj) != {'slug', 'image_base64'}:
        raise ValueError('Expected slug and image_base64')
    slug = obj['slug']
    if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,199}', slug):
        raise ValueError('Invalid slug')
    data = base64.b64decode(obj['image_base64'], validate=True)
    if not data or len(data) > MAX_IMAGE:
        raise ValueError('Image must be 1 byte to 12 MiB')
    if data.startswith(b'\xff\xd8\xff'):
        ext = 'jpg'
    elif data.startswith(b'\x89PNG\r\n\x1a\n'):
        ext = 'png'
    elif data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        ext = 'webp'
    else:
        raise ValueError('Expected JPEG, PNG or WebP')
    return slug, data, ext


def main():
    limit = MAX_IMAGE * 4 // 3 + 1024
    raw = sys.stdin.buffer.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Request too large')
    slug, data, ext = decode_request(raw)
    config = yaml.safe_load(Path('/home/daniel/config/litellm/config.yaml').read_text())
    env = config['mcp_servers']['mealie']['env']
    key = env['MEALIE_API_TOKEN']
    if key.startswith('os.environ/'):
        raise ValueError('Unsupported credential reference')
    base = env['MEALIE_BASE_URL'].rstrip('/')

    def api(path, body=None, content_type=None, method=None):
        headers = {'Authorization': 'Bearer ' + key}
        if content_type:
            headers['Content-Type'] = content_type
        request = urllib.request.Request(base + path, data=body, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)

    before = api('/api/recipes/' + slug)
    # Avoid accidental replacement; this helper only fills missing recipe images.
    if before.get('image'):
        raise ValueError('Recipe already has an image; refusing replacement')
    boundary = uuid.uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="extension"\r\n\r\n{ext}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="image.{ext}"\r\n'
            'Content-Type: application/octet-stream\r\n\r\n').encode() + data + f'\r\n--{boundary}--\r\n'.encode()
    api('/api/recipes/' + slug + '/image', body, 'multipart/form-data; boundary=' + boundary, 'PUT')
    after = api('/api/recipes/' + slug)
    if not after.get('image'):
        raise RuntimeError('Image readback failed')
    media = base + '/api/media/recipes/' + str(uuid.UUID(after['id'])) + '/images/min-original.webp'
    with urllib.request.urlopen(media, timeout=30) as response:
        status = response.status
    print(json.dumps({'slug': slug, 'image_set': True, 'media_url': media, 'media_http_status': status}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never expose credentials, request/response bodies or private recipe contents.
        print(json.dumps({'error': type(error).__name__, 'http_status': getattr(error, 'code', None)}))
        sys.exit(1)
