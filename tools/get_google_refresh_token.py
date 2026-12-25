"""
Run locally once to authorize Sharjeel Prime's Google Drive access.
Download an OAuth Desktop client JSON from Google Cloud Console first.
"""
import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive"]

flow = InstalledAppFlow.from_client_secrets_file(
    "google_oauth_client.json",
    scopes=SCOPES,
)
credentials = flow.run_local_server(
    host="localhost",
    port=0,
    access_type="offline",
    prompt="consent",
)

print("\nAdd these values to your Render environment variables:")
print("GOOGLE_OAUTH_CLIENT_ID=" + str(credentials.client_id))
print("GOOGLE_OAUTH_CLIENT_SECRET=" + str(credentials.client_secret))
print("GOOGLE_DRIVE_REFRESH_TOKEN=" + str(credentials.refresh_token or "NO_REFRESH_TOKEN_RETURNED"))
print("\nKeep this output private. Never commit the JSON file or refresh token to GitHub.")
