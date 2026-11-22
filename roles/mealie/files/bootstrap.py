#!/usr/bin/env python3
"""Bootstrap over loopback before ingress; never emit credentials or responses."""
import json
import os
from pathlib import Path
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request


def main():
    root, base = Path(sys.argv[1]), sys.argv[2]
    secret_file = root / 'recovery-password'
    os.umask(0o077)
    if not secret_file.exists():
        with secret_file.open('x') as stream:
            stream.write(secrets.token_urlsafe(48))
    password = secret_file.read_text().strip()
    assert len(password) >= 48

    def request(path, data=None, token=None, method=None):
        headers = {}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        if isinstance(data, dict):
            data = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
        elif data is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.load(response)

    recovery_email = 'recovery-admin@example.com'
    default_email = 'changeme@example.com'

    def login(value, email=recovery_email):
        return request('/api/auth/token', urllib.parse.urlencode(
            {'username': email, 'password': value}).encode())['access_token']

    try:
        token = login(password)
    except urllib.error.HTTPError as error:
        if error.code != 401:
            raise
        try:
            token = login(password, default_email)
        except urllib.error.HTTPError as error:
            if error.code != 401:
                raise
            token = login('MyPassword', default_email)
            request('/api/users/password', {'currentPassword': 'MyPassword',
                    'newPassword': password}, token, 'PUT')
            token = login(password, default_email)
            print('ADMIN_SECURED')
        user = request('/api/users/self', token=token)
        assert user['admin'] is True and user['authMethod'] == 'Mealie'
        user.update(email=recovery_email, username='recovery-admin',
                    fullName='Local Recovery Administrator')
        request('/api/users/' + user['id'], user, token, 'PUT')
        token = login(password)
        print('ADMIN_SECURED RECOVERY_RENAMED')
    user = request('/api/users/self', token=token)
    assert user['admin'] is True and user['authMethod'] == 'Mealie'
    assert user['email'] == recovery_email
    assert request('/api/app/about/startup-info')['isFirstLogin'] is False
    # The public factory password must no longer authenticate.
    try:
        login('MyPassword')
    except urllib.error.HTTPError as error:
        assert error.code == 401
    else:
        raise RuntimeError('Factory password remains valid')
    login(password)  # Clear the failed-attempt counter after the negative test.
    print('RECOVERY_LOGIN_OK DEFAULT_PASSWORD_DENIED FIRST_LOGIN_FALSE')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Mealie bootstrap failed: ' + type(error).__name__, file=sys.stderr)
        sys.exit(1)
