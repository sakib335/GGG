"""
Tzr X Storm web panel for main3.py  (written for this bot base only).

  /               single dashboard (templates/dashboard.html, one self-contained file)

Sign In / Sign Up (auth.py). Every user only sees and controls the bots they started themselves.

main3.py calls:  webpanel.attach(<main3 module>)  then  await webpanel.start_web_server()
All bot engine code stays in main3.py / br_engine.py.
"""
import asyncio
import json
import os
import re
import secrets
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import aiohttp
import aiohttp.web as web
import httpx
import auth
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
STATIC_DIR = os.path.join(CURRENT_DIR, "static")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "20000"))
MAX_BOTS_PER_VISITOR = int(os.environ.get("MAX_BOTS_PER_VISITOR", "0"))

F_HISTORY = os.path.join(CURRENT_DIR, "history.json")
F_OWNERS = os.path.join(CURRENT_DIR, "owners.json")
F_GLORY = os.path.join(CURRENT_DIR, "bot_glory.json")          # glory given by each visitor's bots
F_GGLORY = os.path.join(CURRENT_DIR, "guild_glory_track.json")  # guild glory baseline + history
# Optional: URL template for the real guild badge image, e.g. https://cdn.example.com/clan/{badge}.png
GUILD_BADGE_URL = os.environ.get("GUILD_BADGE_URL", "").strip()

_core = None
_lock = threading.Lock()


def attach(core):
    global _core
    _core = core
    try:
        core.bot_state.glory_hook = _on_glory
    except Exception:
        pass


def _st():
    return _core.bot_state


def _log(msg, level="info"):
    try:
        _st().log(msg, level)
    except Exception:
        pass


# ------------------------------------------------------------------ storage
def _jload(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, type(default)) else default
    except Exception:
        return default


def _jsave(path, data):
    with _lock:
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1, ensure_ascii=False)
            os.replace(tmp, path)
        except Exception:
            pass


def _history(vid: str) -> list:
    return _jload(F_HISTORY, {}).get(vid, [])


def _add_history(vid: str, item: dict):
    d = _jload(F_HISTORY, {})
    d[vid] = (d.get(vid, []) + [item])[-50:]
    _jsave(F_HISTORY, d)


def _owners() -> dict:
    return _jload(F_OWNERS, {})


def _set_owner(ids, username):
    d = _owners()
    for i in ids:
        if i:
            d[str(i)] = username
    _jsave(F_OWNERS, d)


def _owned(username: str) -> set:
    return {k for k, v in _owners().items() if v == username}


# ------------------------------------------------------------------ glory tracking
def _on_glory(acc, n):
    """Called by BotState.add_bot_glory: add the glory to the owner's per-guild counter."""
    if not acc:
        return
    ids = {str(acc.get(k) or "") for k in ("uid", "auth_uid", "account_id")} - {""}
    owners = _owners()
    owner = next((owners[i] for i in ids if i in owners), None)
    if not owner:
        return
    gid = str(acc.get("clan_id") or "")
    d = _jload(F_GLORY, {})
    o = d.setdefault(owner, {"total": 0, "guilds": {}})
    o["total"] = int(o.get("total", 0)) + n
    if gid.isdigit():
        g = o["guilds"].setdefault(gid, {"bots": 0, "last": 0})
        g["bots"] = int(g.get("bots", 0)) + n
        g["last"] = int(time.time())
    _jsave(F_GLORY, d)
    _vlog(owner, f"🎖️ +{n} glory · {acc.get('nickname') or acc.get('uid')} → guild {gid or '-'}", "success")


def _glory_of(owner: str) -> dict:
    return _jload(F_GLORY, {}).get(owner, {"total": 0, "guilds": {}})


def _track_guild(g: dict):
    """Remember the first glory value we saw for a guild (baseline) and keep a small history."""
    gid = str(g.get("id") or "")
    if not gid or not g.get("ok"):
        return
    d = _jload(F_GGLORY, {})
    now = int(time.time())
    e = d.get(gid)
    if not e:
        e = {"base_total": g["total_glory"], "base_weekly": g["weekly_glory"], "first_seen": now, "hist": []}
    h = e.setdefault("hist", [])
    if not h or now - h[-1]["t"] >= 60 or h[-1]["total"] != g["total_glory"]:
        h.append({"t": now, "total": g["total_glory"], "weekly": g["weekly_glory"]})
        del h[:-60]
    d[gid] = e
    _jsave(F_GGLORY, d)


