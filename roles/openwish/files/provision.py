"""Run only on the credential controller. No credentials leave this process except over TLS to OpenWish."""

import json
import secrets
import socket
import subprocess
import sys
import time

import requests
from bs4 import BeautifulSoup


def op(*args, data=None):
    return subprocess.run(
        ["/usr/local/bin/op-sa", *args],
        input=data,
        capture_output=True,
        check=True,
        timeout=40,
    ).stdout


def main():
    mode, domain, address, title, email = sys.argv[1:]
    assert socket.gethostbyname(domain) == address
    origin = "https://" + domain
    session = requests.Session()
    session.trust_env = False
    path = "/Account/Register" if mode == "register" else "/Account/Login"
    for _ in range(35):
        try:
            page = session.get(origin + path, allow_redirects=False, timeout=5)
            if page.status_code == 200:
                break
        except requests.RequestException:
            pass
        time.sleep(3)
    else:
        raise RuntimeError("private HTTPS unavailable")
    soup = BeautifulSoup(page.content, "html.parser")
    if mode == "register":
        assert soup.select_one('[data-testid="registration-first-run"]')
    form = soup.select_one('input[name="Input.Password"]').find_parent("form")
    fields = {
        i["name"]: i.get("value", "") for i in form.select("input[type=hidden][name]")
    }
    assert "__RequestVerificationToken" in fields
    items = json.loads(op("item", "list", "--vault", "homelab", "--format", "json"))
    matches = [i["id"] for i in items if i["title"] == title]
    if not matches and mode == "register":
        item = json.loads(op("item", "template", "get", "Login", "--format", "json"))
        item.update(title=title, urls=[{"href": origin, "primary": True}])
        for f in item["fields"]:
            if f["id"] == "username":
                f["value"] = email
            if f["id"] == "password":
                f["value"] = secrets.token_urlsafe(34) + "a9Z!"
        created = json.loads(
            op(
                "item",
                "create",
                "--vault",
                "homelab",
                "--format",
                "json",
                data=json.dumps(item).encode(),
            )
        )
        matches = [created["id"]]
    (item_id,) = matches
    password = op("read", f"op://homelab/{item_id}/password").decode().strip()
    fields.update({"Input.Email": email, "Input.Password": password})
    if mode == "register":
        fields["Input.ConfirmPassword"] = password
    result = session.post(origin + path, data=fields, allow_redirects=False, timeout=20)
    assert result.status_code in (302, 303)
    if mode == "register":
        assert "RegisterConfirmation" in result.headers["Location"]
    else:
        admin = session.get(origin + "/admin", allow_redirects=False, timeout=10)
        assert admin.status_code == 200 and b"LoginUser" not in admin.content
        signup = session.get(
            origin + "/Account/Register", allow_redirects=False, timeout=10
        )
        assert b"registration-closed" in signup.content
    print("ok")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import traceback

        print(type(exc).__name__, traceback.extract_tb(exc.__traceback__)[1].lineno)
        sys.exit(1)
