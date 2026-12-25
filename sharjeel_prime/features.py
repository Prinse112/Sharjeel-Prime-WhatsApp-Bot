import os
import io
import logging
import requests
from urllib.parse import quote

log = logging.getLogger("sharjeel-prime.features")
TIMEOUT = 20


def help_text():
    return (
        "🤖 *Sharjeel Prime — Commands*\n\n"
        "🖼 Image search: `image cats`\n"
        "▶️ YouTube search: `youtube Python tutorial`\n"
        "🎵 Music search: `music Atif Aslam`\n"
        "🌦 Weather: `weather Multan`\n"
        "🌐 Translation: `translate Urdu | Good morning`\n"
        "🧠 AI: `ask Explain photosynthesis`\n"
        "📄 Documents: send a PDF, DOCX, or TXT file to summarize it.\n"
        "☁️ Google Drive: `drive https://drive.google.com/file/d/FILE_ID/view` (copies to your private Drive, up to 5 GB).\n\n"
        "You can also send a normal question. English and Urdu are supported.\n"
        "Use official links and respect the creator's download permissions."
    )


def search_images(query: str) -> str:
    if not query:
        return "Please add a search phrase. Example: image mountain landscape"
    endpoint = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": 6,
        "gsrlimit": 5, "prop": "imageinfo", "iiprop": "url|extmetadata",
        "iiurlwidth": 700
    }
    r = requests.get(endpoint, params=params, headers={"User-Agent": "PrinseAI/0.1 (personal WhatsApp assistant)"}, timeout=TIMEOUT)
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {})
    if not pages:
        return f"No Commons images found for: {query}"
    lines = [f"🖼 Image results for *{query}*:"]
    for page in list(pages.values())[:5]:
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        license_name = meta.get("LicenseShortName", {}).get("value", "Check license")
        artist = meta.get("Artist", {}).get("value", "Unknown")
        url = info.get("thumburl") or info.get("url")
        if url:
            lines.append(f"\n• {page.get('title', 'Image')}\n{url}\nLicense: {license_name}\nCreator: {artist}")
    lines.append("\nCheck each file's license and attribution requirements before reuse.")
    return "\n".join(lines)[:3900]


def search_youtube(query: str) -> str:
    key = os.getenv("YOUTUBE_API_KEY", "")
    if not key:
        return "YouTube search needs a YouTube Data API key. Add YOUTUBE_API_KEY in your hosting environment, then try again. I can still help you search manually at https://www.youtube.com/results?search_query=" + quote(query)
    r = requests.get(
        "https://www.googleapis.com/youtube/v3/search",
        params={"part": "snippet", "q": query, "type": "video", "maxResults": 5, "key": key},
        timeout=TIMEOUT
    )
    if not r.ok:
        return "YouTube search is temporarily unavailable. Check the API key and quota."
    items = r.json().get("items", [])
    if not items:
        return f"No YouTube results found for: {query}"
    lines = [f"▶️ YouTube results for *{query}*:"]
    for item in items:
        video_id = item["id"]["videoId"]
        snippet = item["snippet"]
        lines.append(f"\n• {snippet['title']}\nhttps://www.youtube.com/watch?v={video_id}")
    lines.append("\nThese are watch links; downloading is only supported where the creator/platform authorizes it.")
    return "\n".join(lines)[:3900]


def search_music(query: str) -> str:
    r = requests.get("https://itunes.apple.com/search", params={"term": query, "entity": "song", "limit": 5}, timeout=TIMEOUT)
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        return f"No music results found for: {query}"
    lines = [f"🎵 Music search for *{query}*:"]
    for song in results:
        lines.append(
            f"\n• {song.get('trackName', 'Unknown')} — {song.get('artistName', 'Unknown')}"
            f"\nListen: {song.get('trackViewUrl', '')}"
        )
        if song.get("previewUrl"):
            lines.append(f"Preview: {song['previewUrl']}")
    lines.append("\nPreviews and official listening links only; no unauthorized music downloads.")
    return "\n".join(lines)[:3900]