def _guild_glory_view(gid: str) -> dict:
    e = _jload(F_GGLORY, {}).get(gid) or {}
    hit = _guild_cache.get(gid)
    g = hit["data"] if hit and hit["data"].get("ok") else None
    if not g or not e:
        return {}
    return {"base_total": e.get("base_total", 0), "base_weekly": e.get("base_weekly", 0),
            "first_seen": e.get("first_seen", 0),
            "gained_total": max(0, g["total_glory"] - int(e.get("base_total", 0))),
            "gained_weekly": max(0, g["weekly_glory"] - int(e.get("base_weekly", 0))),
            "hist": [{"t": x["t"], "total": x["total"]} for x in e.get("hist", [])[-30:]]}


# ------------------------------------------------------------------ helpers
def _ip(request) -> str:
    return (request.headers.get("X-Forwarded-For") or request.remote or "").split(",")[0].strip()


def J(data, status=200):
    return web.json_response(data, status=status)


_VID_RE = re.compile(r"[A-Za-z0-9_-]{16,64}")


def _session(request) -> dict:
    """Anonymous per-browser identity (set by guard middleware)."""
    return {"username": request["vid"]}


# ------------------------------------------------------------------ per-visitor activity log
_vlogs: dict = {}
_MAX_VISITOR_LOGS = 600


def _vlog(vid, msg, level="info"):
    """Activity log shown on the dashboard. Each visitor only ever sees their own lines."""
    if not vid:
        return
    if vid not in _vlogs and len(_vlogs) >= _MAX_VISITOR_LOGS:
        _vlogs.pop(next(iter(_vlogs)), None)
    d = _vlogs.setdefault(vid, [])
    d.append({"t": int(time.time()), "level": level, "msg": str(msg)[:300]})
    if len(d) > 120:
        del d[:-120]


# ------------------------------------------------------------------ guild info (name / level)
_guild_cache: dict = {}
_guild_inflight: set = set()
_lookup_hits: dict = {}
GUILD_TTL = 40


def _default_base(region: str) -> str:
    return "https://client.ind.freefiremobile.com" if str(region).upper() == "IND" \
        else "https://clientbp.ppmainecoonghj.com"


def _fix_url(u: str, region: str) -> str:
    u = str(u or "").strip().rstrip("/") or _default_base(region)
    return u if u.startswith(("http://", "https://")) else "https://" + u


async def _guild_token(region: str):
    """Any valid bot token works for a guild lookup. Order: token cache -> running bots -> fresh login."""
    now = time.time()
    try:
        for e in list(_core._load_token_cache().values()):
            if isinstance(e, dict) and e.get("token"):
                age = now - float(e.get("cached_at") or e.get("timestamp") or 0)
                if age < 3000:
                    return str(e["token"]), _fix_url(e.get("server_url"), region)
    except Exception:
        pass
    for a in list(_st().accounts.values()):
        if a.get("token"):
            return str(a["token"]), _default_base(region)
    try:
        for a in _jload(_core.ACCOUNTS_FILE, [])[:2]:
            ad = await asyncio.wait_for(_core.br_engine.process_account_uid_pass(
                str(a.get("uid")), str(a.get("password", "")), region_hint=region), 25)
            if isinstance(ad, dict) and ad.get("token"):
                return str(ad["token"]), _fix_url(ad.get("server_url"), region)
    except Exception:
        pass
    return "", _default_base(region)


