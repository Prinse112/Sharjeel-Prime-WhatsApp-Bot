# Sharjeel Prime — WhatsApp Utility Bot

A starter WhatsApp bot built with Python + FastAPI + Meta WhatsApp Cloud API.

## Included commands

- `image cats` — Wikimedia Commons image search with source/license details.
- `youtube Python tutorial` — YouTube search (requires `YOUTUBE_API_KEY`).
- `music Atif Aslam` — iTunes music search and official listening/preview links.
- `weather Multan` — current conditions using Open-Meteo.
- `translate Urdu | Good morning` — translation through a configurable LibreTranslate endpoint.
- `ask Explain photosynthesis` — AI assistant (requires `OPENAI_API_KEY`).
- Send a PDF, DOCX, or TXT document — extract text and summarize with AI.
- `drive https://drive.google.com/file/d/FILE_ID/view` — copy an authorized file into your authenticated Google Drive (up to 5 GB by default) and return a private Drive link.
- Any ordinary text message is sent to the AI assistant.

The bot provides search results, previews and official links. It does not bypass YouTube or music-service download restrictions. Download/reuse images only after checking each item's license.

## 1. Run locally

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`, then start:

```bash
uvicorn app:app --reload --port 8000
```

Check `http://localhost:8000/health`.

For Meta webhooks, your local server needs a public HTTPS URL. Use a temporary HTTPS tunnel for development, or deploy the app.

## 2. Configure Meta WhatsApp Cloud API

1. Create an app in Meta for Developers and add the WhatsApp product.
2. In WhatsApp > API Setup, use the test number and add your own number as a test recipient.
3. Copy the access token and Phone Number ID into `.env`.
4. Set `WHATSAPP_VERIFY_TOKEN` to a random secret string you choose.
5. Set the webhook callback URL to `https://YOUR-DOMAIN/webhook`.
6. Enter the same verify token in Meta and subscribe to the `messages` webhook field.
7. Send a test message to the WhatsApp test number.

Keep tokens private. Never commit `.env` to GitHub. For production, configure a durable system-user token and complete any Meta app/business verification steps Meta requires.

## 3. Configure Google Drive OAuth (required for Drive command)

This version uses the Google Drive API with OAuth refresh-token credentials. It copies the source file inside Google's Drive service into the authenticated user's Drive. The large file does **not** pass through the free Render server, and no local 5 GB temporary file is created.

1. In Google Cloud Console, create/select a project and enable **Google Drive API**.
2. Configure the OAuth consent screen and add your Google account as a test user while the app is in testing.
3. Create an OAuth Client ID of type **Desktop app** (or another OAuth client you control).
4. Download the OAuth Desktop client JSON and save it locally in the project root as `google_oauth_client.json` (do not upload it to GitHub).
5. Install dependencies locally with `pip install -r requirements.txt`, then run `python tools/get_google_refresh_token.py`. Sign in to the Google account that should own the destination copies and approve Drive access.
6. Copy the three printed values (`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and `GOOGLE_DRIVE_REFRESH_TOKEN`) into Render's Environment settings. Do not paste these secrets into WhatsApp or a public chat.
7. Optionally set `GOOGLE_DRIVE_FOLDER_ID` to the destination folder ID. Otherwise copies go to My Drive's root.
8. Set `MAX_DRIVE_FILE_GB=5`.

Test by sending `drive https://drive.google.com/file/d/FILE_ID/view` to your WhatsApp bot. The bot does not make copied files public. The returned Drive link remains restricted to accounts that already have permission. The WhatsApp recipient must sign in to an authorized Google account to open it. A source file must be accessible to the OAuth account and its owner must allow copying. The destination Drive must have enough available storage.

**Important:** This implementation uses Drive's server-side `files.copy` operation for Drive-to-Drive files rather than streaming 5 GB through Render. This is more reliable and avoids Render disk/bandwidth limits. It is not a generic downloader for arbitrary external URLs. Google-native Docs/Sheets/Slides may need export handling and do not have a normal binary `size` field.

## 4. Deploy on Render free

1. Push this project to a private GitHub repository.
2. In Render, create **New > Web Service**, connect the repository.
3. Render can read `render.yaml`; choose the Free plan.
4. Add environment variables from `.env.example` in Render's Environment tab.
5. Deploy, then copy the Render URL into the Meta webhook callback as `https://YOUR-SERVICE.onrender.com/webhook`.
6. Open `https://YOUR-SERVICE.onrender.com/health` to check the service.

**Free-hosting warning:** Render free web services spin down after 15 minutes without inbound traffic, can take about a minute to wake, and have ephemeral local storage. This is suitable for a prototype, not a reliable always-on production bot. Avoid storing user uploads or important data on the local filesystem.

## 5. Required and optional configuration

Required to connect WhatsApp:
- `WHATSAPP_VERIFY_TOKEN`
- `WHATSAPP_ACCESS_TOKEN`
- `WHATSAPP_PHONE_NUMBER_ID`

Optional:
- `YOUTUBE_API_KEY` enables YouTube search.
- `OPENAI_API_KEY` enables AI chat and document summarization.
- `LIBRETRANSLATE_URL` and optional `LIBRETRANSLATE_API_KEY` enable translation.

Image search, music search, and weather use public endpoints in this starter and may be subject to provider rate limits or terms.

## 6. Test commands

Send these messages to the WhatsApp number:

```text
/help
image red panda
youtube Python beginner course
music Nusrat Fateh Ali Khan
weather Multan
translate Urdu | How are you today?
ask Explain the water cycle simply
```

Then send a PDF, DOCX, or TXT document to test document summarization. For a Google Drive file, sign in to the Google account configured with OAuth, make sure that account can access and copy the source file, then send `drive YOUR_SHARE_LINK`. The bot copies it into that account's Drive and returns a private link. It does not bypass Drive permissions.

## 7. Important next improvements

Before public launch, add webhook signature verification, request deduplication, per-user rate limits, stronger file-size/type validation, abuse prevention, persistent storage, and background processing. Meta's webhook can retry events; the starter keeps the handler simple and should be hardened before real customer use.
