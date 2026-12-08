import base64
import json
import secrets
import sqlite3
from contextlib import closing
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner

from main import AuthService, LoginUI, PasswordHasher, UserRepository, create_app

SECRET = secrets.token_urlsafe(32)
A1 = "Vui lòng nhập đầy đủ thông tin."
A2 = "Tên đăng nhập hoặc mật khẩu không chính xác."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("SESSION_HTTPS_ONLY", raising=False)
    app = create_app(tmp_path / "test.db", SECRET)
    with TestClient(app, follow_redirects=False) as browser:
        yield browser


def submit(client, username="demo", password="demo123"):
    return client.post("/login", data={"username": username, "password": password})


def denied(client):
    home = client.get("/home")
    assert (home.status_code, home.headers["location"]) == (303, "/login")


def test_tc01_valid(client):
    response = submit(client)
    assert (response.status_code, response.headers["location"]) == (303, "/home")
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    signed = client.cookies["session"]
    assert json.loads(base64.b64decode(TimestampSigner(SECRET).unsign(signed))) == {"user_id": 1}
    home = client.get("/home")
    assert home.status_code == 200 and "Đăng nhập thành công." in home.text


@pytest.mark.parametrize(("name", "password"), [("demo", "wrong123"), ("absent", "demo123")],
                         ids=["a-wrong-password", "b-unknown-user"])
def test_tc02_rejected(client, name, password):
    response = submit(client, name, password)
    assert response.status_code == 401
    assert response.content == LoginUI.render(A2).body
    assert "session" not in client.cookies
    denied(client)


@pytest.mark.parametrize("verification", [True, False])
def test_tc02_dummy_hash(verification):
    repo, hasher = Mock(), Mock()
    repo.find_by_username.return_value = None
    hasher.verify.return_value = verification
    service = AuthService(repo, hasher, "test-dummy")
    assert service.authenticate("absent", "x") is None
    repo.find_by_username.assert_called_once_with("absent")
    hasher.verify.assert_called_once_with("x", "test-dummy")


@pytest.mark.parametrize("fields", [
    {"password": "x"}, {"username": "demo"}, {}, {"username": "", "password": "x"},
    {"username": "demo", "password": ""}, {"username": "", "password": ""},
    {"username": "  ", "password": "x"},
], ids=["a-missing", "b-missing", "c-missing", "a-empty", "b-empty", "c-empty", "whitespace"])
def test_tc03_incomplete(client, fields):
    with patch.object(AuthService, "authenticate") as authenticate:
        response = client.post("/login", data=fields)
        authenticate.assert_not_called()
    assert response.status_code == 400
    assert response.content == LoginUI.render(A1).body
    assert "session" not in client.cookies
    denied(client)


def test_tc04_home_requires_session(client):
    denied(client)


def test_tc05_refresh_and_authenticated_login(client):
    assert submit(client).status_code == 303
    for _ in range(2):
        assert client.get("/home").status_code == 200
    for response in [client.get("/login"), submit(client, "", "")]:
        assert (response.status_code, response.headers["location"]) == (303, "/home")


def test_tc06_storage(tmp_path):
    repo = UserRepository(tmp_path / "users.db")
    repo.initialize()
    user = repo.find_by_username("demo")
    assert user.password_hash != "demo123"
    assert PasswordHasher.verify("demo123", user.password_hash)
    assert not PasswordHasher.verify("incorrect", user.password_hash)
    assert PasswordHasher.hash("demo123").split("$")[2] != user.password_hash.split("$")[2]
    with closing(sqlite3.connect(repo.db_path)) as db, db:
        columns = db.execute("PRAGMA table_info(users)").fetchall()
        assert [(c[1], c[2], c[3], c[5]) for c in columns] == [
            ("id", "INTEGER", 0, 1), ("username", "TEXT", 1, 0), ("password_hash", "TEXT", 1, 0)]
        assert "AUTOINCREMENT" in db.execute(
            "SELECT sql FROM sqlite_master WHERE name='users'").fetchone()[0]
        for values in [("demo", "x"), (None, "x"), ("other", None)]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute("INSERT INTO users(username,password_hash) VALUES (?,?)", values)
    repo.initialize()
    assert repo.find_by_username("demo") == user


@pytest.mark.parametrize("value", ["invalid", "pbkdf2-sha256$600000$zz$ff",
                                    "pbkdf2-sha256$600000$00$00", "old$999999999$00$ff"])
def test_tc06_malformed_hash(value):
    assert not PasswordHasher.verify("p", value)


def test_tc07_form(client):
    response = client.get("/login")
    assert response.status_code == 200
    for fragment in ['lang="vi"', 'method="post"', 'action="/login"', 'name="username"',
                     'name="password" type="password"', 'for="password"', 'for="username"']:
        assert fragment in response.text
    assert b"&lt;tag&gt;" in LoginUI.render("<tag>").body


def test_tc08_literal_username(client):
    response = submit(client, "O'Reilly --", "demo123")
    assert response.status_code == 401
    denied(client)


@pytest.mark.parametrize(("password", "status"), [("", 400), ("wrong123", 401)])
def test_tc09_retry(client, password, status):
    assert submit(client, password=password).status_code == status
    denied(client)
    assert submit(client).status_code == 303
    assert client.get("/home").status_code == 200


def test_tc10_tampered_cookie(client):
    assert submit(client).status_code == 303
    payload, timestamp, signature = client.cookies["session"].split(".")
    changed = ("A" if signature[0] != "A" else "B") + signature[1:]
    client.cookies.clear()
    client.cookies.set("session", ".".join([payload, timestamp, changed]))
    denied(client)


def test_password_spaces_preserved(client):
    assert submit(client, password=" demo123 ").status_code == 401
    assert submit(client, password=" ").status_code == 401
    denied(client)