async def fetch_guild(cid: str, region: str = "BD", force: bool = False) -> dict:
    cid = str(cid or "").strip()
    if not cid.isdigit() or len(cid) > 18:
        return {"ok": False, "error": "Guild ID numbers only"}
    hit = _guild_cache.get(cid)
    if hit and not force and time.time() - hit["ts"] < (GUILD_TTL if hit["data"].get("ok") else 15):
        return hit["data"]
    tok, base = await _guild_token(region)
    if not tok:
        return {"ok": False, "error": "no_token",
                "message": "Guild info abhi nahi mil sakti (koi login token nahi). Pehle bots start karo."}
    out = {"ok": False, "error": "Guild nahi mila"}
    try:
        info = _core.infoClan_pb2
        req = info.GuildReq()
        req.guildId = int(cid)
        req.garena = 1
        payload = AES.new(_core.AES_KEY, AES.MODE_CBC, _core.AES_IV).encrypt(pad(req.SerializeToString(), AES.block_size))
        hdrs = {
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
            "ReleaseVersion": "OB55", "X-Unity-Version": "2018.4.12f1",
        }
        r = None
        for verify in (True, False):
            try:
                async with httpx.AsyncClient(timeout=10.0, verify=verify) as hc:
                    r = await hc.post(f"{base}/GetClanMainPageInfo", headers=hdrs, content=payload)
                break
            except httpx.ConnectError:
                continue
        if r is not None and r.status_code == 200 and len(r.content) >= 10:
            resp = info.GuildInfoResponse()
            resp.ParseFromString(r.content)
            gi = resp.guildInfo
            if gi.clanName:
                badge = int(gi.badge or 0)
                out = {"ok": True, "id": str(gi.clanId or cid), "name": str(gi.clanName),
                       "level": int(gi.clanLevel or 1), "members": int(gi.memberNum or 0),
                       "capacity": int(gi.capacity or 0), "region": str(gi.region or region),
                       "slogan": str(gi.slogan or gi.description or "")[:120], "ts": int(time.time()),
                       # guild glory (game field names: totalActivity / weeklyActivity)
                       "total_glory": int(gi.totalActivity or 0), "weekly_glory": int(gi.weeklyActivity or 0),
                       "honor": int(gi.honorPoints or 0),
                       # guild image: badge id + optional real image url (GUILD_BADGE_URL) -> UI falls back to emblem
                       "badge": badge,
                       "badge_url": GUILD_BADGE_URL.replace("{badge}", str(badge)) if GUILD_BADGE_URL else ""}
                _track_guild(out)
        elif r is not None and r.status_code in (401, 403):
            out = {"ok": False, "error": "token_expired", "message": "Token expire ho gaya, thodi der baad try karo."}
    except Exception as e:
        out = {"ok": False, "error": "lookup_failed", "message": f"Guild lookup fail: {str(e)[:80]}"}
    if out.get("ok") or out.get("error") == "Guild nahi mila":
        _guild_cache[cid] = {"ts": time.time(), "data": out}
    return out


async def _bg_guild(cid: str, region: str):
    try:
        await fetch_guild(cid, region, force=True)
    finally:
        _guild_inflight.discard(cid)


# ------------------------------------------------------------------ bots
def _ids_of(uid: str) -> set:
    st = _st()
    uid = str(uid)
    return {uid, str(st.game_to_auth_id.get(uid) or ""), str(st.auth_to_game_id.get(uid) or "")} - {""}


def stop_user_bots(username: str) -> int:
    """Stop every bot of this visitor, remove them from the panel and free their slots."""
    st = _st()
    n = 0
    mine = _owned(username)
    for k in mine:
        ids = _ids_of(k) | {k}
        for kk in ids:
            st.account_credentials.pop(kk, None)
            w = st.account_workers.pop(kk, None)
            if w is not None:
                try:
                    w.cancel()
                except Exception:
                    pass
                n += 1
            try:
                st.close_writers_for_account(kk)
            except Exception:
                pass
            st.accounts.pop(kk, None)
            try:
                st.paused.discard(kk)
            except Exception:
                pass
    owners = _owners()
    for k in mine:
        owners.pop(k, None)
    _jsave(F_OWNERS, owners)
    _vlog(username, f"⏹ Stopped & removed {len(mine)} bot(s)", "warning")
    return n


