import os
import logging
from typing import Optional

import requests
from fastapi import FastAPI, Request, Response, HTTPException
from dotenv import load_dotenv

from sharjeel_prime.features import (
    help_text, search_images, search_youtube, search_music, weather,
    translate_text, ask_ai, summarize_file, download_whatsapp_media,
    copy_drive_file_to_my_drive
)

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("sharjeel-prime")

app = FastAPI(title="Sharjeel Prime WhatsApp Bot", version="0.1.0")

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v23.0")


@app.get("/")
def home():
    return {"name": "Sharjeel Prime", "status": "online", "health": "/health"}


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/webhook")
async def verify_webhook(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    if mode == "subscribe" and token and token == VERIFY_TOKEN:
        return Response(content=challenge or "", media_type="text/plain")
    raise HTTPException(status_code=403, detail="Webhook verification failed")


def send_whatsapp_document(to: str, file_path: str, filename: str):
    """Upload a file to Meta and send it as a WhatsApp document."""
    if not (ACCESS_TOKEN and PHONE_NUMBER_ID):
        raise RuntimeError("WhatsApp credentials are not configured.")
    base = f"https://graph.facebook.com/{GRAPH_VERSION}/{PHONE_NUMBER_ID}"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
    with open(file_path, "rb") as handle:
        upload = requests.post(
            f"{base}/media",
            headers=headers,
            data={"messaging_product": "whatsapp"},
            files={"file": (filename, handle, "application/octet-stream")},
            timeout=60,
        )
    upload.raise_for_status()
    media_id = upload.json()["id"]
    sent = requests.post(
        f"{base}/messages",
        headers={**headers, "Content-Type": "application/json"},
        json={
            "messaging_product": "whatsapp",
            "to": to,
            "type": "document",
            "document": {"id": media_id, "filename": filename},
        },
        timeout=30,
    )
    sent.raise_for_status()


def send_whatsapp_text(to: str, body: str):
    if not (ACCESS_TOKEN and PHONE_NUMBER_ID):
        log.error("WhatsApp credentials are not configured.")
        return
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": True, "body": body[:4000]},
    }
    response = requests.post(url, headers=headers, json=payload, timeout=25)
    if not response.ok:
        log.error("WhatsApp send failed: %s %s", response.status_code, response.text[:500])
        response.raise_for_status()


def route_text(text: str) -> str:
    raw = text.strip()
    lower = raw.lower()

    if lower in {"/start", "start", "hi", "hello", "salam", "السلام علیکم"}:
        return "Assalam-o-alaikum! I'm Sharjeel Prime 🤖\n\n" + help_text()

    if lower in {"/help", "help", "menu"}:
        return help_text()

    if lower.startswith(("image ", "images ", "/image ")):
        query = raw.split(" ", 1)[1].strip()
        return search_images(query)

    if lower.startswith(("youtube ", "video ", "/youtube ")):
        query = raw.split(" ", 1)[1].strip()
        return search_youtube(query)

    if lower.startswith(("music ", "song ", "/music ")):
        query = raw.split(" ", 1)[1].strip()
        return search_music(query)

    if lower.startswith(("weather ", "/weather ")):
        query = raw.split(" ", 1)[1].strip()
        return weather(query)

    if lower.startswith(("translate ", "/translate ")):
        # Format: translate Urdu | Hello, how are you?
        content = raw.split(" ", 1)[1]
        if "|" not in content:
            return "Format: translate Urdu | Hello, how are you?"
        language, phrase = [part.strip() for part in content.split("|", 1)]
        return translate_text(language, phrase)

    if lower.startswith(("summarize ", "/summarize ")):
        return ask_ai("Summarize this text clearly in English and Urdu:\n" + raw.split(" ", 1)[1])

    if lower.startswith(("ask ", "/ask ")):
        return ask_ai(raw.split(" ", 1)[1])

    # General text is treated as an AI question.
    return ask_ai(raw)


@app.post("/webhook")
async def receive_webhook(request: Request):
    data = await request.json()
    try:
        entries = data.get("entry", [])
        for entry in entries:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for message in value.get("messages", []):
                    sender = message.get("from")
                    if not sender:
                        continue
                    msg_type = message.get("type")
                    if msg_type == "text":
                        incoming = message.get("text", {}).get("body", "")
                        stripped = incoming.strip()
                        if stripped.lower().startswith(("drive ", "/drive ")):
                            drive_url = stripped.split(" ", 1)[1].strip()
                            try:
                                copied = copy_drive_file_to_my_drive(drive_url)
                                reply = (
                                    "✅ Google Drive file copied to your Drive.\n"
                                    f"Name: {copied['name']}\n"
                                    f"Size: {copied['size_label']}\n"
                                    f"Private link: {copied['link']}\n\n"
                                    "The file remains restricted to accounts that already have Drive access."
                                )
                            except PermissionError as exc:
                                log.warning("Google Drive permission issue: %s", exc)
                                reply = f"🔒 Drive permission issue: {exc}"
                            except ValueError as exc:
                                reply = f"⚠️ {exc}"
                            except Exception:
                                log.exception("Google Drive copy failed")
                                reply = (
                                    "I couldn't copy that Drive file. Check OAuth setup, source-file access, "
                                    "copy permission, and available storage in your Google Drive."
                                )
                        else:
                            reply = route_text(incoming)
                    elif msg_type == "document":
                        doc = message.get("document", {})
                        media_id = doc.get("id")
                        filename = doc.get("filename", "uploaded-file")
                        try:
                            content, mime = download_whatsapp_media(media_id)
                            reply = summarize_file(content, filename, mime)
                        except Exception as exc:
                            log.exception("Document processing failed")
                            reply = "I couldn't read that document. Please try a PDF, DOCX, or TXT file under the platform's upload limit."
                    else:
                        reply = "I can currently process text messages and PDF, DOCX, or TXT documents. Send /help to see commands."
                    send_whatsapp_text(sender, reply)
    except Exception:
        log.exception("Webhook processing error")
        # Return 200 so Meta doesn't endlessly retry malformed/unhandled events.
    return {"status": "received"}
