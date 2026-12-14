import os
import re
import json
import tempfile
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import openai
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload

import secrets
from fastapi import Depends, Request as HttpRequest
from fastapi.security import HTTPBasic, HTTPBasicCredentials

basic = HTTPBasic(auto_error=False)


def require_operator(request: HttpRequest, credentials: HTTPBasicCredentials | None = Depends(basic)):
    password = os.getenv("APP_PASSWORD")
    if not password:
        raise HTTPException(503, "Configure APP_PASSWORD no servidor.")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Origem inválida.")
    if not credentials or credentials.username != "admin" or not secrets.compare_digest(
        credentials.password.encode(), password.encode()
    ):
        raise HTTPException(401, "Acesso restrito", headers={"WWW-Authenticate": "Basic"})

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
DRIVE_FOLDER_ID = (os.getenv("DRIVE_FOLDER_ID") or "").strip()
BASE_DIR = os.path.dirname(__file__)


def get_drive_service():
    creds = None

    token_env = os.getenv("GOOGLE_TOKEN")
    if token_env:
        creds = Credentials.from_authorized_user_info(json.loads(token_env), SCOPES)

    if not creds:
        token_path = os.path.join(BASE_DIR, "token.json")
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds:
        raise HTTPException(status_code=500, detail="Google Drive não autenticado.")

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())

    return build("drive", "v3", credentials=creds)


def make_filename(text: str) -> str:
    words = text.strip().split()[:10]
    name = " ".join(words)
    name = re.sub(r'[<>:"/\\|?*\n\r\t]', "", name)
    name = name.strip(". ")
    if not name:
        name = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return f"{name}.txt"


@app.get("/health")
def health():
    return {"status": "ok", "version": "4"}


@app.post("/transcribe", dependencies=[Depends(require_operator)])
async def transcribe(file: UploadFile = File(...)):
    """Step 1: transcribe audio, return text for user review."""
    tmp_path = None
    try:
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY não configurada")

        content = await file.read(24 * 1024 * 1024 + 1)
        if len(content) > 24 * 1024 * 1024:
            raise HTTPException(413, "Limite de 24 MB.")
        ext = (file.filename or "audio.m4a").rsplit(".", 1)[-1].lower()

        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        with open(tmp_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text",
            )
        text = transcript if isinstance(transcript, str) else str(transcript)
        return {"transcription": text, "suggested_filename": make_filename(text)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Não foi possível transcrever o áudio.") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


class SaveRequest(BaseModel):
    text: str
    filename: str


@app.post("/save", dependencies=[Depends(require_operator)])
async def save(body: SaveRequest):
    """Step 2: save reviewed text to Google Drive."""
    service = get_drive_service()

    safe_name = body.filename if body.filename.endswith(".txt") else f"{body.filename}.txt"
    metadata: dict = {"name": safe_name}
    if DRIVE_FOLDER_ID:
        metadata["parents"] = [DRIVE_FOLDER_ID]

    media = MediaInMemoryUpload(body.text.encode("utf-8"), mimetype="text/plain")
    uploaded = service.files().create(
        body=metadata,
        media_body=media,
        fields="id,name,webViewLink",
    ).execute()

    return {"filename": safe_name, "drive_link": uploaded.get("webViewLink", "")}


# Serve frontend locally
_frontend = os.path.join(BASE_DIR, "..", "front")
if os.path.isdir(_frontend):
    @app.get("/", dependencies=[Depends(require_operator)])
    def serve_index():
        return FileResponse(os.path.join(_frontend, "index.html"))

    @app.get("/style.css", dependencies=[Depends(require_operator)])
    def serve_css():
        return FileResponse(os.path.join(_frontend, "style.css"), media_type="text/css")

    @app.get("/app.js", dependencies=[Depends(require_operator)])
    def serve_js():
        return FileResponse(os.path.join(_frontend, "app.js"), media_type="application/javascript")