def spawn_bot(uid, password, region, fallback_clan, acc_id, nick, gid, clan_label=""):
    """Same steps as main3.main() for every launched bot."""
    st = _st()
    st.account_credentials[uid] = {"uid": uid, "password": password, "region": region,
                                   "clan": fallback_clan, "group_id": gid}
    st.register_account(uid=acc_id, nickname=nick, region=region, level=2, exp=48, likes=0,
                        auth_uid=uid, group_id=gid, clan_id=(clan_label or fallback_clan or ""))
    st.update_status(acc_id, "CONNECTING", 0)
    st.account_workers[uid] = asyncio.create_task(_core.br_engine.account_loop_guest(
        uid, password, region_override=region, clan_override=fallback_clan, group_id=gid))


def _create_accounts_blocking(region: str, total: int, cb=None, deadline_s: int = 300):
    fc = _core.fast_creator
    fc.VERBOSE = False
    accounts, lock, stop = [], threading.Lock(), threading.Event()
    t_end = time.time() + deadline_s

    def worker():
        fails = 0
        while not stop.is_set():
            if time.time() > t_end:
                stop.set()
                return
            try:
                res = fc.create_one(region, stop_evt=stop)
            except Exception:
                res = None
            if res:
                fails = 0
                with lock:
                    if len(accounts) >= total:
                        stop.set()
                        return
                    accounts.append(res)
                    n = len(accounts)
                    if cb:
                        cb(n, f"Created {n}/{total} · {res.get('name')} (UID {res.get('uid')})")
                    if n >= total:
                        stop.set()
                        return
            else:
                fails += 1
                if cb and fails % 6 == 0:
                    cb(len(accounts), f"Retrying... created {len(accounts)}/{total}")
                time.sleep(min(1.5, 0.1 * fails))

    while len(accounts) < total and time.time() < t_end:
        stop.clear()
        with ThreadPoolExecutor(max_workers=fc.THREADS_COUNT) as ex:
            for f in [ex.submit(worker) for _ in range(fc.THREADS_COUNT)]:
                f.result()
    return accounts[:total]


async def launch_flow(total: int, region: str, clan_id, owner: Optional[str] = None) -> int:
    """Create accounts -> login/bio/banner/guild setup -> start the squad. Returns bots launched."""
    st = _st()
    if st.creating:
        return 0
    st.creating = True
    st.create_progress = []
    st.create_meta = {"active": True, "step": 0, "done": 0, "total": total, "region": region,
                      "clan_id": clan_id or "", "started_at": time.time(),
                      "stage_text": f"Creating {total} {region} accounts...", "owner": owner or ""}
    launched = 0

    def L(msg, level="info"):
        _log(msg, level)
        _vlog(owner, msg, level)

    def cb(n, text):
        st.create_meta["done"] = n
        st.create_meta["stage_text"] = text
        L(f"🆕 {text}")

    try:
        L(f"🚀 Starting {total} bots for guild {clan_id or '-'} ({region})")
        accounts = await asyncio.to_thread(_create_accounts_blocking, region, total, cb)
        if not accounts:
            L(f"❌ No verified accounts were created (0/{total})", "error")
            return 0
        L(f"✅ Accounts created: {len(accounts)}/{total}", "success" if len(accounts) >= total else "warning")
        if clan_id:
            for a in accounts:
                a["clan_id"] = str(clan_id)
        try:
            _core.fast_creator.save_accounts(accounts)
        except Exception as e:
            L(f"⚠ accounts.json not saved: {e}", "warning")
        if owner:
            _set_owner([x for a in accounts for x in (str(a.get("uid") or ""), str(a.get("account_id") or ""))], owner)
        st.create_meta["stage_text"] = "Login, Bio, Banner & Guild join..."
        failed = await _core._post_create_setup(accounts, region, clan_id)
        st.create_meta["stage_text"] = f"Launching {len(accounts)} bot(s)..."
        ts = int(getattr(_core, "TEAM_SIZE", 4) or 4)
        batch = int(time.time()) % 100000
        for idx, a in enumerate(accounts):
            uid = str(a["uid"])
            fallback = str(clan_id) if (clan_id and uid in failed) else None
            spawn_bot(uid, str(a["password"]), region, fallback, str(a.get("account_id") or uid),
                      str(a.get("name") or f"TZR_{uid[-4:]}"), f"squad_{batch}_{(idx // ts) + 1}",
                      clan_label=str(clan_id or ""))
            launched += 1
            st.create_meta["done"] = idx + 1
            await asyncio.sleep(0.35)
        L(f"✅ {launched} bot(s) launched", "success")
    except Exception as e:
        L(f"❌ Launch error: {e}", "error")
    finally:
        st.creating = False
        st.create_meta["active"] = False
    return launched


