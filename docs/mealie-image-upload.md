# VPS Hermes recipe-image uploads

The bare-metal VPS Hermes can fill a missing recipe image using its installed command:

```bash
/home/daniel/.local/bin/mealie-image-upload RECIPE-SLUG /absolute/path/to/image.jpg
```

This is an SSH transfer, not an MCP call. It accepts JPEG, PNG or WebP up to
12 MiB. It refuses to overwrite an existing image. Successful output contains
`image_set: true`, the media URL and `media_http_status: 200`.
Do not retry blindly after an error: the image upload may have succeeded before
readback or media verification failed. Check the recipe first.

## Ownership and authentication

Apply only this transport with:

```bash
uv run ansible-playbook mealie-image-upload.yml
```

The playbook creates a dedicated VPS SSH identity, installs the client and the
server helper, and grants that identity a forced command on the local LiteLLM
host. `restrict` disables shell/PTY forwarding features; the forced command
ignores client command arguments and consumes only a bounded JSON request on
stdin. It uses existing noninteractive sudo on that host. The VPS needs the
existing verified SSH host key and LAN route. No service restart is required.

The helper reads Mealie credentials from the existing local LiteLLM configuration
on the gateway host and sends a multipart PUT to `/api/recipes/{slug}/image`.
Credentials are neither transferred to the VPS nor included in command output.
The client sends `slug` and `image_base64` through SSH stdin. The helper limits
size and image signatures, validates the slug, and verifies recipe/media readback.
Mealie performs image decoding. The target host derives from inventory; the
helper's config path follows the current AI Lab deployment.

This transport grants image uploads independently of LiteLLM keys. It does not
change MCP permissions, especially Local Hermes' read-only Mealie access.
The older default VPS SSH key is not reused because policy marks it retired.

## Verification on 2026-12-05

The VPS mcporter `litellm` endpoint was actually `https://litellm.kirelabs.org/mcp/`,
not the remote gateway. The local MCP package reports `0.1.0`, pinned upstream
revision `86ebf379536cf2b3a07c2007798db02894c51f21`. Its excluded
`upload_recipe_image_file(slug, image_path, extension=None)` reads arbitrary
server-local paths; it has no Base64 parameter. URL image import cannot fetch
private addresses through Mealie safehttp. The dedicated stdin transport avoids
exposing server paths or relaxing safehttp.

Only the authorized recipe `veggie-bolognese-mit-dmbio-veggie-hack` was changed.
The supplied VPS JPEG uploaded successfully; recipe readback had `image` set,
and `/api/media/recipes/488b4698-e60f-47f3-9648-ddd937420193/images/min-original.webp`
returned HTTP 200 without credentials. Other recipes were not modified.
