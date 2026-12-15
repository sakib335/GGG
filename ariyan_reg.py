# ═══════════════════════════════════════════════════════════════
#  TZR AUTO REGISTRAR (BD / IND) — NO TOKEN SAVE
#  ✅ Account name = 丅ꫝɪ፝֟ᴍᥙη + superscript digits (UTF-8, 12 chars)
#  ✅ 4 threads default, 4 accounts, ultra fast
#  ✅ Saves ONLY uid, password, account_id, name, region (NO jwt_token)
#  ✅ main3.py generates fresh token later
# ═══════════════════════════════════════════════════════════════

import hmac, hashlib, requests, string, random, json, base64, re, time, os, sys
import uuid, threading
from datetime import datetime
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3
urllib3.disable_warnings()

# ═══════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════
BASE_NAME     = "TZR"        # exactly 6 codepoints
NAME_LEN      = 12                  # 6 base + 6 superscript
THREADS       = 4
THREADS_COUNT = 4                   # main3.py compatibility (default 4)
TARGET        = 4
VERBOSE       = True                # main3.py compatibility
PASSWORD_PFX  = "TZRBHAI"

REGIONS  = {"1": ("BD", "bn"), "2": ("IND", "hi")}
LANG_MAP = {"BD": "bn", "IND": "hi", "IN": "hi"}

API_BASE   = "https://100067.connect.garena.com"
MAJOR_BASE = "https://loginbp.ppmainecoonghj.com"
API_KEY    = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

DEFAULT_AES_KEY = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
DEFAULT_AES_IV  = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])

REG_HEADERS = {
    "Connection": "Keep-Alive",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=utf-8",
    "Host": "100067.connect.garena.com",
}

COOKIE_POOL = [
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7JixXpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv",
    "datadome=oYpIhVco_RFvLHe_T9KFd5wuY0gcQuNfrlt4rHJY5QOkwv4TGt8gPMK32MbHuBdzJyfXnXlfzNZT_2tHr2kys8AMYT2~T71QP1S78_7Pdx4JLOXdSrflPT6cOX2vsyJh",
    "datadome=xJ8LmPnQvRtYbKc2dWfGhS4eZa9iUjM3oXpN6qT1vR7yL5kC8mB0nD4fH2gE6aJ",
]

MAJOR_HEADERS = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept-Encoding": "deflate, gzip",
    "X-GA-SV": "1789535859",
    "Authorization": "Bearer",
    "X-GA": "v1 1",
    "ReleaseVersion": "OB55",
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Unity-Version": "2018.4.12f1",
}

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

XOR_KS = bytes([
    0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,
    0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
    0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,
    0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30
])

DEVICES  = ["SM-S918B","SM-S908B","SM-S928B","SM-S921B","SM-S911B",
            "OnePlus 11","OnePlus 10 Pro","Pixel 7 Pro","Pixel 7","iQOO 11"]
CARRIERS = ["Jio","Airtel","Vodafone","BSNL"]
LANGS    = ["en","hi","bn"]

SUPERSCRIPT_MAP = {
    '0':'⁰','1':'¹','2':'²','3':'³','4':'⁴',
    '5':'⁵','6':'⁶','7':'⁷','8':'⁸','9':'⁹',
}

# ═══════════════════════════════════════════════════════════════
#  STATE & OUTPUT FOLDER (main3.py ফোল্ডারেই সেভ হবে)
# ═══════════════════════════════════════════════════════════════
lock          = threading.Lock()
print_lock    = threading.Lock()
save_lock     = threading.Lock()
exit_flag     = False
success_count = 0
failed_count  = 0
dirty_count   = 0
debug_errors  = {}

_ENTRY_SCRIPT = (
    os.path.abspath(sys.argv[0])
    if sys.argv and sys.argv[0] and sys.argv[0].endswith(".py")
    else os.path.abspath(__file__)
)
BASE_DIR = os.path.dirname(_ENTRY_SCRIPT)
OUT_JSON = os.path.join(BASE_DIR, "accounts.json")

