# -*- coding: utf-8 -*-
"""Sign In / Sign Up for the TZR dashboard (users.json + signed session cookie)."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time

import aiohttp.web as web

DIR = os.path.dirname(os.path.abspath(__file__))
F_USERS = os.path.join(DIR, "users.json")
F_SECRET = os.path.join(DIR, "secret.key")
COOKIE = "tzr_session"
SESSION_DAYS = 30
USER_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
_lock = threading.Lock()
_attempts: dict = {}          # ip -> [timestamps]


def _secret() -> bytes:
    env = os.environ.get("SECRET_KEY")
    if env:
        return env.encode()
    try:
        with open(F_SECRET, "rb") as f:
            return f.read()
    except Exception:
        k = secrets.token_bytes(32)
        try:
            with open(F_SECRET, "wb") as f:
                f.write(k)
        except Exception:
            pass
        return k


SECRET = _secret()


def _load() -> dict:
    try:
        with open(F_USERS, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict):
    tmp = F_USERS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, F_USERS)


def _hash(pw: str, salt: bytes = None) -> str:
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + salt.hex() + "$" + h.hex()


def _verify(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        calc = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def make_token(username: str) -> str:
    exp = int(time.time()) + SESSION_DAYS * 86400
    body = base64.urlsafe_b64encode(f"{username}|{exp}".encode()).decode()
    sig = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def user_from_request(request):
    """Return the logged-in username (original casing) or None."""
    tok = request.cookies.get(COOKIE, "")
    try:
        body, sig = tok.rsplit(".", 1)
        good = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, good):
            return None
        username, exp = base64.urlsafe_b64decode(body.encode()).decode().rsplit("|", 1)
        if int(exp) < time.time():
            return None
        u = _load().get(username.lower())
        return u["username"] if u else None
    except Exception:
        return None


def _ip(request) -> str:
    return (request.headers.get("X-Forwarded-For") or request.remote or "").split(",")[0].strip()


def _too_many(ip: str, limit=10, window=300) -> bool:
    now = time.time()
    lst = [t for t in _attempts.get(ip, []) if now - t < window]
    _attempts[ip] = lst
    return len(lst) >= limit


def _hit(ip: str):
    _attempts.setdefault(ip, []).append(time.time())


def _set_cookie(resp, username: str, secure: bool):
    resp.set_cookie(COOKIE, make_token(username), max_age=SESSION_DAYS * 86400,
                    httponly=True, samesite="Lax", secure=secure, path="/")


def _is_https(request) -> bool:
    return request.secure or request.headers.get("X-Forwarded-Proto", "") == "https"


async def _body(request) -> dict:
    try:
        d = await request.json()
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


async def api_signup(request):
    ip = _ip(request)
    if _too_many(ip, limit=8, window=600):
        return web.json_response({"ok": False, "error": "Too many attempts. Thodi der baad try karo."}, status=429)
    _hit(ip)
    d = await _body(request)
    username = str(d.get("username", "")).strip()
    pw = str(d.get("password", ""))
    if not USER_RE.match(username):
        return web.json_response({"ok": False, "error": "Username 3-20 chars: sirf letters, numbers, _"}, status=400)
    if len(pw) < 6 or len(pw) > 128:
        return web.json_response({"ok": False, "error": "Password kam se kam 6 characters ka rakho."}, status=400)
    with _lock:
        users = _load()
        if username.lower() in users:
            return web.json_response({"ok": False, "error": "Ye username pehle se liya hua hai."}, status=409)
        users[username.lower()] = {"username": username, "pw": _hash(pw), "created": int(time.time())}
        _save(users)
    resp = web.json_response({"ok": True, "username": username})
    _set_cookie(resp, username, _is_https(request))
    return resp


async def api_login(request):
    ip = _ip(request)
    if _too_many(ip):
        return web.json_response({"ok": False, "error": "Too many attempts. Thodi der baad try karo."}, status=429)
    d = await _body(request)
    username = str(d.get("username", "")).strip()
    pw = str(d.get("password", ""))
    u = _load().get(username.lower())
    if not u or not _verify(pw, u["pw"]):
        _hit(ip)
        return web.json_response({"ok": False, "error": "Username ya password galat hai."}, status=401)
    resp = web.json_response({"ok": True, "username": u["username"]})
    _set_cookie(resp, u["username"], _is_https(request))
    return resp


async def api_logout(request):
    resp = web.json_response({"ok": True})
    resp.del_cookie(COOKIE, path="/")
    return resp


async def api_auth_me(request):
    u = user_from_request(request)
    if not u:
        return web.json_response({"ok": False, "error": "auth"}, status=401)
    return web.json_response({"ok": True, "username": u})


def add_routes(router):
    router.add_post("/api/auth/signup", api_signup)
    router.add_post("/api/auth/login", api_login)
    router.add_post("/api/auth/logout", api_logout)
    router.add_get("/api/auth/me", api_auth_me)
