import os
import uuid
import subprocess
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse

app = FastAPI()

VOICE_MODEL = os.getenv("VOICE_MODEL", "./voices/en_GB-alan-medium.onnx")
PIPER_BIN = os.getenv("PIPER_BIN", "piper")  # should work if piper is in venv
OUT_DIR = os.getenv("OUT_DIR", "./out")

os.makedirs(OUT_DIR, exist_ok=True)

def remove_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print(f"Error removing file {path}: {e}")

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/tts")
def tts(payload: dict, background_tasks: BackgroundTasks):
    text = (payload.get("text") or "").strip()
    if not text:
        return JSONResponse({"error": "Missing text"}, status_code=400)
    if len(text) > 2000:
        return JSONResponse({"error": "Text too long"}, status_code=413)

    file_id = str(uuid.uuid4())
    wav_path = os.path.normpath(os.path.join(OUT_DIR, f"{file_id}.wav"))

    p = subprocess.run(
        [PIPER_BIN, "-m", VOICE_MODEL, "-f", wav_path],
        input=text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    if p.returncode != 0:
        return JSONResponse(
            {"error": "Piper failed", "details": p.stderr.decode("utf-8")[:600]},
            status_code=500,
        )

    background_tasks.add_task(remove_file, wav_path)
    return FileResponse(wav_path, media_type="audio/wav", filename="speech.wav")