def _bot_view(a: dict) -> dict:
    v = {k: a.get(k) for k in ("uid", "auth_uid", "nickname", "region", "level", "status", "is_paused",
                               "matches", "glory", "gained_exp", "active_matches", "clan_id", "group_id", "last_match_time")}
    # The real pause flag lives in bot_state.paused. Match tasks keep overwriting the status text
    # (ONLINE / IN_MATCH ...), so never trust the status field for "paused".
    try:
        st = _st()
        paused = bool(st.is_paused(str(a.get("uid"))) or (a.get("auth_uid") and st.is_paused(str(a.get("auth_uid")))))
    except Exception:
        paused = bool(a.get("is_paused"))
    v["is_paused"] = paused
    if paused:
        v["status"] = "PAUSED"
    return v


ONLINE_WORDS = ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING")


# ------------------------------------------------------------------ middleware
PUBLIC_PAGES = {"/login", "/signup"}
PUBLIC_API = {"/api/ping", "/api/auth/login", "/api/auth/signup", "/api/auth/logout", "/api/auth/me"}


@web.middleware
async def guard(request, handler):
    path = request.path
    user = auth.user_from_request(request)
    public = (path in PUBLIC_PAGES or path in PUBLIC_API or path.startswith("/static/")
              or path in ("/sw.js", "/music.mp3"))
    if not user and not public:
        if path.startswith("/api/"):
            return J({"ok": False, "error": "auth", "message": "Please sign in again."}, 401)
        raise web.HTTPFound("/login")
    if user and path in PUBLIC_PAGES:
        raise web.HTTPFound("/")
    request["vid"] = user or ""
    try:
        resp = await handler(request)
    except web.HTTPException as e:
        resp = e
    if not path.startswith("/api/ping") and path != "/music.mp3" and not path.startswith("/static/"):
        try:
            resp.headers["Cache-Control"] = "no-store, max-age=0"
        except Exception:
            pass
    if isinstance(resp, web.HTTPException) and not isinstance(resp, web.Response):
        raise resp
    return resp


# ------------------------------------------------------------------ pages
def _page(name):
    async def h(request):
        p = os.path.join(TEMPLATES_DIR, name)
        if not os.path.exists(p):
            return web.Response(text=f"{name} not found", content_type="text/html", status=404)
        with open(p, "r", encoding="utf-8") as f:
            return web.Response(text=f.read(), content_type="text/html")
    return h


async def music(request):
    p = os.path.join(STATIC_DIR, "music.mp3")
    if not os.path.exists(p):
        return web.Response(status=404, text="music not found")
    resp = web.FileResponse(p)          # supports Range, so seeking works
    resp.content_type = "audio/mpeg"
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


async def sw_js(request):
    p = os.path.join(STATIC_DIR, "sw.js")
    resp = web.FileResponse(p)
    resp.content_type = "application/javascript"
    resp.headers["Service-Worker-Allowed"] = "/"
    return resp


async def root(request):
    return await _page("dashboard.html")(request)


# ------------------------------------------------------------------ api
async def api_ping(request):
    return J({"pong": True})


async def api_me(request):
    name = _session(request)["username"]
    return J({"ok": True, "username": name, "bots": len(_owned(name)), "max_bots": MAX_BOTS_PER_VISITOR})


