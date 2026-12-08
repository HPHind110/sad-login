"""UC-01 – đăng nhập bằng tài khoản đã cấp."""
import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager, closing
from dataclasses import dataclass
from html import escape
from pathlib import Path

from fastapi import FastAPI, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

BASE = Path(__file__).resolve().parent
ITERATIONS = 600_000
MISSING = "Vui lòng nhập đầy đủ thông tin."
INVALID = "Tên đăng nhập hoặc mật khẩu không chính xác."


@dataclass
class User:
    id: int
    username: str
    password_hash: str


class PasswordHasher:
    @staticmethod
    def hash(password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
        return f"pbkdf2-sha256${ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def verify(password: str, stored_hash: str) -> bool:
        if not isinstance(stored_hash, str):
            return False
        try:
            algorithm, rounds, salt_hex, digest_hex = stored_hash.split("$")
            if (algorithm, rounds) != ("pbkdf2-sha256", str(ITERATIONS)):
                return False
            salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
            if len(salt) != 16 or len(expected) != 32:
                return False
        except ValueError:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
        return hmac.compare_digest(actual, expected)


class UserRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    def initialize(self) -> None:
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
            if db.execute("SELECT id FROM users WHERE username = ?", ("demo",)).fetchone() is None:
                db.execute(
                    "INSERT INTO users(username,password_hash) VALUES (?,?) "
                    "ON CONFLICT(username) DO NOTHING",
                    ("demo", PasswordHasher.hash("demo123")),
                )

    def find_by_username(self, username: str) -> User | None:
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?", (username,)
            ).fetchone()
        return User(*row) if row is not None else None


@dataclass
class AuthService:
    repository: UserRepository
    hasher: PasswordHasher
    dummy_hash: str

    def authenticate(self, username: str, password: str) -> User | None:
        user = self.repository.find_by_username(username)
        stored_hash = user.password_hash if user is not None else self.dummy_hash
        valid = self.hasher.verify(password, stored_hash)
        return user if user is not None and valid else None


class LoginUI:
    @staticmethod
    def render(error: str = "") -> HTMLResponse:
        template = (BASE / "login.html").read_text(encoding="utf-8")
        alert = f'<p class="error" role="alert">{escape(error)}</p>' if error else ""
        return HTMLResponse(template.replace("<!-- error -->", alert))


@dataclass
class LoginController:
    auth_service: AuthService

    def show(self, request: Request) -> Response:
        if "user_id" in request.session:
            return RedirectResponse("/home", status_code=303)
        return LoginUI.render()

    def login(self, request: Request, username: str = Form(""), password: str = Form("")) -> Response:
        if "user_id" in request.session:
            return RedirectResponse("/home", status_code=303)
        if not username.strip() or not password:
            response = LoginUI.render(MISSING)
            response.status_code = 400
            return response
        user = self.auth_service.authenticate(username, password)
        if user is None:
            response = LoginUI.render(INVALID)
            response.status_code = 401
            return response
        request.session.clear()
        request.session["user_id"] = user.id
        return RedirectResponse("/home", status_code=303)

    def home(self, request: Request) -> Response:
        if "user_id" not in request.session:
            return RedirectResponse("/login", status_code=303)
        return HTMLResponse("""<!doctype html><html lang="vi"><meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Trang chính</title><style>
            body{background:#f4f6f4;color:#173c34;font:1.1rem/1.6 system-ui;margin:0}
            main{max-width:32rem;margin:16vh auto;padding:2rem;border-top:4px solid #227757}
            </style><main><h1>Trang chính</h1><p>Đăng nhập thành công.</p></main></html>""")


def create_app(db_path: Path | None = None, session_secret: str | None = None) -> FastAPI:
    repository = UserRepository(db_path or Path(os.getenv("LOGIN_DB_PATH", BASE / "users.db")))
    hasher = PasswordHasher()
    service = AuthService(repository, hasher, hasher.hash(secrets.token_urlsafe(32)))
    controller = LoginController(service)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        repository.initialize()
        yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret or os.getenv("SESSION_SECRET") or secrets.token_urlsafe(32),
        same_site="lax",
        https_only=os.getenv("SESSION_HTTPS_ONLY", "0") == "1",
    )
    app.add_api_route("/login", controller.show, methods=["GET"])
    app.add_api_route("/login", controller.login, methods=["POST"])
    app.add_api_route("/home", controller.home, methods=["GET"])
    return app


app = create_app()