def log(msg):
    if not VERBOSE:
        return
    with print_lock:
        print(msg); sys.stdout.flush()

def track_error(step, msg):
    key = f"{step}:{msg[:60]}"
    with lock:
        debug_errors[key] = debug_errors.get(key, 0) + 1

# ═══════════════════════════════════════════════════════════════
#  NAME BUILDER
# ═══════════════════════════════════════════════════════════════
def make_name() -> str:
    need = NAME_LEN - len(BASE_NAME)
    digits = ''.join(random.choices(string.digits, k=need))
    sups   = ''.join(SUPERSCRIPT_MAP[d] for d in digits)
    name   = BASE_NAME + sups
    assert len(name) == NAME_LEN, f"name len {len(name)} != {NAME_LEN}"
    return name

# ═══════════════════════════════════════════════════════════════
#  CRYPTO
# ═══════════════════════════════════════════════════════════════
def sign(payload: str) -> str:
    return hmac.new(API_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()

def encrypt(plain_hex: str) -> bytes:
    plain = bytes.fromhex(plain_hex)
    return AES.new(DEFAULT_AES_KEY, AES.MODE_CBC, DEFAULT_AES_IV).encrypt(pad(plain, AES.block_size))

def gen_password() -> str:
    return PASSWORD_PFX + ''.join(random.choices(string.ascii_letters + string.digits, k=8))

def ua(region: str = "BD") -> str:
    reg = str(region or "BD").upper()
    lang = LANG_MAP.get(reg, random.choice(LANGS))
    return (f"GarenaMSDK/4.0.44({random.choice(DEVICES)} ;Android "
            f"{random.choice(['11','12','13','14'])};{lang};{reg};"
            f"app 2.127.1 2019118047;)")

# ═══════════════════════════════════════════════════════════════
#  SESSION POOL
# ═══════════════════════════════════════════════════════════════
_session_pool, _pool_lock, _POOL_MAX = [], threading.Lock(), 50

def _make_session():
    s = requests.Session(); s.verify = False
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    retry = Retry(total=0, connect=0, read=0, redirect=0, status=0,
                  backoff_factor=0.0, status_forcelist=[],
                  allowed_methods=None, raise_on_status=False)
    adapter = HTTPAdapter(max_retries=retry, pool_connections=20,
                          pool_maxsize=40, pool_block=False)
    s.mount('https://', adapter); s.mount('http://', adapter)
    s.headers.update({"Connection": "Keep-Alive", "Accept-Encoding": "gzip, deflate"})
    return s

def get_session():
    with _pool_lock:
        if _session_pool: return _session_pool.pop()
    return _make_session()

def release_session(s):
    if s is None: return
    with _pool_lock:
        if len(_session_pool) < _POOL_MAX:
            _session_pool.append(s); return
    try: s.close()
    except Exception: pass

for _ in range(10): _session_pool.append(_make_session())

# ═══════════════════════════════════════════════════════════════
#  PROTOBUF
# ═══════════════════════════════════════════════════════════════
def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)

def field(fn: int, v) -> bytes:
    if isinstance(v, int):
        return varint((fn << 3) | 0) + varint(v)
    if isinstance(v, (str, bytes)):
        ev = v.encode('utf-8') if isinstance(v, str) else v
        return varint((fn << 3) | 2) + varint(len(ev)) + ev
    return b''

def build(d: dict) -> bytes:
    return b''.join(field(k, v) for k, v in d.items())

def field14(open_id: str) -> bytes:
    ob = open_id.encode('utf-8')
    return bytes([ob[i] ^ XOR_KS[i % 32] for i in range(len(ob))])

