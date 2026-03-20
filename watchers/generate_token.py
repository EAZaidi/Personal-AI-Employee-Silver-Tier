"""
Gmail OAuth2 Token Generator — Silver Tier
==========================================
Run this ONCE to authorize Gmail access for the AI Employee.

It reads credentials.json from the project root (one level up from watchers/)
and opens a browser for you to log in with your Gmail account.
The resulting token.json is saved to watchers/token.json.

Usage:
    uv run python watchers/generate_token.py

After running, token.json will be created and the watcher scripts can use it.
"""

import os
import sys
from pathlib import Path

# These will be installed after `uv sync`
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    print("ERROR: Google auth libraries not installed.")
    print("Run:  uv sync")
    print("Then: uv run python watchers/generate_token.py")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = Path(__file__).resolve().parent / "token.json"

# ---------------------------------------------------------------------------
# Gmail scopes needed by the AI Employee
# ---------------------------------------------------------------------------
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",   # read emails
    "https://www.googleapis.com/auth/gmail.modify",     # mark as read
    "https://www.googleapis.com/auth/gmail.send",       # send emails
]


def main() -> None:
    # Validate credentials.json exists
    if not CREDENTIALS_PATH.exists():
        print(f"ERROR: credentials.json not found at: {CREDENTIALS_PATH}")
        print()
        print("To get credentials.json:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Create or select a project")
        print("  3. Enable the Gmail API")
        print("  4. Go to APIs & Services > Credentials")
        print("  5. Create an OAuth 2.0 Client ID (Desktop app)")
        print("  6. Download the JSON and save it as 'credentials.json'")
        print(f"     in: {PROJECT_ROOT}")
        sys.exit(1)

    creds: Credentials | None = None

    # Try to load an existing token
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        print(f"Found existing token at: {TOKEN_PATH}")

    # Refresh or re-authorize as needed
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Token expired — refreshing...")
            creds.refresh(Request())
            print("Token refreshed successfully.")
        else:
            print("Starting OAuth2 authorization flow...")
            print()
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            # Manual flow — works reliably on Windows without a local server.
            # After authorizing, the browser redirects to localhost (which fails),
            # but the redirect URL in the address bar contains the auth code.
            # Allow HTTP for localhost redirect (safe for local dev)
            os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

            flow.redirect_uri = "http://localhost:8080"
            auth_url, _ = flow.authorization_url(prompt="consent")

            print("=" * 60)
            print("STEP 1: Open this URL in your browser:")
            print()
            print(auth_url)
            print()
            print("STEP 2: Log in with essazaidi478@gmail.com and authorize.")
            print()
            print("STEP 3: Your browser will show 'This site can't be reached'.")
            print("        That is NORMAL. Copy the FULL URL from the address bar.")
            print("        It starts with: http://localhost:8080/?code=...")
            print("=" * 60)
            print()
            redirect_response = input("Paste the full redirect URL here: ").strip()

            flow.fetch_token(authorization_response=redirect_response)
            creds = flow.credentials
            print()
            print("Authorization successful!")

        # Save token for future use
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        print(f"Token saved to: {TOKEN_PATH}")
    else:
        print("Token is valid — no action needed.")

    print()
    print("Setup complete. You can now run:")
    print("  uv run python watchers/gmail_watcher.py")


if __name__ == "__main__":
    main()
