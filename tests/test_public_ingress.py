"""Offline regression checks for the catalog. Live verification also needs Immich."""
from pathlib import Path
import re
import unittest

import jinja2
import yaml


ROOT = Path(__file__).resolve().parents[1]
SERVICES = yaml.safe_load((ROOT / 'group_vars/all/services.yml').read_text())['services']
RULES = SERVICES['immich']['public_ingress']['allow']
ASSET = '00000000-0000-4000-8000-000000000001'
KEY = 'k' * 67


def matches(method, uri):
    path, _, query = uri.partition('?')
    return [rule for rule in RULES if rule['method'] == method
            and re.fullmatch(rule['path'], path)
            and re.fullmatch(rule.get('query', ''), query)]


class PublicIngressTest(unittest.TestCase):
    def test_only_explicit_services_and_no_implicit_public_grant(self):
        names = [name for name, service in SERVICES.items() if 'public_ingress' in service]
        self.assertEqual(names, ['immich', 'openwish'])
        self.assertFalse(SERVICES['openwish']['public'])
        self.assertFalse(SERVICES['immich']['public'])
        self.assertNotIn('dns_target', SERVICES['immich'])

    def test_private_site_and_public_listener_are_separate(self):
        env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True, undefined=jinja2.StrictUndefined)
        env.filters['bool'] = bool
        template = env.from_string((ROOT / 'roles/litellm_remote/templates/Caddyfile.j2').read_text())
        private = dict(domain='private.example', proxy_host='edge', target='app', http_port=80)
        example = dict(domain='photos.example', public_ingress=dict(
            host='edge', upstream='100.64.0.1:80', allow=[dict(method='GET', path='/viewer')]))

        def render(**services):
            return template.render(services=services, inventory_hostname='edge',
                                   vault_access_identity_emails={'daniel': 'test@example.org'})

        self.assertNotIn(':8443', render(private=private))
        output = render(private=private, example=example)
        public = output.split('https://:8443 {', 1)[1]
        self.assertNotIn('private.example', public)
        self.assertIn('abort', public)
        self.assertIn('https://photos.example:8443', public)
        self.assertIn('respond 404', public)
        self.assertIn('header_up -*', output)
        self.assertIn('strict_sni_host on', output)

        example['public_ingress']['allow'] = [
            dict(method='GET', path='/points', authorize='/verify', empty_list=True)]
        guarded = render(example=example).split('handle @allow1 {', 1)[1]
        self.assertIn('uri /verify', guarded)
        self.assertLess(guarded.index('forward_auth'), guarded.index('respond "[]" 200'))
        self.assertNotIn('reverse_proxy', guarded)

    def test_openwish_guest_forms_only(self):
        edge = SERVICES['openwish']['public_ingress']
        self.assertTrue(edge['upstream_tls'])
        self.assertEqual(edge['form_cookies'], ['.AspNetCore.Antiforgery.Dz-01v7HE9c',
                                                'OpenWish.PublicWishlist'])
        share = '/shared/wishlists/' + 'A' * 64

        def methods(uri):
            return [r['method'] for r in edge['allow'] if re.fullmatch(r['path'], uri)]

        self.assertEqual(methods(share), ['GET', 'POST'])
        self.assertEqual(methods('/icons/app/openwish-app.svg'), ['GET'])
        for uri in ['/', '/Account/Register', '/Account/Login', '/admin', '/mcp',
                    '/oauth/authorize', '/api/wishlists', '/setup', '/wishlists',
                    share + '?x=1', share[:-1], share + '/edit']:
            self.assertEqual(methods(uri), [])

    def test_view_and_password(self):
        self.assertEqual(len(matches('GET', f'/share/{KEY}')), 1)
        self.assertEqual(len(matches('POST', f'/api/shared-links/login?key={KEY}')), 1)
        self.assertEqual([r['path'] for r in RULES if r['method'] != 'GET'],
                         ['/api/shared-links/login'])

    def test_media_and_album_require_additional_authorization(self):
        for uri in [
            f'/api/assets/{ASSET}?key={KEY}',
            f'/api/assets/{ASSET}/thumbnail?key={KEY}&size=preview&c=abc%2Fdef&edited=true',
            f'/api/timeline/buckets?albumId={ASSET}&key={KEY}&order=desc',
            f'/api/timeline/bucket?albumId={ASSET}&key={KEY}&order=desc&timeBucket=2026-01-01T00%3A00%3A00.000Z',
        ]:
            with self.subTest(uri=uri):
                rule, = matches('GET', uri)
                self.assertEqual(rule['authorize'], '/api/shared-links/me')

    def test_album_markers_return_no_location_data(self):
        path = f'/api/albums/{ASSET}/map-markers'
        rule, = matches('GET', f'{path}?key={KEY}')
        self.assertIs(rule['empty_list'], True)
        self.assertEqual(rule['authorize'], '/api/shared-links/me')
        self.assertFalse(matches('GET', path))
        self.assertFalse(matches('POST', f'{path}?key={KEY}'))
        self.assertFalse(matches('GET', f'{path}?key={KEY}&sessionKey=other'))
        self.assertFalse(matches('GET', f'/api/albums/{ASSET}?key={KEY}'))

    def test_closed_by_default(self):
        for uri in [
            '/', '/auth/login', '/api/admin/users', '/api/albums', '/api/users/me',
            '/api/timeline/buckets', '/api/assets', f'/api/assets/{ASSET}/thumbnail',
            f'/api/assets/{ASSET}/original?key={KEY}',
            f'/api/assets/{ASSET}/thumbnail?key={KEY}&size=original',
            f'/api/shared-links/me?key={KEY}&sessionKey=other',
            f'/api/shared-links/me?key={KEY}&apiKey=other',
        ]:
            for method in ('GET', 'POST', 'DELETE'):
                self.assertEqual(matches(method, uri), [], (method, uri))