def major_login_proto(open_id, access_token, lang, region="BD"):
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    model = random.choice(DEVICES)
    android_ver = random.choice(["11","12","13","14"])
    api_level = 30 + int(android_ver) - 11
    reg = str(region or "BD").upper()
    fields = {
        3: now, 4: "free fire", 5: 4,
        7: "1.132.1", 8: "2019116753",
        9: f"Android OS {android_ver} / API-{api_level} (SP1A.210812.016.C2)",
        10: "Handheld", 11: model, 12: 1280, 13: 720, 14: "240",
        15: "x86-64 SSE3 SSE4.1 SSE4.2 AVX AVX2 | 2400 | 4",
        16: random.choice([5951,6000,6100,5500,6500]),
        17: random.choice(["Adreno 740","Mali-G78","Adreno 660","Adreno 730"]),
        18: "OpenGL ES 3.1 v1.46",
        19: f"Google|{uuid.uuid4()}",
        20: f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}",
        21: lang, 22: open_id, 23: "4", 24: "Handheld", 25: model,
        26: reg, 29: access_token, 30: 1,
        41: random.choice(CARRIERS), 42: "WIFI",
        92: random.choice([19788,20000,21000]),
        93: "android_max", 97: 1, 98: 1, 99: "4", 100: "4",
        104: 77149, 105: 1,
    }
    return encrypt(build(fields).hex())

