from contextlib import asynccontextmanager, closing
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import os

class ItemCreate(BaseModel):
    title: str
    description: str | None = None
    completed : bool = False
class Item(BaseModel):
    id : int
    title: str
    description: str | None = None
    completed: bool = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "todo.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
                )""")
        conn.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
app = FastAPI(lifespan=lifespan)

@app.post("/items", response_model=Item, status_code=201)
def create_item(item: ItemCreate):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, item.completed))
        new_id = cursor.lastrowid
        conn.commit()
    return {"id": new_id, **item.model_dump()}


@app.get("/items", response_model=list[Item])
def list_items():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM items")
        rows = cursor.fetchall()
    return [dict(row) for row in rows]

@app.get("/items/{item_id}", response_model=Item, responses={404: {"description": "Item not found"}})
def get_item(item_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return dict(row)

@app.delete("/items/{item_id}", status_code=204, responses={404: {"description": "Item not found"}})
def del_item(item_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        affected = cur.rowcount
        conn.commit()
        if affected == 0:
            raise HTTPException(status_code=404, detail="Item not found")
        return None
@app.put("/items/{item_id}", response_model=Item, responses={404: {"description": "Item not found"}})
def put_item(item_id: int, item: ItemCreate):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute("UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?", (item.title, item.description, item.completed, item_id))
        affected = cur.rowcount
        conn.commit()
    if affected == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return get_item(item_id)