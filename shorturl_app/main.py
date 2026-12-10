from contextlib import asynccontextmanager, closing
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import sqlite3
import os
import string
import secrets
from fastapi.responses import RedirectResponse


class URLShorten(BaseModel):
    url: HttpUrl
class ShortenedResponse(BaseModel):
    short_url: str
    
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'data', 'shorturl.db')

def generator_url():
    word = ''
    alphabet = string.ascii_letters + string.digits
    for letter in range(6):
        word += secrets.choice(alphabet)
    return word

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS urls(
        short_id TEXT PRIMARY KEY,
        full_url TEXT NOT NULL
        )""")
        conn.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(lifespan=lifespan)

@app.post("/shorten", response_model=ShortenedResponse)
def shorten_url(data: URLShorten):
    short_id = generator_url()
    with closing(sqlite3.connect(DB_PATH)) as conn:
        try:
            conn.execute(
                "INSERT INTO urls (short_id, full_url) VALUES (?, ?)",
                (short_id, str(data.url))
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=500, detail="ID collision, try again")
    return {"short_url": f"http://localhost:8001/{short_id}"}

@app.get("/{short_id}")
def redirect(short_id: str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.execute("SELECT full_url FROM urls WHERE short_id = ?", (short_id,))
        row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return RedirectResponse(url=row[0])

@app.get("/stats/{short_id}")
def get_stats(short_id: str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.execute("SELECT short_id, full_url FROM urls WHERE short_id = ?", (short_id,))
        row = cursor.fetchone()
    
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    
    return {"short_id": row[0], "full_url": row[1]}