# ═══════════════════════════════════════════════════════════════
#  REGISTER ONE — টোকেন সেভ করবে না, শুধু একাউন্ট তৈরি করবে
# ═══════════════════════════════════════════════════════════════
def register_one(region: str, lang: str, stop_evt=None):
    global dirty_count
    session = None
    try:
        if stop_evt and stop_evt.is_set():
            return None

        reg = str(region or "BD").upper()
        name = make_name()
        session = get_session()
        cookie   = random.choice(COOKIE_POOL)
        password = gen_password()
        user_agent = ua(reg)

        # ── Step 1: Guest Register ──
        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        h = dict(REG_HEADERS)
        h["User-Agent"] = user_agent
        h["Cookie"] = cookie
        h["Authorization"] = f"Signature {sign(reg_payload)}"
        try:
            r = session.post(f"{API_BASE}/api/v2/oauth/guest:register",
                             headers=h, data=reg_payload, timeout=15, verify=False)
        except Exception as e:
            track_error("S1", f"req:{type(e).__name__}"); return None
        if r.status_code == 429:
            track_error("S1","429"); time.sleep(1.0); return None
        if r.status_code != 200:
            track_error("S1", f"HTTP_{r.status_code}"); return None
        try: j = r.json()
        except Exception: track_error("S1","JSON"); return None
        if j.get("code") != 0:
            track_error("S1", f"api_{j.get('code')}"); return None
        uid = j['data']['uid']

        if stop_evt and stop_evt.is_set():
            return None

        # ── Step 2: Token Grant ──
        hx = '0123456789abcdef'
        device_id = ("02-" + "".join(random.choice(hx) for _ in range(8)) + "-" +
                     "".join(random.choice(hx) for _ in range(4)) + "-" +
                     "".join(random.choice(hx) for _ in range(4)) + "-" +
                     "".join(random.choice(hx) for _ in range(4)) + "-" +
                     "".join(random.choice(hx) for _ in range(12)))
        tok_payload = ('{"client_id":100067,"client_secret":"%s","client_type":2,'
                       '"device_id":"%s","password":"%s","response_type":"token","uid":%s}'
                       ) % (API_KEY, device_id, password, uid)
        th = dict(h); th["Authorization"] = f"Signature {sign(tok_payload)}"
        th["Cookie"] = random.choice(COOKIE_POOL)
        try:
            r = session.post(f"{API_BASE}/api/v2/oauth/guest/token:grant",
                             headers=th, data=tok_payload, timeout=15, verify=False)
        except Exception as e:
            track_error("S2", f"req:{type(e).__name__}"); return None
        if r.status_code != 200:
            track_error("S2", f"HTTP_{r.status_code}"); return None
        try: j = r.json()
        except Exception: track_error("S2","JSON"); return None
        if j.get("code") != 0:
            track_error("S2", f"api_{j.get('code')}"); return None
        access_token = j['data']['access_token']
        open_id      = j['data']['open_id']

        if stop_evt and stop_evt.is_set():
            return None

        # ── Step 3: MajorRegister ──
        proto = build({
            1: name, 2: access_token, 3: open_id,
            5: 102000007, 6: 4, 7: 1, 13: 1,
            14: field14(open_id), 15: lang, 16: 1, 22: FIELD_22,
        })
        enc_major = encrypt(proto.hex())
        mh = dict(MAJOR_HEADERS)
        mh["Host"] = "loginbp.ppmainecoonghj.com"
        mh["User-Agent"] = ua(reg)
        mh["Content-Type"] = "application/octet-stream"
        mh["Authorization"] = f"Bearer {access_token}"
        try:
            r = session.post(f"{MAJOR_BASE}/MajorRegister",
                             headers=mh, data=enc_major, timeout=15, verify=False)
        except Exception as e:
            track_error("S3", f"req:{type(e).__name__}"); return None
        if r.status_code == 400:
            body_text = (r.text or "")[:300]
            if "dirty" in body_text.lower():
                with lock: dirty_count += 1
                track_error("S3","dirty_name"); return None
            track_error("S3","HTTP_400"); return None
        if r.status_code != 200:
            track_error("S3", f"HTTP_{r.status_code}"); return None
        reg_body = r.content
        if reg_body and len(reg_body) > 5:
            try:
                from blackboxprotobuf import decode_message
                decoded, _ = decode_message(reg_body)
                if isinstance(decoded, dict):
                    for k in ('4', 4, b'4', 'error', b'error', 'msg', b'msg'):
                        if k in decoded:
                            err = decoded[k]
                            if isinstance(err, bytes):
                                err = err.decode('utf-8', errors='ignore')
                            if 'dirty' in str(err).lower():
                                with lock: dirty_count += 1
                                track_error("S3","dirty_name"); return None
            except Exception:
                pass

        if stop_evt and stop_evt.is_set():
            return None

        # ── Step 4: শুধু account_id পাওয়ার জন্য MajorLogin (টোকেন সেভ হবে না) ──
        try:
            enc_login = major_login_proto(open_id, access_token, lang, reg)
        except Exception as e:
            track_error("S4", f"proto:{type(e).__name__}"); return None
        try:
            r = session.post(f"{MAJOR_BASE}/MajorLogin",
                             headers=mh, data=enc_login, timeout=15, verify=False)
        except Exception as e:
            track_error("S4", f"req:{type(e).__name__}"); return None
        if r.status_code != 200:
            track_error("S4", f"HTTP_{r.status_code}"); return None
        body = r.content
        if not body or len(body) < 20:
            track_error("S4","empty_body"); return None
        m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", body)
        if not m:
            track_error("S4","no_jwt"); return None
        token = m.group(0).decode('utf-8', errors='ignore')
        try:
            pb = token.split('.')[1]
            pad_ = '=' * (4 - len(pb) % 4)
            dj = json.loads(base64.urlsafe_b64decode(pb + pad_))
            acc_id = dj.get('account_id') or dj.get('external_id') or dj.get('uid')
        except Exception as e:
            track_error("S4", f"jwt_decode:{type(e).__name__}"); return None
        if not acc_id:
            track_error("S4","no_acc_id"); return None

        # টোকেন সেভ করা হচ্ছে না — main3.py নতুন করে তৈরি করবে
        return {
            "uid": int(uid),
            "password": password,
            "account_id": str(acc_id),
            "name": name,
            "region": reg,
            "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception as e:
        track_error("EXC", f"{type(e).__name__}")
        return None
    finally:
        release_session(session)

# ═══════════════════════════════════════════════════════════════
#  main3.py COMPATIBILITY WRAPPER
# ═══════════════════════════════════════════════════════════════
def create_one(region: str = "BD", stop_evt=None):
    reg = str(region or "BD").upper()
    if reg == "IN":
        reg = "IND"
    lang = LANG_MAP.get(reg, "bn")
    return register_one(reg, lang, stop_evt=stop_evt)

# ═══════════════════════════════════════════════════════════════
#  SAVE (শুধু uid, password, account_id, name, region সেভ হবে)
# ═══════════════════════════════════════════════════════════════
def save_accounts(accounts: list) -> int:
    if not accounts:
        return 0
    with save_lock:
        data = []
        if os.path.exists(OUT_JSON):
            try:
                with open(OUT_JSON, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if not isinstance(data, list): data = []
            except Exception:
                data = []
        existing = {str(x.get('uid')) for x in data if isinstance(x, dict)}
        added = 0
        for acc in accounts:
            if not isinstance(acc, dict) or 'uid' not in acc:
                continue
            uid_s = str(acc['uid'])
            if uid_s in existing:
                continue
            clean_acc = {k: v for k, v in acc.items() if k != "jwt_token"}
            data.append(clean_acc)
            existing.add(uid_s)
            added += 1
        if added > 0:
            tmp = OUT_JSON + ".tmp"
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            try:
                os.replace(tmp, OUT_JSON)
            except OSError:
                with open(OUT_JSON, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        return added

def save_account(acc):
    return save_accounts([acc]) > 0

# ═══════════════════════════════════════════════════════════════
#  WORKER (standalone)
# ═══════════════════════════════════════════════════════════════
def worker(region, lang, tid):
    global success_count, failed_count
    empty = 0
    while not exit_flag:
        with lock:
            if success_count >= TARGET: return
        acc = register_one(region, lang)
        if acc:
            empty = 0
            with lock:
                if success_count >= TARGET: return
                success_count += 1
                n = success_count
            save_account(acc)
            log(f"\n  ✅ [{n}/{TARGET}] {acc['name']} | "
                f"UID {acc['uid']} | ID {acc['account_id']} | {region}")
        else:
            empty += 1
            with lock: failed_count += 1
            if empty > 50:   time.sleep(1.5)
            elif empty > 20: time.sleep(0.5)
            elif empty > 5:  time.sleep(0.15)
            else:            time.sleep(0.05)

# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════
def main():
    global exit_flag
    print()
    print("  ╔══════════════════════════════════════════════╗")
    print("  ║   TZR AUTO REGISTRAR (BD/IND)      ║")
    print("  ╠══════════════════════════════════════════════╣")
    print("  ║   Name   : 丅ꫝɪ፝֟ᴍᥙη + superscript digits    ║")
    print("  ║   Threads: 4                                 ║")
    print("  ║   Target : 4 accounts                        ║")
    print("  ║   Output : accounts.json (No Token)          ║")
    print("  ╠══════════════════════════════════════════════╣")
    print("  ║   [1] Bangladesh (BD)                        ║")
    print("  ║   [2] India (IND)                            ║")
    print("  ╚══════════════════════════════════════════════╝")

    while True:
        ch = input("\n  ➤ Select country [1/2]: ").strip()
        if ch in REGIONS:
            region, lang = REGIONS[ch]; break
        print("  ❌ Invalid — 1 (BD) ba 2 (IND) din")

    print(f"\n  🚀 Starting: {region} | Threads={THREADS} | Target={TARGET}\n")
    t0 = time.time()
    threads = [threading.Thread(target=worker, args=(region, lang, i+1), daemon=True)
               for i in range(THREADS)]
    for t in threads: t.start()
    for t in threads: t.join()

    elapsed = time.time() - t0
    print(f"\n  ══════════════════════════════════════════════")
    print(f"  🎉 DONE — {success_count}/{TARGET} created")
    print(f"  ❌ Failed attempts: {failed_count}")
    if dirty_count: print(f"  🚫 Dirty names: {dirty_count}")
    print(f"  ⏱  {elapsed:.1f}s  ⚡ {success_count/elapsed if elapsed else 0:.2f}/s")
    print(f"  📁 Saved → {OUT_JSON}")
    if debug_errors:
        print(f"\n  🔍 Error Breakdown:")
        for k, v in sorted(debug_errors.items(), key=lambda x: -x[1])[:15]:
            print(f"     {k} → {v}")
    print(f"  ══════════════════════════════════════════════\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        exit_flag = True
        print("\n  ⚠ Stopped")