# ------------------------------------------------------------------ user api
async def api_stats(request):
    s = _session(request)
    st = _st()
    owned = _owned(s["username"])
    accs = [a for a in st.accounts.values()
            if any(str(a.get(k) or "") in owned for k in ("uid", "auth_uid", "account_id"))]
    view = [_bot_view(a) for a in accs]
    online = sum(1 for a in view if not a["is_paused"] and any(w in str(a["status"]).upper() for w in ONLINE_WORDS))
    meta = st.create_meta or {}
    mine = meta.get("owner") == s["username"]
    guilds = {}
    for v in view:
        gid = str(v.get("clan_id") or "")
        if not gid.isdigit() or gid in guilds:
            continue
        hit = _guild_cache.get(gid)
        guilds[gid] = hit["data"] if hit and hit["data"].get("ok") else {"ok": False}
        if (not hit or time.time() - hit["ts"] > GUILD_TTL) and gid not in _guild_inflight:
            _guild_inflight.add(gid)
            asyncio.create_task(_bg_guild(gid, str(v.get("region") or "BD")))
    gl = _glory_of(s["username"])
    for gid in list(guilds):
        guilds[gid] = dict(guilds[gid])
        guilds[gid]["track"] = _guild_glory_view(gid)
        guilds[gid]["bots_glory"] = int((gl.get("guilds", {}).get(gid) or {}).get("bots", 0))
        guilds[gid]["live_bots_glory"] = sum(int(v.get("glory") or 0) for v in view if str(v.get("clan_id")) == gid)
    return J({"ok": True, "accounts": view, "total_accounts": len(view), "total_online": online,
              "my_glory": int(gl.get("total", 0)), "session_glory": sum(int(v.get("glory") or 0) for v in view),
              "guilds": guilds, "logs": _vlogs.get(s["username"], [])[-80:],
              "creating": bool(st.creating) and mine, "busy": bool(st.creating),
              "max_bots": MAX_BOTS_PER_VISITOR,
              "create_meta": meta if mine else {}})


async def api_account_action(request):
    s = _session(request)
    b = await request.json()
    uid = str(b.get("uid", "")).strip()
    action = request.path.rsplit("/", 1)[-1]
    if not (_ids_of(uid) & _owned(s["username"])):
        return J({"ok": False, "error": "Not your bot"}, 403)
    st = _st()
    if action == "pause":
        # explicit state from the dashboard (idempotent); falls back to a plain toggle
        want = b.get("state")
        state = st.toggle_pause(uid, bool(want) if want is not None else None)
        _vlog(s["username"], f"{'⏸ Paused' if state else '▶ Resumed'} bot {uid}")
        return J({"ok": True, "paused": bool(state)})
    # restart
    key = st._resolve_uid(uid)
    auth = str(st.game_to_auth_id.get(key) or st.game_to_auth_id.get(uid) or uid)
    cred = st.account_credentials.get(auth) or st.account_credentials.get(uid)
    if not cred:
        for a in _jload(_core.ACCOUNTS_FILE, []):
            if str(a.get("uid")) in (auth, uid) or str(a.get("account_id")) in (auth, uid):
                cred = {"uid": str(a["uid"]), "password": str(a.get("password", "")),
                        "region": str(a.get("region") or "BD").upper(), "clan": None, "group_id": "default"}
                break
    if not cred or not cred.get("password"):
        return J({"ok": False, "error": "Account not found"})
    old = st.account_workers.pop(cred["uid"], None)
    if old:
        old.cancel()
    st.toggle_pause(uid, False)
    st.account_credentials[cred["uid"]] = cred
    st.account_workers[cred["uid"]] = asyncio.create_task(_core.br_engine.account_loop_guest(
        cred["uid"], cred["password"], region_override=cred["region"], clan_override=cred.get("clan"),
        group_id=cred.get("group_id", "default")))
    st.update_status(key, "CONNECTING", 0)
    _log(f"🔄 Restarted bot {cred['uid']}")
    _vlog(s["username"], f"🔄 Restarted bot {cred['uid']}")
    return J({"ok": True})


