"""Optional sign-in (ui/account.py): it appears only when secrets.toml sets it up, and guests keep working.

Run from the repo root:  python -m unittest tests.test_account
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Made-up values: AppTest never contacts Auth0.
TEST_AUTH = {
    "redirect_uri": "http://localhost:8501/oauth2callback",
    "cookie_secret": "0" * 64,
    "client_id": "test-client",
    "client_secret": "test-secret",
    "server_metadata_url": "https://example.auth0.com/.well-known/openid-configuration",
}


class TestSignIn(unittest.TestCase):
    def app(self, auth: dict | None, page: str | None = None):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        if auth is not None:
            at.secrets["auth"] = auth
        if page:
            at.session_state["page"] = page
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def keys(self, at) -> set[str]:
        return {b.key for b in at.button}

    def test_without_auth_settings_there_is_no_sign_in(self):
        # AppTest also reads the developer's own .streamlit/secrets.toml, so switch sign-in off directly.
        with mock.patch("ui.account.auth_configured", return_value=False):
            for page in (None, "Home"):
                with self.subTest(page=page):
                    at = self.app(None, page)
                    self.assertFalse({"landing_signin", "sidebar_signin"} & self.keys(at))

    def test_guests_see_sign_in_on_the_landing_page_and_sidebar(self):
        at = self.app(TEST_AUTH)
        self.assertIn("landing_signin", self.keys(at))
        at = self.app(TEST_AUTH, "Home")
        self.assertIn("sidebar_signin", [b.key for b in at.sidebar.button])
        self.assertNotIn("sidebar_signout", self.keys(at))


if __name__ == "__main__":
    unittest.main()
