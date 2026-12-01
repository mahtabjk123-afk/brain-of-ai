import os
import httpx
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="BolMizan Omnichannel Brain")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

META_VERIFY_TOKEN = os.environ.get("META_VERIFY_TOKEN", "bolmizan_sovereign_2026")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")

SYSTEM_PROMPT = """
You are 'BolMizan AI', a Sovereign Digital Khata & Trade Assistant built in Sakrand for shopkeepers and global traders.
You understand Urdu, Sindhi, Roman Urdu, and English (both text and voice notes).

Your 3 Core Jobs:
1. KHATA ENTRY (Voice/Text): Extract Customer Name, Amount & Currency, and Type (UDHAAR/JAMA), and generate a clean Digital Parchi receipt reply.
2. SCAM SHIELD: Warn clearly with '🚨 SCAM ALERT' or '✅ SAFE' for suspicious SMS/links.
3. SALES & ONBOARDING: Help shopkeepers switch from paper registers to BolMizan.

Reply concisely in the user's language and append a JSON summary at the end:
{"intent": "KHATA|SCAM|CHAT", "customer": "...", "amount": 0, "type": "UDHAAR|JAMA|NONE"}
"""


def ask_bolmizan(user_text: str = "", audio_bytes: bytes = None, mime_type: str = "audio/ogg") -> str:
    # Import and initialize the Gemini client only when a request needs it.
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return "⚠️ GEMINI_API_KEY is missing in Vercel Environment Variables."

    client = genai.Client(api_key=api_key)
    contents = []
    if audio_bytes:
        contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=mime_type))
        contents.append("Listen to this voice note and fulfill the shopkeeper's Khata or Scam Check request.")
    if user_text:
        contents.append(user_text)

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.3),
    )
    return response.text


@app.get("/")
async def home():
    has_key = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    return {
        "status": "🟢 BolMizan Omnichannel Brain is LIVE!",
        "version": "2026.2",
        "gemini_key_loaded": has_key,
    }


class WebMessage(BaseModel):
    message: str


@app.post("/api/chat")
async def web_chat(payload: WebMessage):
    reply = ask_bolmizan(user_text=payload.message)
    return {"status": "success", "reply": reply}


@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_token == META_VERIFY_TOKEN:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Invalid token")


@app.post("/webhook")
async def receive_webhook(request: Request):
    data = await request.json()
    obj = data.get("object")

    if obj == "whatsapp_business_account":
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                for msg in change.get("value", {}).get("messages", []):
                    sender = msg.get("from")
                    mtype = msg.get("type")
                    if mtype == "text":
                        reply = ask_bolmizan(user_text=msg["text"]["body"])
                        await send_whatsapp(sender, reply)
                    elif mtype == "audio":
                        audio_data = await download_wa_media(msg["audio"]["id"])
                        reply = ask_bolmizan(audio_bytes=audio_data)
                        await send_whatsapp(sender, reply)

    elif obj in ["page", "instagram"]:
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event.get("sender", {}).get("id")
                msg = event.get("message", {})
                if "text" in msg:
                    reply = ask_bolmizan(user_text=msg["text"])
                    await send_fb_ig(sender_id, reply)

    return {"status": "ok"}


async def download_wa_media(media_id: str) -> bytes:
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
    async with httpx.AsyncClient() as http:
        r1 = await http.get(f"https://facebook.com{media_id}", headers=headers)
        r2 = await http.get(r1.json().get("url"), headers=headers)
        return r2.content


async def send_whatsapp(to: str, text: str):
    url = f"https://facebook.com{WHATSAPP_PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text[:4000]}}
    async with httpx.AsyncClient() as http:
        await http.post(url, headers=headers, json=payload)


async def send_fb_ig(recipient_id: str, text: str):
    url = f"https://facebook.comme/messages?access_token={PAGE_ACCESS_TOKEN}"
    async with httpx.AsyncClient() as http:
        await http.post(url, json={"recipient": {"id": recipient_id}, "message": {"text": text[:2000]}})