async def api_start_guild(request):
    s = _session(request)
    b = await request.json()
    gid = str(b.get("clan_id") or b.get("guild_id") or "").strip()
    try:
        count = int(b.get("count", 4))
    except Exception:
        count = 4
    region = str(b.get("region", "BD")).upper()
    name = s["username"]
    if not gid.isdigit():
        return J({"ok": False, "error": "Guild ID must contain numbers only"})
    if count != 4:
        return J({"ok": False, "error": "Sirf 4 bots allowed hain"})
    if region not in ("BD", "IND"):
        return J({"ok": False, "error": "Region must be BD or IND"})
    if MAX_BOTS_PER_VISITOR > 0 and len(_owned(name)) + count > MAX_BOTS_PER_VISITOR:
        return J({"ok": False, "error": f"Limit {MAX_BOTS_PER_VISITOR} bots per browser. Pehle purane bots stop karo."})
    if _st().creating:
        return J({"ok": False, "error": "Server is creating another squad, try again in a minute"})
    _vlog(name, f"📝 Request: 4 bots -> guild {gid} ({region})")
    _add_history(name, {"guild_id": gid, "count": count, "region": region, "at": time.time()})

    async def run():
        try:
            await launch_flow(count, region, gid, owner=name)
        except Exception as e:
            _log(f"❌ {name}: {e}", "error")
            _vlog(name, f"❌ {e}", "error")

    asyncio.create_task(run())
    return J({"ok": True})


async def api_stop_all(request):
    n = stop_user_bots(_session(request)["username"])
    return J({"ok": True, "stopped": n})


async def api_guild(request):
    name = _session(request)["username"]
    now = time.time()
    hits = [t for t in _lookup_hits.get(name, []) if now - t < 60]
    if len(hits) >= 20:
        return J({"ok": False, "error": "Bahut zyada checks, 1 minute ruko"})
    hits.append(now)
    _lookup_hits[name] = hits
    q = request.rel_url.query
    region = str(q.get("region", "BD")).upper()
    data = await fetch_guild(q.get("id", ""), region if region in ("BD", "IND") else "BD")
    if data.get("ok"):
        data = dict(data, track=_guild_glory_view(str(data.get("id"))))
    return J(data)


async def api_logs_clear(request):
    _vlogs.pop(_session(request)["username"], None)
    return J({"ok": True})


async def api_history(request):
    return J({"ok": True, "history": list(reversed(_history(_session(request)["username"])))[:30]})


# ------------------------------------------------------------------ background loops
def _public_url() -> str:
    u = os.environ.get("KEEPALIVE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or ""
    if not u:
        for k in ("RAILWAY_PUBLIC_DOMAIN", "REPLIT_DEV_DOMAIN", "KOYEB_PUBLIC_DOMAIN"):
            if os.environ.get(k):
                u = "https://" + os.environ[k]
                break
    return u.rstrip("/")


async def _keepalive_loop():
    """Free hosts sleep when nobody visits -> ping our own URL every 4 minutes."""
    url = _public_url()
    if not url:
        return
    while True:
        await asyncio.sleep(240)
        try:
            async with httpx.AsyncClient(timeout=15.0) as hc:
                await hc.get(f"{url}/api/ping")
        except Exception:
            pass


# ------------------------------------------------------------------ app
def create_app() -> web.Application:
    app = web.Application(middlewares=[guard])
    r = app.router
    r.add_get("/", root)
    r.add_get("/dashboard", root)
    r.add_get("/login", _page("auth.html"))
    r.add_get("/signup", _page("auth.html"))
    r.add_get("/sw.js", sw_js)
    if os.path.isdir(STATIC_DIR):
        r.add_static("/static/", STATIC_DIR)
    auth.add_routes(r)
    r.add_get("/music.mp3", music)
    r.add_get("/api/ping", api_ping)
    r.add_get("/api/me", api_me)
    r.add_get("/api/stats", api_stats)
    r.add_post("/api/account/pause", api_account_action)
    r.add_post("/api/account/restart", api_account_action)
    r.add_post("/api/start", api_start_guild)
    r.add_post("/api/stop_all", api_stop_all)
    r.add_get("/api/history", api_history)
    r.add_get("/api/guild", api_guild)
    r.add_post("/api/logs/clear", api_logs_clear)
    return app


async def start_web_server():
    runner = web.AppRunner(create_app())
    await runner.setup()
    try:
        await web.TCPSite(runner, HOST, PORT).start()
    except OSError as exc:
        _core.print_error(f"Web panel port {PORT} busy ({exc}). Bots keep running without the panel.")
        return None
    _core.print_success(f"Web panel live: http://localhost:{PORT}/")
    asyncio.create_task(_keepalive_loop())
    return runner
