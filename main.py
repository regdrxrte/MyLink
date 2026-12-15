import string
import random
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, FileResponse
from pydantic import BaseModel, HttpUrl
import database as db

app = FastAPI(title="URL Shortener API")

@app.on_event("startup")
def startup():
    db.init_db()

class URLRequest(BaseModel):
    url: HttpUrl

def generate_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

@app.get("/")
def serve_frontend():
    return FileResponse("index.html")

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    raise HTTPException(status_code=204)

@app.post("/api/shorten")
def create_short_url(item: URLRequest, request: Request):
    # Защита от дублирования короткого кода
    for _ in range(5):
        short_code = generate_code()
        try:
            db.save_url(str(item.url), short_code)
            base_url = str(request.base_url).rstrip("/")
            return {
                "short_code": short_code,
                "short_url": f"{base_url}/{short_code}"
            }
        except sqlite3.IntegrityError:
            continue
    raise HTTPException(status_code=500, detail="Не удалось сгенерировать уникальный код")

@app.get("/api/stats")
def get_stats():
    return db.get_all_stats()

@app.get("/{short_code}")
def redirect_to_original(short_code: str):
    original_url = db.get_url_and_increment(short_code)
    if not original_url:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    return RedirectResponse(url=original_url)