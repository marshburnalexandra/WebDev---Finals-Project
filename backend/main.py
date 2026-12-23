from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import hmac
import os
import secrets
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from jose import JWTError, jwt
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DATABASE = Path(__file__).resolve().parent / "quietspace.db"
SECRET_KEY = os.getenv("QUIETSPACE_SECRET", "change-this-key-for-a-real-deployment")
ALGORITHM = "HS256"
TOKEN_HOURS = 12

app = FastAPI(title="QuietSpace API", description="A simple API for the QuietSpace social media project.")
bearer = HTTPBearer(auto_error=False)


class SignupData(BaseModel):
    name: str
    username: str
    password: str


class LoginData(BaseModel):
    username: str
    password: str


class PostData(BaseModel):
    content: str


def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def setup_database():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    result = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000)
    return salt + ":" + result.hex()


def password_matches(password, saved_hash):
    salt, old_hash = saved_hash.split(":", 1)
    new_hash = hash_password(password, salt).split(":", 1)[1]
    return hmac.compare_digest(new_hash, old_hash)


def make_token(user):
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(user["id"]), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please log in first.")
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub", "0"))
    except (JWTError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login expired. Please log in again.")

    with connect_db() as db:
        user = db.execute("SELECT id, name, username FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found.")
    return dict(user)


@app.on_event("startup")
def start_app():
    setup_database()


@app.post("/api/signup", status_code=201)
def signup(data: SignupData):
    name = data.name.strip()
    username = data.username.strip().lower()
    password = data.password
    if not name or not username or len(password) < 6:
        raise HTTPException(status_code=400, detail="Enter a name and username. Password must be at least 6 characters.")
    try:
        with connect_db() as db:
            db.execute("INSERT INTO users (name, username, password_hash) VALUES (?, ?, ?)",
                       (name, username, hash_password(password)))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="That username is already taken.")
    return {"message": "Account created. You can now log in."}


@app.post("/api/login")
def login(data: LoginData):
    with connect_db() as db:
        user = db.execute("SELECT * FROM users WHERE username = ?", (data.username.strip().lower(),)).fetchone()
    if user is None or not password_matches(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Username or password is incorrect.")
    return {"access_token": make_token(user), "token_type": "bearer"}


@app.get("/api/me")
def who_am_i(user=Depends(current_user)):
    return user


@app.get("/api/posts")
def list_posts():
    with connect_db() as db:
        rows = db.execute("""
            SELECT posts.id, users.username, posts.content, posts.created_at
            FROM posts JOIN users ON users.id = posts.user_id
            ORDER BY posts.id DESC
        """).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/posts", status_code=201)
def create_post(data: PostData, user=Depends(current_user)):
    content = data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Post cannot be empty.")
    with connect_db() as db:
        result = db.execute("INSERT INTO posts (user_id, content, created_at) VALUES (?, ?, ?)",
                            (user["id"], content, datetime.now(timezone.utc).isoformat()))
        row = db.execute("""
            SELECT posts.id, users.username, posts.content, posts.created_at
            FROM posts JOIN users ON users.id = posts.user_id WHERE posts.id = ?
        """, (result.lastrowid,)).fetchone()
    return dict(row)


@app.get("/api/my-posts")
def my_posts(user=Depends(current_user)):
    with connect_db() as db:
        rows = db.execute("""
            SELECT id, content, created_at FROM posts
            WHERE user_id = ? ORDER BY id DESC
        """, (user["id"],)).fetchall()
    return [dict(row) for row in rows]


# Serve the original HTML pages and their CSS/JavaScript from the same app.
app.mount("/", StaticFiles(directory=ROOT, html=True), name="website")
