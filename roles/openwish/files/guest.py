"""Exercise the synthetic list using the public address without printing its link."""

import subprocess
import sys
import traceback
from playwright.sync_api import sync_playwright

host = "openwish.kirelabs.org"
ip = sys.argv[1]
url = "https://" + host + "/shared/wishlists/" + sys.stdin.read().strip()
mode = sys.argv[2]
try:
    if sys.argv[3] == "dns":
        result = subprocess.run(
            [
                "curl",
                "--noproxy",
                "*",
                "--max-time",
                "10",
                "--doh-url",
                "https://1.1.1.1/dns-query",
                "-s",
                "-o",
                "/dev/null",
                "-w",
                "%{remote_ip} %{http_code}",
                "-K",
                "-",
            ],
            input='url = "' + url + '"\n',
            text=True,
            capture_output=True,
            check=True,
        )
        assert result.stdout == ip + (" 404" if mode == "revoked" else " 200")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            chromium_sandbox=True,
            args=[
                "--disable-background-networking",
                "--no-proxy-server",
                "--host-resolver-rules=MAP " + host + " " + ip,
            ],
        )

        def view():
            page = browser.new_page()
            page.set_default_timeout(6000)
            styles = []
            page.on(
                "response",
                lambda r: (
                    styles.append(r.status)
                    if r.request.resource_type == "stylesheet"
                    else None
                ),
            )
            response = page.goto(url)
            assert response.server_addr()["ipAddress"] == ip
            body = page.content()
            assert "SyntheticPrivate" not in body
            if mode == "revoked":
                assert response.status == 404 and "SyntheticGuest" not in body
                return
            assert styles == [200] * 4
            assert response.status == 200 and "SyntheticGuest" in body
            assert not page.locator('button[value^="Reserve:"]').count()
            page.locator('button[value="show"]').first.click()
            page.wait_for_load_state()
            return page

        page = view()
        if mode == "off":
            assert not page.locator('button[value^="Reserve:"]').count()
            assert not page.locator('button[value^="Buy:"]').count()
            assert page.locator(".shared-shopping").count() == 1
        if mode == "on":
            assert page.locator('button[value^="Reserve:"]').count() == 1
            for action, status in [("Reserve", "reserved"), ("Buy", "bought")]:
                page.locator('button[value^="' + action + ':"]').click()
                page.locator(
                    '.shared-status-mine[data-shopping-status="' + status + '"]'
                ).wait_for()
                print(status)
            other = view()
            assert other.locator('[data-shopping-status="bought"]').count() == 1
            assert not other.locator(".shared-status-mine").count()
            assert not other.locator('button[value^="UndoBuy:"]').count()
        browser.close()
        print(mode, "passed")
except Exception as e:
    print(
        type(e).__name__,
        traceback.extract_tb(e.__traceback__)[
            -1 if isinstance(e, AssertionError) else 0
        ].lineno,
    )
    sys.exit(1)