def weather(place: str) -> str:
    if not place:
        return "Example: weather Multan"
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": place, "count": 1, "language": "en", "format": "json"},
        timeout=TIMEOUT
    )
    geo.raise_for_status()
    items = geo.json().get("results", [])
    if not items:
        return f"I couldn't find the place: {place}"
    loc = items[0]
    forecast = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={"latitude": loc["latitude"], "longitude": loc["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"},
        timeout=TIMEOUT
    )
    forecast.raise_for_status()
    current = forecast.json().get("current", {})
    return (
        f"🌦 Weather — {loc['name']}, {loc.get('country', '')}\n"
        f"Temperature: {current.get('temperature_2m', 'N/A')}°C\n"
        f"Feels like: {current.get('apparent_temperature', 'N/A')}°C\n"
        f"Humidity: {current.get('relative_humidity_2m', 'N/A')}%\n"
        f"Wind: {current.get('wind_speed_10m', 'N/A')} km/h\n"
        f"Updated: {current.get('time', 'N/A')}"
    )


def translate_text(language: str, phrase: str) -> str:
    endpoint = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.com/translate")
    api_key = os.getenv("LIBRETRANSLATE_API_KEY", "")
    # LibreTranslate language codes
    target = {"urdu": "ur", "english": "en", "arabic": "ar", "spanish": "es", "french": "fr"}.get(language.lower(), language.lower())
    payload = {"q": phrase, "source": "auto", "target": target, "format": "text"}
    if api_key:
        payload["api_key"] = api_key
    try:
        r = requests.post(endpoint, json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return "🌐 Translation:\n" + r.json().get("translatedText", "No translation returned.")
    except Exception:
        return "Translation service is unavailable right now. You can configure LIBRETRANSLATE_URL and LIBRETRANSLATE_API_KEY in the environment."


def ask_ai(prompt: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        return (
            "AI answers need an API key. Add OPENAI_API_KEY to your hosting environment. "
            "Meanwhile, image, music, weather and other configured commands can still work."
        )
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            instructions="You are Sharjeel Prime, a helpful WhatsApp assistant. Reply concisely. Support English and Urdu; match the user's language.",
            input=prompt,
            max_output_tokens=700
        )
        return response.output_text[:3900]
    except Exception:
        log.exception("AI request failed")
        return "I couldn't get an AI response just now. Please check the AI API key and model configuration."


def download_whatsapp_media(media_id: str):
    token = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
    version = os.getenv("META_GRAPH_VERSION", "v23.0")
    if not media_id or not token:
        raise ValueError("Missing media ID or WhatsApp token")
    headers = {"Authorization": f"Bearer {token}"}
    meta = requests.get(f"https://graph.facebook.com/{version}/{media_id}", headers=headers, timeout=TIMEOUT)
    meta.raise_for_status()
    media_url = meta.json()["url"]
    file_response = requests.get(media_url, headers=headers, timeout=45)
    file_response.raise_for_status()
    return file_response.content, file_response.headers.get("Content-Type", "")


def summarize_file(content: bytes, filename: str, mime: str) -> str:
    text = ""
    name = filename.lower()
    try:
        if name.endswith(".txt") or mime.startswith("text/"):
            text = content.decode("utf-8", errors="replace")
        elif name.endswith(".pdf") or mime == "application/pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages[:40])
        elif name.endswith(".docx") or "wordprocessingml" in mime:
            from docx import Document
            doc = Document(io.BytesIO(content))
            text = "\n".join(p.text for p in doc.paragraphs)
        else:
            return "Supported document types: PDF, DOCX, and TXT. Please send one of these formats."
    except Exception:
        log.exception("Could not extract document text")
        return "I couldn't extract text from that file. Please check that it is a valid PDF, DOCX, or TXT."
    if not text.strip():
        return "I couldn't find selectable text in that document. Scanned-image PDFs may need OCR, which isn't included in this starter."
    text = text[:24000]
    return ask_ai("Summarize this document. Give key points and important dates. Reply in English and Urdu if practical.\n\n" + text)



def _google_drive_service():
    """Build an authenticated Drive API client from OAuth refresh-token secrets."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    required = [
        "GOOGLE_OAUTH_CLIENT_ID",
        "GOOGLE_OAUTH_CLIENT_SECRET",
        "GOOGLE_DRIVE_REFRESH_TOKEN",
    ]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Google Drive OAuth is not configured. Missing: " + ", ".join(missing)
        )

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["GOOGLE_DRIVE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["GOOGLE_OAUTH_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_OAUTH_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/drive"],
    )
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def _extract_drive_file_id(url_or_id: str) -> str:
    """Accept a Drive file ID or common drive.google.com/docs.google.com URL."""
    from urllib.parse import urlparse, parse_qs
    import re

    value = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", value):
        return value

    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.hostname not in {
        "drive.google.com", "docs.google.com"
    }:
        raise ValueError("Send a Google Drive HTTPS file URL or file ID.")

    query_id = parse_qs(parsed.query).get("id", [None])[0]
    if query_id:
        return query_id

    match = re.search(r"/(?:file/d|document/d|spreadsheets/d|presentation/d)/([A-Za-z0-9_-]+)", parsed.path)
    if match:
        return match.group(1)

    raise ValueError("I couldn't find a Google Drive file ID in that link.")


def copy_drive_file_to_my_drive(url_or_id: str):
    """
    Copy an authorized Drive file into the authenticated user's Drive.

    This uses Google's server-side Drive files.copy operation: the 5 GB payload
    does not pass through the free-hosting server or its temporary disk.
    The copied file remains private by default.
    """
    import time

    max_bytes = int(float(os.getenv("MAX_DRIVE_FILE_GB", "5")) * 1024**3)
    file_id = _extract_drive_file_id(url_or_id)
    service = _google_drive_service()

    metadata = service.files().get(
        fileId=file_id,
        fields="id,name,mimeType,size,webViewLink,capabilities(canCopy),driveId",
        supportsAllDrives=True,
    ).execute()

    size = int(metadata.get("size", 0) or 0)
    if size and size > max_bytes:
        raise ValueError(
            f"This file is larger than Sharjeel Prime's configured {os.getenv('MAX_DRIVE_FILE_GB', '5')} GB limit."
        )

    if metadata.get("capabilities", {}).get("canCopy") is False:
        raise PermissionError(
            "Google Drive says this file cannot be copied. Ask its owner for copy permission."
        )

    body = {"name": metadata.get("name", "Sharjeel Prime Drive copy")}
    folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip()
    if folder_id:
        body["parents"] = [folder_id]

    # Retry transient API throttling/server errors. The copy is performed by Drive.
    last_error = None
    for attempt in range(4):
        try:
            copied = service.files().copy(
                fileId=file_id,
                body=body,
                fields="id,name,mimeType,size,webViewLink",
                supportsAllDrives=True,
            ).execute()
            break
        except Exception as exc:
            last_error = exc
            status = getattr(getattr(exc, "resp", None), "status", None)
            if status not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(2 ** attempt)
    else:
        raise last_error

    # Do NOT create an "anyone" permission: the copy stays private in the user's Drive.
    link = copied.get("webViewLink") or f"https://drive.google.com/file/d/{copied['id']}/view"
    copied_size = int(copied.get("size", size) or 0)
    size_label = f"{copied_size / (1024**3):.2f} GB" if copied_size else "Google Drive file"
    return {
        "id": copied["id"],
        "name": copied.get("name", metadata.get("name", "Drive file")),
        "link": link,
        "size_label": size_label,
    }
