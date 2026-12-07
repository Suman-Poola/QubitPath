"""Optional sign-in with Auth0, through Streamlit's ``st.login`` (D29).

Sign-in is switched on by an ``[auth]`` section in ``.streamlit/secrets.toml`` (never committed). Without one, the
app runs exactly as before: everyone is a guest and progress stays in their browser (ui/storage.py). Signing in
doesn't save progress to the account yet; that comes with the progress database.

Streamlit keeps the sign-in in a cookie for 30 days. The app only ever sees the person's name, email and Auth0 ID;
passwords and Google/Apple logins stay with Auth0.
"""

from __future__ import annotations

import streamlit as st

from ui.safety import as_plain_text


def auth_configured() -> bool:
    """True when secrets.toml has an ``[auth]`` section, so the Sign in button can work."""
    try:
        return "auth" in st.secrets
    except Exception:  # no secrets file at all
        return False


def signed_in() -> bool:
    return auth_configured() and bool(st.user.is_logged_in)


def account_name() -> str:
    """The signed-in person's name as Auth0 gives it, falling back to their email."""
    return str(st.user.get("name") or st.user.get("email") or "your account")


def render_account(key: str) -> None:
    """A Sign in button for guests, or who's signed in and a Sign out button. Nothing when sign-in isn't set up."""
    if not auth_configured():
        return
    if signed_in():
        st.caption(f"Signed in as **{as_plain_text(account_name())}**")
        st.button("Sign out", key=f"{key}_signout", icon=":material/logout:", on_click=st.logout)
    else:
        st.button("Sign in", key=f"{key}_signin", icon=":material/login:", on_click=st.login,
                  help="Sign in with email or Google. You can keep learning as a guest without an account.")


def render_landing_account() -> None:
    """The landing page's corner button: Sign in for guests, Sign out (naming the account) once signed in."""
    if not auth_configured():
        return
    if signed_in():
        st.button("Sign out", key="landing_signout", icon=":material/logout:", on_click=st.logout,
                  help=f"Signed in as {account_name()}")
    else:
        st.button("Sign in", key="landing_signin", icon=":material/login:", on_click=st.login,
                  help="Sign in with email or Google. You can keep learning as a guest without an account.")
