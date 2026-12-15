# -*- coding: utf-8 -*-
# ===================================================================
#  TZR BR RANK GLORY BOT (Create  Invite  Accept  PK  In-Game)
# ===================================================================
import sys, asyncio, httpx, random, json, socket, struct, time, os, uuid, re
import itertools, secrets, traceback, base64, collections, math
import requests, hmac, string, hashlib
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

import warnings
warnings.filterwarnings("ignore")
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

from google_play_scraper import app as play_scraper
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from protobuf_decoder.protobuf_decoder import Parser
from message_ids import MESSAGE_ID_TO_NAME
from tricks import (
    MatchTricks,
    CMD_FIRE,
    CMD_STOP_FIRE,
    CMD_DEAD,
    CMD_MATCH_END,
    CMD_GIN_CHECK_INFO,
    MSG_KEY_GIN_CHECK,
)
try:
    import ARIYANTeam_pb2 as ARIYAN_X
    import ARIYANFF_pb2 as ARIYAN_X2
except ImportError:
    import ARIYAN_X
    import ARIYAN_X2
import thunderFF_pb2

try:
    import reqClan_pb2
    _CLAN_PB_AVAILABLE = True
except Exception:
    _CLAN_PB_AVAILABLE = False

class _StubState:
    def __init__(self):
        self.accounts = {}
        self.account_workers = {}
        self.account_credentials = {}
        self.refresh_callbacks = {}
        self.auth_to_game_id = {}
        self.game_to_auth_id = {}
        self.logs = []
    def log(self, *a, **k): pass
    def register_account(self, **k): pass
    def update_status(self, *a, **k): pass
    def update_exp(self, *a, **k): pass
    def increment_match(self, *a, **k): pass
    def increment_match_started(self, *a, **k): pass
    def is_paused(self, *a): return False
    def toggle_pause(self, *a): return False
    def register_writer(self, *a, **k): pass
    def unregister_writer(self, *a, **k): pass
    def close_writers_for_account(self, *a, **k): pass

bot_state = _StubState()

def set_bot_state(state):
    global bot_state
    bot_state = state

async def start_web_dashboard(*a, **k):
    return None


HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HEX_KEY.encode()
REGION_LANG = {"ME":"ar","IND":"hi","ID":"id","VN":"vi","TH":"th","BD":"bn",
               "PK":"ur","TW":"zh","RU":"ru","SAC":"es","BR":"pt","NA":"pt",
               "SG":"pt","US":"pt"}

# =========================== CONFIG ===========================
WEB_HOST = "0.0.0.0"
WEB_PORT = 20333
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
CLAN_STATE_FILE = os.path.join(CURRENT_DIR, "clan_state.json")
GLORY_FILE = os.path.join(CURRENT_DIR, "glory.json")
TEAMS_DIR = os.path.join(CURRENT_DIR, "teams")
TOKEN_CACHE_TTL = 1200

START_MATCH_INTERVAL    = 2.2
NEW_MATCH_DELAY         = 2.0     # ম্যাচ পাওয়ার 2.0s পর পরের ম্যাচের জন্য রিকানেক্ট
MAX_CONCURRENT_MATCHES  = 0       # 0 = আনলিমিটেড প্যারালাল ম্যাচ
MAX_MATCH_DURATION      = 1500    # 25m max safety cap per UDP match
MATCH_IDLE_TIMEOUT      = 120.0   # keep UDP alive until match completes & server awards EXP/Glory
EXP_REFRESH_INTERVAL    = 30.0
EXP_REFRESH_AFTER_MATCH_DELAY = 4.0
MAX_CONSECUTIVE_PARSE_FAILURES = 5
NON_MATCH_RECONNECT_DELAY      = 1.5

#  Only Battle Royale
BR_MODE_ID             = 1
BR_MAP_ID              = 1

ANTI_AFK_MIN_INTERVAL  = 1.8
ANTI_AFK_MAX_INTERVAL  = 3.5

MATCH_SEARCH_TIMEOUT   = 45.0
MATCH_WATCHDOG_CHECK   = 15.0
REGION_ROTATION_LIST   = ["ID", "SG", "TH", "MY", "VN", "PH"]
REGION_ROTATE_EVERY_N  = 2
MAX_SEARCH_ATTEMPTS    = 12

SAFE_PLAY_MODE        = True
BYPASS_TIMING_JITTER  = True
BYPASS_PACKET_JITTER  = True
BYPASS_HELLO_DELAY    = False
BYPASS_KA_JITTER      = True

ENABLE_SPEED_MOVEMENT       = False   # fake movement band - anti-AFK fire chalu hai
MOVEMENT_SPEED_MIN          = 1.0
MOVEMENT_SPEED_MAX          = 1.4
MOVEMENT_PATTERN            = "circle"
MOVEMENT_TICK_MS            = 240
MOVEMENT_RADIUS             = 180
MOVEMENT_UPDATE_SPEED_EVERY = 4.0
MOVEMENT_STATE_IDLE_CHANCE   = 0.10
MOVEMENT_STATE_WALK_CHANCE   = 0.28
MOVEMENT_STATE_RUN_CHANCE    = 0.32
MOVEMENT_STATE_SPRINT_CHANCE = 0.10
MOVEMENT_STATE_JUMP_CHANCE   = 0.08
MOVEMENT_STATE_CROUCH_CHANCE = 0.06
MOVEMENT_STATE_PRONE_CHANCE  = 0.06

ENABLE_HTTP_PING = True
PING_INTERVAL    = 20.0
PING_TIMEOUT     = 8.0
PING_URL         = "https://loginbp.ppmainecoonghj.com/Ping"
PING_REAL_IP     = "103.109.214.211"

FALLBACK_UID = ""
FALLBACK_PASSWORD = ""

# =========================== SQUAD CONFIG ===========================
TEAM_MODE               = True
TEAM_SIZE               = 4          # total team (4 bots per isolated team)
TEAM_BOTS               = 4          # 4 bots per team
USER_GAME_UID           = ""         #  menu se set (option 1)
CLAN_ID                 = ""         #  menu se clan UID
AUTO_JOIN_CLAN          = False
TEAM_PEER_WAIT_TIMEOUT  = 15.0
TEAM_CREATE_WAIT        = 0.8
TEAM_INVITE_CYCLE_WAIT  = 0.8
TEAM_INVITE_MAX_TIME    = 25.0
TEAM_HEARTBEAT_INTERVAL = 2.0
TEAM_IDLE_ITERS_TEAM    = 340
TEAM_MEMBER_START_DELAY = 0.8
TEAM_FINAL_WAIT         = 0.6
TEAM_READY_DELAY        = 0.6
_accept_friend_request = True
DEBUG_TEAM_PACKETS      = False      #  debug kam

# =========================== ANTI-BAN ===========================
def bypass_jitter(base, spread=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER): return base
    return max(0.05, base + random.uniform(-spread, spread))

def bypass_packet_jitter(base, spread_ratio=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_PACKET_JITTER): return base
    return max(0.1, base + random.uniform(-base * spread_ratio, base * spread_ratio))

def bypass_hello_delay():
    if not (SAFE_PLAY_MODE and BYPASS_HELLO_DELAY): return 0.0
    return random.uniform(0.01, 0.10)

def bypass_ka_jitter(base=3.0):
    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base
    return max(2.0, base + random.uniform(-0.5, 0.8))

def bypass_human_reconnect_delay(attempt):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER): return min(attempt * 0.5, 2.0)
    return max(0.05, min(attempt * 0.5, 2.0) + random.uniform(-0.4, 0.7))

# =========================== GUEST GEN (ARIYAN_) ===========================
GEN_uVer = "2018.4.12f1"
GEN_GameVer = "1.132.21"
GEN_ReleaseVer = "OB55"
GEN_UaUnity = f"UnityPlayer/{GEN_uVer} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
GEN_Hkey = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
GEN_Akey = GEN_Hkey.encode()

GEN_SharedCookie = (
    "datadome=nmP601L~4DvFBNemgIhE2d3Y~tR68_GHUaV8WhUdKLhjg74S_YsRWpOCnYL8cNtz"
    "58Olr_SEm1GSttQImpJO1j15k2AGGY~bFDp0hfrk6p0Dv_JZSGXJUGhhY_QsQ~5H"
)

GEN_UserAgents = [
    "GarenaMSDK/4.0.44(Redmi Note 12 Pro;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Samsung SM-M135F;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Realme RMX3630;Android 12;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Vivo V2149;Android 13;en;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(OnePlus CPH2411;Android 13;en;BD;app 1.132.21 2019121229;)",
]

GEN_GgreBlob = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab"
    "91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb"
    "0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa8"
    "78bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e"
    "5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70"
    "a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf7"
    "1e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8af"
    "d66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303df"
    "b846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd"
    "5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d064"
    "40aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c"
    "79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

GEN_LoginDataApi = "http://148.113.25.200:2849/getlogindata"


GEN_REGION = "IND"


def _gen_ua(region=None):
    reg = str(region or GEN_REGION or "IND").upper()
    lang = REGION_LANG.get(reg, "en")
    base = random.choice(GEN_UserAgents)
    return re.sub(r";[a-z]{2};[A-Z]{2,3};app ", f";{lang};{reg};app ", base)


def _gen_veraddr(region=None):
    reg = str(region or GEN_REGION or "IND").upper()
    lang = REGION_LANG.get(reg, "en")
    app_version = get_app_version(reg)
    r = httpx.get(
        "https://version.ggwhitehawk.com/live/ver.php",
        params={
            "version": app_version,
            "lang": lang,
            "device": "android",
            "channel": "android",
            "appstore": "googleplay",
            "region": reg,
            "whitelist_version": "1.3.0",
            "whitelist_sp_version": "1.0.0",
        },
        timeout=15, verify=False,
    )
    r.raise_for_status()
    d = r.json()
    Ob = d["remote_version"]
    Ver = d["latest_release_version"]
    LoginBp = d["server_url"].replace("https://", "").replace("http://", "").rstrip("/")
    return Ver, Ob, LoginBp


GEN_NAME_PREFIX = "TZR_"          # generated guest nicknames use TZR prefix


def _gen_name():
    chars = string.ascii_lowercase + string.digits
    return GEN_NAME_PREFIX + ''.join(random.choices(chars, k=4))


def _gen_pwd():
    return ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=64))


def _gen_sig(payload):
    return hmac.new(GEN_Akey, payload.encode(), hashlib.sha256).hexdigest()


def _gen_reg(app_ver):
    Pwd = _gen_pwd()
    UaStr = _gen_ua()
    Url = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
    Data = {"app_id": 100067, "client_type": 2, "password": Pwd, "source": 2}
    Text = json.dumps(Data, separators=(',', ':'))
    Sig = _gen_sig(Text)
    Hdr = {
        "User-Agent": UaStr,
        "Authorization": f"Signature {Sig}",
        "Cookie": GEN_SharedCookie,
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }
    r = requests.post(Url, headers=Hdr, data=Text, verify=False, timeout=25)
    j = r.json()
    if "data" in j and "uid" in j["data"]:
        return j["data"]["uid"], Pwd, Sig
    raise Exception(f"Reg failed: {j}")


def _gen_accs(uid, pwd, app_ver):
    UaStr = _gen_ua()
    Url = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    Hdr = {
        "User-Agent": UaStr,
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }
    Prm = {
        "client_id": 100067,
        "client_secret": GEN_Hkey,
        "client_type": 2,
        "device_id": "",
        "password": pwd,
        "response_type": "token",
        "uid": uid
    }
    payload = json.dumps(Prm, separators=(',', ':'))
    r = requests.post(Url, headers=Hdr, data=payload, verify=False, timeout=25)
    j = r.json()
    if "data" in j and "access_token" in j["data"]:
        return j["data"]["access_token"], j["data"]["open_id"]
    raise Exception(f"Token grant failed: {j}")


def _gen_crvr(n):
    if n < 0: return b''
    H = []
    while True:
        S = n & 0x7F
        n >>= 7
        if n: S |= 0x80
        H.append(S)
        if not n: break
    return bytes(H)


def _gen_f_vint(f, v):
    return _gen_crvr((f << 3) | 0) + _gen_crvr(v)


def _gen_f_str(f, s):
    enc = s.encode() if isinstance(s, str) else s
    return _gen_crvr((f << 3) | 2) + _gen_crvr(len(enc)) + enc


def _gen_f_bytes(f, b):
    return _gen_crvr((f << 3) | 2) + _gen_crvr(len(b)) + b


def _gen_enaes(hex_data):
    key = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
    iv = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(bytes.fromhex(hex_data), AES.block_size)).hex()


def _gen_encode_open_id(open_id):
    ks = [0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
          0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30]
    return ''.join(chr(ord(c) ^ ks[i % len(ks)]) for i, c in enumerate(open_id)).encode('latin1')


def _gen_majreg(nick, access_tok, open_id, pwd, host, ob):
    Url = f"https://{host}/MajorRegister"
    fields = {
        1:  nick,
        2:  access_tok,
        3:  open_id,
        5:  102000007,
        6:  4,
        7:  1,
        13: 1,
        14: _gen_encode_open_id(open_id),
        15: REGION_LANG.get(str(GEN_REGION or "IND").upper(), "en"),
        16: 2,
        20: GEN_GameVer,
        21: 1,
        22: GEN_GgreBlob,
    }
    body = b''
    for k, v in fields.items():
        if isinstance(v, int):
            body += _gen_f_vint(k, v)
        elif isinstance(v, bytes):
            body += _gen_f_bytes(k, v)
        else:
            body += _gen_f_str(k, v)
    Payload = bytes.fromhex(_gen_enaes(body.hex()))
    Hdr = {
        "User-Agent": GEN_UaUnity,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": GEN_ReleaseVer,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": GEN_uVer,
        "Host": host,
        "Connection": "Keep-Alive",
    }
    return requests.post(Url, headers=Hdr, data=Payload, verify=False, timeout=25)


def _gen_check_active(uid, pwd):
    try:
        r = requests.get(
            GEN_LoginDataApi,
            params={"uid": uid, "pass": pwd},
            timeout=20, verify=False,
        )
        return r.json()
    except Exception:
        return {}


def _gen_save_account(uid, pwd):
    filename = ACCOUNTS_FILE
    accounts = []
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    accounts = data
        except Exception:
            accounts = []
    for acc in accounts:
        if str(acc.get("uid")) == str(uid):
            return
    accounts.append({"uid": str(uid), "password": str(pwd)})
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(accounts, f, indent=2)
    except Exception as e:
        print(f"  Save error: {e}")


def _gen_one_account(ver, ob, host):
    """Sync: garena reg + token grant + MajorRegister. Returns (uid, pwd, nick, reg_ok).
    BR_ACCOUNT_DIRTY_NAME aane pe naam ke alag formats try karta hai."""
    Uid, Pwd, Sig = _gen_reg(ver)
    AccessTok, OpenId = _gen_accs(Uid, Pwd, ver)

    sfx = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
    tag = GEN_NAME_PREFIX.strip().rstrip("_")   # "TZR"
    candidates = [
        f"{tag}_{sfx}",      # TZR_1e47   preferred nickname
        f"{tag}{sfx}",       # TZR1e47   (fallback)
        f"vai_{sfx}",        # fallback (proven)
    ]

    reg_ok = False
    Nick = candidates[-1]
    for cand in candidates:
        Resp = _gen_majreg(cand, AccessTok, OpenId, Pwd, host, ob)
        if Resp.status_code == 200:
            Nick = cand
            reg_ok = True
            break
        try:
            err_txt = Resp.text[:100]
        except Exception:
            err_txt = "<no body>"
        print(f"  MajReg    => {Resp.status_code} | {err_txt} | rejected: '{cand}'")
        # naam ke alawa koi aur error (version/config) -> aage retry bekaar hai
        if "DIRTY_NAME" not in err_txt.upper():
            break
    return Uid, Pwd, Nick, reg_ok


async def auto_generate_accounts(count=3, region=None):
    global GEN_REGION
    GEN_REGION = str(region or GEN_REGION or "IND").upper()
    reg = GEN_REGION
    print_info(f"GEN: {count} accounts ({GEN_NAME_PREFIX}xxxx), region={reg}")
    loop = asyncio.get_running_loop()
    try:
        Ver, Ob, Host = await loop.run_in_executor(None, _gen_veraddr, reg)
    except Exception as e:
        print_error(f"version config fail: {e}")
        return 0
    saved = 0
    for i in range(count):
        try:
            Uid, Pwd, Nick, reg_ok = await loop.run_in_executor(None, _gen_one_account, Ver, Ob, Host)
        except Exception as e:
            print_error(f"[{i+1}/{count}] err: {e}")
            continue
        print_success(f"UID => {Uid}")
        if not reg_ok:
            print_error(f"[{i+1}/{count}] MajorRegister was not confirmed; account not saved.")
            continue
        acc = await process_account_uid_pass(str(Uid), str(Pwd), region_hint=reg)
        if acc:
            saved += 1
            _gen_save_account(str(Uid), str(Pwd))
        else:
            print_error(f"[{i+1}/{count}] login fail")
    print_success(f"GEN done: {saved}/{count} saved")
    return saved


# =========================== GLORY COUNTER (persisted) ===========================
def _load_glory() -> int:
    try:
        with open(GLORY_FILE, "r", encoding="utf-8") as f:
            return int(json.load(f).get("glory", 0))
    except Exception:
        return 0

def _save_glory(n: int) -> None:
    try:
        with open(GLORY_FILE, "w", encoding="utf-8") as f:
            json.dump({"glory": n, "updated_at": datetime.now().isoformat()}, f, indent=2)
    except Exception:
        pass

GLORY_COUNT = _load_glory()
_glory_lock = asyncio.Lock()

async def add_glory(n: int = 1, uid=None) -> int:
    global GLORY_COUNT
    # per-bot glory (dashboard): record which bot earned this glory
    if uid is not None:
        try: bot_state.add_bot_glory(uid, n)
        except Exception: pass
    async with _glory_lock:
        cur = max(GLORY_COUNT, _load_glory())
        GLORY_COUNT = cur + n
        _save_glory(GLORY_COUNT)
        total = GLORY_COUNT
    print_success(f"GLORY +{n} => TOTAL: {total}")
    return total

# ============================== DEVICE (LEVEL-UP-OUT 1-ID = 1-Device) ==============================
_DEVICES_MEMORY_CACHE: Dict[str, dict] = {}
_DEVICES_CACHE_LOADED = False

def _load_devices_cache_once():
    global _DEVICES_MEMORY_CACHE, _DEVICES_CACHE_LOADED
    if _DEVICES_CACHE_LOADED:
        return
    if os.path.exists(DEVICES_FILE):
        try:
            with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    _DEVICES_MEMORY_CACHE = d
        except Exception:
            _DEVICES_MEMORY_CACHE = {}
    _DEVICES_CACHE_LOADED = True

def get_device_for_account(account_identifier):
    _load_devices_cache_once()
    key = str(account_identifier)
    if key in _DEVICES_MEMORY_CACHE and isinstance(_DEVICES_MEMORY_CACHE[key], dict):
        return _DEVICES_MEMORY_CACHE[key]
    dev_list = [
        ("Samsung", "SM-E135F", "Mali-G52", "Android OS 14 / API-34", 1672, 750, "338", 3702, "ARMv7 VFPv3 NEON | 2002 | 8"),
        ("Samsung", "SM-G998B", "Adreno (TM) 660", "Android OS 12 / API-31", 2400, 1080, "400", 5602, "ARM64 FP ASIMD AES | 2840 | 8"),
        ("Xiaomi", "2201122G", "Adreno (TM) 730", "Android OS 13 / API-33", 2400, 1080, "400", 6144, "ARM64 FP ASIMD AES | 3000 | 8"),
        ("Realme", "RMX3700", "Mali-G710", "Android OS 14 / API-34", 2412, 1080, "394", 5800, "ARM64 FP ASIMD AES | 2850 | 8"),
        ("OnePlus", "CPH2451", "Adreno (TM) 740", "Android OS 13 / API-33", 2340, 1080, "410", 6400, "ARM64 FP ASIMD AES | 3100 | 8"),
        ("Vivo", "V2203", "Mali-G710", "Android OS 12 / API-31", 2376, 1080, "398", 5500, "ARM64 FP ASIMD AES | 2800 | 8"),
        ("Poco", "M2102J20SG", "Adreno (TM) 660", "Android OS 13 / API-33", 2400, 1080, "395", 5602, "ARM64 FP ASIMD AES | 2960 | 8"),
    ]
    brand, model, gpu, os_ver, sw, sh, dpi, mem, proc = random.choice(dev_list)
    dev = {
        "unique_device_id": f"Google|{uuid.uuid4()}",
        "brand": brand, "model": model, "gpu_renderer": gpu, "system_software": os_ver,
        "screen_width": sw,
        "screen_height": sh,
        "screen_dpi": dpi,
        "memory": mem,
        "processor_details": proc,
        "client_ip": random.choice([
            f"103.{random.randint(4,15)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"27.{random.randint(123,147)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"202.{random.randint(134,140)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"110.{random.randint(232,235)}.{random.randint(0,255)}.{random.randint(1,254)}",
        ]),
    }
    _DEVICES_MEMORY_CACHE[key] = dev
    try:
        tmp = DEVICES_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_DEVICES_MEMORY_CACHE, f, indent=2)
        os.replace(tmp, DEVICES_FILE)
    except Exception:
        pass
    return dev

# =========================== DNS ===========================
_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_DNS_CACHE_TTL = 300.0

async def resolve_host_cloudflare(hostname):
    if not hostname: return hostname
    parts = hostname.split('.')
    if len(parts) == 4 and all(p.isdigit() for p in parts): return hostname
    now = time.time()
    if hostname in _DNS_CACHE:
        ip, exp = _DNS_CACHE[hostname]
        if now < exp: return ip
    try:
        loop = asyncio.get_running_loop()
        info = await loop.getaddrinfo(hostname, None, family=socket.AF_INET)
        if info:
            ip = info[0][4][0]
            _DNS_CACHE[hostname] = (ip, now + _DNS_CACHE_TTL)
            return ip
    except Exception: pass
    return "202.81.106.94"

def optimize_tcp_socket(sock):
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    except Exception: pass

def optimize_udp_socket(sock):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
    except Exception: pass

# =========================== HTTP CLIENT ===========================
client = httpx.AsyncClient(verify=False, timeout=10.0,
    limits=httpx.Limits(max_connections=100, max_keepalive_connections=50))
headers = {
    'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
    'Accept': '*/*',
    'Accept-Encoding': 'deflate, gzip',
    'Content-Type': 'application/x-www-form-urlencoded',
    'X-Unity-Version': '2018.4.12f1', 'X-GA-SV': '1791861029',
    'X-GA': 'v1 1', 'ReleaseVersion': 'OB55'
}

AES_KEY = b'Yg&tc%DEuh6%Zc^8'
AES_IV  = b'6oyZDr22E3ychjM%'

CRC7_TABLE = bytes([
    0,9,18,27,36,45,54,63,72,65,90,83,108,101,126,119,25,16,11,2,61,52,47,38,
    81,88,67,74,117,124,103,110,50,59,32,41,22,31,4,13,122,115,104,97,94,87,76,69,
    43,34,57,48,15,6,29,20,99,106,113,120,71,78,85,92,100,109,118,127,64,73,82,91,
    44,37,62,55,8,1,26,19,125,116,111,102,89,80,75,66,53,60,39,46,17,24,3,10,
    86,95,68,77,114,123,96,105,30,23,12,5,58,51,40,33,79,70,93,84,107,98,121,112,
    7,14,21,28,35,42,49,56,65,72,83,90,101,108,119,126,9,0,27,18,45,36,63,54,
    88,81,74,67,124,117,110,103,16,25,2,11,52,61,38,47,115,122,97,104,87,94,69,76,
    59,50,41,32,31,22,13,4,106,99,120,113,78,71,92,85,34,43,48,57,6,15,20,29,
    37,44,55,62,1,8,19,26,109,100,127,118,73,64,91,82,60,53,46,39,24,17,10,3,
    116,125,102,111,80,89,66,75,23,30,5,12,51,58,33,40,95,86,77,68,123,114,105,96,
    14,7,28,21,42,35,56,49,70,79,84,93,98,107,112,121,
])
_DELTA = 0x9E3779B9
_ROUNDS = 16
_FIELD_SIZES = {0:1, 1:2, 2:2, 3:1, 4:2}
_FIELD_NAMES = {0:"sendOption", 1:"cmd", 2:"orderId", 3:"flags", 4:"length"}

# =========================== LOG ===========================
class Colors:
    GREEN = '\033[92m'
    FAIL = '\033[91m'
    WARNING = '\033[93m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    WHITE = '\033[97m'
    HEADER = '\033[95m'
    ENDC = '\033[0m'
    RESET = '\033[0m'

def _pb(tag, t, color=Colors.WHITE):
    try:
        if not isinstance(bot_state, _StubState):
            return
        t_str = datetime.now().strftime("%H:%M:%S")
        print(f"{color}[{t_str}] [TZR{tag}] {t}{Colors.RESET}", flush=True)
    except Exception: pass

def print_colored(t, c=Colors.WHITE):
    _pb("", t, c)
    try: bot_state.log(t, "info")
    except Exception: pass

def print_success(t):
    _pb(" ✓", t, Colors.GREEN)
    try: bot_state.log(t, "success")
    except Exception: pass

def print_error(t):
    _pb(" ✗", t, Colors.FAIL)
    try: bot_state.log(t, "error")
    except Exception: pass

def print_warning(t):
    _pb(" !", t, Colors.WARNING)
    try: bot_state.log(t, "warning")
    except Exception: pass

def print_info(t):
    _pb(" i", t, Colors.CYAN)
    try: bot_state.log(t, "info")
    except Exception: pass

def get_proto_field(d, key, default=None):
    if not d or not isinstance(d, dict): return default
    if key in d:
        v = d[key].get('data'); return v if v is not None else default
    if str(key) in d:
        v = d[str(key)].get('data'); return v if v is not None else default
    return default

# =========================== MATCH COUNTER ===========================
_match_counters: Dict[str, int] = {}
_match_counter_lock = asyncio.Lock()

async def _inc_match(uid):
    async with _match_counter_lock:
        _match_counters[uid] = _match_counters.get(uid, 0) + 1
        return _match_counters[uid]

async def _dec_match(uid):
    async with _match_counter_lock:
        if uid in _match_counters and _match_counters[uid] > 0:
            _match_counters[uid] -= 1
        return _match_counters.get(uid, 0)

async def _get_match_count(uid):
    async with _match_counter_lock:
        return _match_counters.get(uid, 0)

async def _get_total_match_count():
    async with _match_counter_lock:
        return sum(_match_counters.values())

# =========================== SQUAD STATE ===========================
def _new_team_state():
    return {
        "peers": {},
        "known_uids": set(),
        "fixed_leader": None,
        "leader_uid": None,
        "team_code": None,
        "pk_code": None,
        "searching": False,
        "search_started_at": None,
        "epoch": 0,
        "members": set(),
        "confirmed_members": set(),
        "last_accept": {},
        "members_lock": asyncio.Lock(),
        "lock": asyncio.Lock(),
    }

async def _trigger_squad_restart(ts: dict, reason: str = "Squad restart"):
    async with ts["lock"]:
        ts["epoch"] = int(ts.get("epoch", 0)) + 1
        ts["searching"] = False
        ts["search_started_at"] = None
        ts["team_code"] = None
        ts["pk_code"] = None
        ts["last_accept"] = {}
        if ts.get("fixed_leader"):
            ts["leader_uid"] = ts["fixed_leader"]
    await _team_member_reset(keep_leader=False, ts=ts)
    print_warning(f"🔄 [SQUAD] {reason} (cycle #{ts['epoch']})")

_team_state = _new_team_state()
_team_states: Dict[str, dict] = {"default": _team_state}

def _get_team_state(group_id: Optional[str] = None) -> dict:
    gid = str(group_id or "default")
    if gid not in _team_states:
        _team_states[gid] = _new_team_state()
    return _team_states[gid]

async def _team_member_join(uid, ts=None, confirmed: bool = False):
    ts = ts or _team_state
    uid = str(uid)
    async with ts["members_lock"]:
        before = len(ts["members"])
        ts["members"].add(uid)
        if confirmed:
            ts.setdefault("confirmed_members", set()).add(uid)
        after = len(ts["members"])
    if after != before:
        print_success(f"[TEAM]  In team ({after}/{TEAM_SIZE}) | joined: {uid}")
        try:
            for p_uid in list(ts["peers"].keys()):
                role = "LEADER" if ts["leader_uid"] == p_uid else "MEMBER"
                joined = p_uid in ts["members"]
                tag = f"IN_TEAM ({after}/{TEAM_SIZE}) [{role}]" if joined else f"JOINING ({after}/{TEAM_SIZE}) [{role}]"
                bot_state.update_status(p_uid, tag, await _get_match_count(p_uid))
        except Exception: pass
    return after

async def _team_member_leave(uid, ts=None):
    ts = ts or _team_state
    async with ts["members_lock"]:
        ts["members"].discard(str(uid))
        ts.setdefault("confirmed_members", set()).discard(str(uid))

async def _team_member_count(ts=None):
    ts = ts or _team_state
    async with ts["members_lock"]:
        return len(ts["members"])

async def _team_member_reset(keep_leader=True, ts=None):
    ts = ts or _team_state
    async with ts["members_lock"]:
        ts["members"].clear()
        ts.setdefault("confirmed_members", set()).clear()
        if keep_leader and ts["leader_uid"]:
            ts["members"].add(ts["leader_uid"])
            ts["confirmed_members"].add(ts["leader_uid"])

# =========================== TOKEN CACHE ===========================
_token_cache_memo = {}
_token_cache_memo_time = 0.0
_TOKEN_CACHE_MEMO_TTL = 30.0

def _json_serializer(obj):
    if isinstance(obj, (bytes, bytearray)): return {"__bytes_hex__": bytes(obj).hex()}
    raise TypeError(f"not serializable: {type(obj)}")

def _json_deserializer(obj):
    if isinstance(obj, dict):
        if "__bytes_hex__" in obj and len(obj) == 1:
            try: return bytes.fromhex(obj["__bytes_hex__"])
            except Exception: return b""
        return {k: _json_deserializer(v) for k, v in obj.items()}
    if isinstance(obj, list): return [_json_deserializer(x) for x in obj]
    return obj

def _load_token_cache():
    global _token_cache_memo, _token_cache_memo_time
    now = time.time()
    if _token_cache_memo and (now - _token_cache_memo_time) < _TOKEN_CACHE_MEMO_TTL:
        return _token_cache_memo
    if not os.path.exists(TOKEN_CACHE_FILE): return {}
    try:
        with open(TOKEN_CACHE_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
        if not content: return {}
        data = json.loads(content)
        if not isinstance(data, dict): raise ValueError("root must be dict")
        parsed = _json_deserializer(data)
        _token_cache_memo = parsed; _token_cache_memo_time = now
        return parsed
    except Exception as e:
        print_error(f"Token cache corrupt -> delete: {e}")
        try: os.remove(TOKEN_CACHE_FILE)
        except Exception: pass
        return {}

def _save_token_cache(cache):
    global _token_cache_memo, _token_cache_memo_time
    try:
        tmp = TOKEN_CACHE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, default=_json_serializer)
        os.replace(tmp, TOKEN_CACHE_FILE)
        _token_cache_memo = cache; _token_cache_memo_time = time.time()
    except Exception as e: print_error(f"Cache save: {e}")

def cache_get(uid):
    cache = _load_token_cache()
    e = cache.get(str(uid))
    if e and not e.get("token"):
        e = None
    if not e:
        # Fallback to accounts.json
        if os.path.exists(ACCOUNTS_FILE):
            try:
                with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                    accs = json.load(f)
                    for a in accs:
                        if str(a.get("uid")) == str(uid):
                            jwt = a.get("jwt_token") or a.get("token")
                            if jwt:
                                e = {
                                    'account_id': int(a.get("account_id") or uid),
                                    'nickname': a.get("nickname") or a.get("name") or f"TZR_{str(uid)[-4:]}",
                                    'region': a.get("region", "BD"),
                                    'level': int(a.get("level", 2) or 2),
                                    'exp': int(a.get("exp", 48) or 48),
                                    'likes': 0,
                                    'token': jwt,
                                    'server_time': int(a.get("server_time") or time.time()),
                                    'aes_ak': bytes.fromhex(a["aes_ak"]) if (a.get("aes_ak") and isinstance(a["aes_ak"], str)) else (a.get("aes_ak") or AES_KEY),
                                    'iv_i': bytes.fromhex(a["iv_i"]) if (a.get("iv_i") and isinstance(a["iv_i"], str)) else (a.get("iv_i") or AES_IV),
                                    'functional_addrs': a.get("functional_addrs") or "202.81.106.94:39699",
                                    'informational_addrs': a.get("informational_addrs") or "202.81.106.13:39801",
                                    'release_version': "OB55",
                                    'client_version': "1.132.21",
                                    'server_url': a.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                                    'login_host': a.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                                    'login_payload_data': b"",
                                    'auth_type': 'guest',
                                    'auth_uid': str(uid),
                                    'auth_password': a.get("password", ""),
                                    'access_token': a.get("access_token", ""),
                                    'cached_at': time.time()
                                }
                                cache[str(uid)] = e
                                break
            except Exception: pass
        # Fallback to teams/*.json
        if not e and os.path.exists(TEAMS_DIR):
            try:
                for tf in os.listdir(TEAMS_DIR):
                    if tf.startswith("group_") and tf.endswith(".json"):
                        try:
                            with open(os.path.join(TEAMS_DIR, tf), "r", encoding="utf-8") as tfp:
                                tdata = json.load(tfp)
                                for a in tdata.get("accounts", []):
                                    if str(a.get("uid")) == str(uid):
                                        jwt = a.get("jwt_token") or a.get("token")
                                        if jwt:
                                            e = {
                                                'account_id': int(a.get("account_id") or uid),
                                                'nickname': a.get("nickname") or a.get("name") or f"TZR_{str(uid)[-4:]}",
                                                'region': tdata.get("region", "BD"),
                                                'level': int(a.get("level", 2) or 2),
                                                'exp': int(a.get("exp", 48) or 48),
                                                'likes': 0,
                                                'token': jwt,
                                                'server_time': int(a.get("server_time") or time.time()),
                                                'aes_ak': bytes.fromhex(a["aes_ak"]) if (a.get("aes_ak") and isinstance(a["aes_ak"], str)) else (a.get("aes_ak") or AES_KEY),
                                                'iv_i': bytes.fromhex(a["iv_i"]) if (a.get("iv_i") and isinstance(a["iv_i"], str)) else (a.get("iv_i") or AES_IV),
                                                'functional_addrs': a.get("functional_addrs") or "202.81.106.94:39699",
                                                'informational_addrs': a.get("informational_addrs") or "202.81.106.13:39801",
                                                'release_version': "OB55",
                                                'client_version': "1.132.21",
                                                'server_url': a.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                                                'login_host': a.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                                                'login_payload_data': b"",
                                                'auth_type': 'guest',
                                                'auth_uid': str(uid),
                                                'auth_password': a.get("password", ""),
                                                'access_token': a.get("access_token", ""),
                                                'cached_at': time.time()
                                            }
                                            cache[str(uid)] = e
                                            break
                                if e: break
                        except Exception: pass
            except Exception: pass
    if not e or not e.get("token"): return None
    if str(e.get("account_id", "")).isdigit(): e["account_id"] = int(e["account_id"])
    if not isinstance(e.get("login_payload_data"), (bytes, bytearray)):
        if isinstance(e.get("login_payload_data"), str):
            try: e["login_payload_data"] = bytes.fromhex(e["login_payload_data"])
            except Exception: e["login_payload_data"] = b""
        else:
            e["login_payload_data"] = b""
    if not e.get("functional_addrs"):
        e["functional_addrs"] = "202.81.106.94:39699"
    if isinstance(e.get("aes_ak"), str) and e["aes_ak"]:
        try: e["aes_ak"] = bytes.fromhex(e["aes_ak"])
        except Exception: e["aes_ak"] = AES_KEY
    elif isinstance(e.get("aes_ak"), dict) and "__bytes_hex__" in e["aes_ak"]:
        try: e["aes_ak"] = bytes.fromhex(e["aes_ak"]["__bytes_hex__"])
        except Exception: e["aes_ak"] = AES_KEY
    elif not isinstance(e.get("aes_ak"), (bytes, bytearray)):
        e["aes_ak"] = AES_KEY

    if isinstance(e.get("iv_i"), str) and e["iv_i"]:
        try: e["iv_i"] = bytes.fromhex(e["iv_i"])
        except Exception: e["iv_i"] = AES_IV
    elif isinstance(e.get("iv_i"), dict) and "__bytes_hex__" in e["iv_i"]:
        try: e["iv_i"] = bytes.fromhex(e["iv_i"]["__bytes_hex__"])
        except Exception: e["iv_i"] = AES_IV
    elif not isinstance(e.get("iv_i"), (bytes, bytearray)):
        e["iv_i"] = AES_IV
    return e

def cache_set(uid, data):
    cache = _load_token_cache()
    e = dict(data)
    jitter = random.uniform(-TOKEN_CACHE_TTL * 0.20, TOKEN_CACHE_TTL * 0.20)
    e["cached_at"] = time.time() + jitter
    cache[str(uid)] = e; _save_token_cache(cache)
    if DEBUG_TEAM_PACKETS: print_success(f"[CACHE] Saved UID {uid}")

def cache_invalidate(uid):
    cache = _load_token_cache()
    if str(uid) in cache:
        del cache[str(uid)]; _save_token_cache(cache)

def _update_cache_profile(data, level, exp):
    try:
        keys = []
        if data.get('auth_uid'): keys.append(str(data['auth_uid']))
        if data.get('auth_token'): keys.append(f"tok_{data['auth_token'][:20]}")
        if not keys: return
        cache = _load_token_cache(); ch = False
        for k in keys:
            if k in cache and isinstance(cache[k], dict):
                cache[k]['level'] = level; cache[k]['exp'] = exp; ch = True
        if ch: _save_token_cache(cache)
    except Exception: pass

# =========================== ENCRYPTION ===========================
async def aes_encrypt(payload, key, iv):
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(payload, AES.block_size))

async def get_playstore_version():
    loop = asyncio.get_event_loop()
    res = await loop.run_in_executor(None, lambda: play_scraper('com.dts.freefireth', lang='hi', country='id'))
    return res.get("version")


_VER_CACHE: Dict[str, Tuple[Tuple, float]] = {}
_VER_CACHE_LOCK = asyncio.Lock()
_VERCFG_SIGN_CACHE: Dict[str, str] = {}
DEFAULT_VERCFG_SIGN = "c8e41b7a93f02d56e1a94c7b8203f5d1"

def version_config_invalidate():
    _VER_CACHE.clear()
    print_warning("[VERSION] Cache invalidated")

async def version_config(region="ID"):
    reg = str(region or "BD").upper()
    now = time.time()
    if reg in _VER_CACHE and (now - _VER_CACHE[reg][1]) < 7200.0:
        return _VER_CACHE[reg][0]
    async with _VER_CACHE_LOCK:
        if reg in _VER_CACHE and (time.time() - _VER_CACHE[reg][1]) < 7200.0:
            return _VER_CACHE[reg][0]
        app_version = get_app_version(reg)
        lang = REGION_LANG.get(reg, "en")
        url = (f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
               f"&lang={lang}&device=android&channel=android&appstore=googleplay"
               f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0")
        try:
            r = await client.get(url); r.raise_for_status()
            d = r.json()
            su = d.get("server_url"); rv = d.get("remote_version"); lr = d.get("latest_release_version")
            gops = [u.strip() for u in d.get("gop_url","").split(";") if u.strip()]
            gop_1 = gops[0] if gops else "https://ffmconnect.ppmainecoonghj.com"
            if d.get("vercfg_sign"):
                _VERCFG_SIGN_CACHE[reg] = str(d["vercfg_sign"])
            if su:
                res = (lr or "OB55", rv or "1.132.21", su, gop_1, app_version)
                _VER_CACHE[reg] = (res, time.time())
                return res
        except Exception as e:
            print_error(f"[VERCONFIG] {e}")
        fallback = ("OB55", "1.132.21", "https://loginbp.ppmainecoonghj.com/", "https://ffmconnect.ppmainecoonghj.com", app_version or "1.132.21")
        _VER_CACHE[reg] = (fallback, time.time())
        return fallback

async def get_access_token(uid, password):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    hdrs = {"Host":"100067.connect.garena.com",
        "User-Agent":"Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)",
        "Content-Type":"application/x-www-form-urlencoded",
        "Accept-Encoding":"gzip, deflate, br","Connection":"close"}
    data = {"uid":str(uid),"password":password,"response_type":"token","client_type":"2",
        "client_secret":HEX_KEY,"client_id":"100067"}
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ("ban", "suspend", "frozen", "freeze", "terminated", "blocked", "disabled", "restricted")
    for attempt in range(5):
        try:
            r = await client.post(url, headers=hdrs, data=data)
            if r.status_code == 403:
                print_error(f"[BANNED] Account {uid} HTTP 403")
                return "BANNED"
            if r.status_code == 200:
                j = r.json()
                oid = j.get("open_id"); at = j.get("access_token"); pf = j.get("platform",4)
                if oid and at: return oid, at, pf
                ec = j.get("error_code") or j.get("code") or j.get("errno")
                em = str(j.get("error_message") or j.get("msg") or "").lower()
                if (ec in _BAN_CODES) or any(w in em for w in _BAN_WORDS):
                    print_error(f"[BANNED] Account {uid} banned/suspended (code={ec})")
                    return "BANNED"
            if r.status_code == 429:
                await asyncio.sleep(2.0 * (attempt + 1) + random.uniform(0.5, 1.5))
                continue
        except Exception: pass
        await asyncio.sleep(random.uniform(0.3, 0.8))
    return None

async def parse_results(parsed):
    out = {}
    for r in parsed:
        fd = {"wire_type": r.wire_type}
        if r.wire_type in ("varint", "string", "bytes"): fd["data"] = r.data
        elif r.wire_type == "length_delimited":
            fd["data"] = await parse_results(r.data.results)
        out[r.field] = fd
    return out

async def decode_protobuf(data):
    parsed = Parser().parse(data)
    return json.dumps(await parse_results(parsed))

def decode_protobuf_dict_safe(data):
    try:
        parsed = Parser().parse(data)
        return _recursive_dict(parsed)
    except Exception: return {}

def _recursive_dict(results):
    out = {}
    for r in results:
        fd = {"wire_type": r.wire_type}
        if r.wire_type in ("varint", "string", "bytes"): fd["data"] = r.data
        elif r.wire_type == "length_delimited":
            if hasattr(r.data, "results"): fd["data"] = _recursive_dict(r.data.results)
            elif isinstance(r.data, list): fd["data"] = _recursive_dict(r.data)
            else: fd["data"] = str(r.data)
        out[str(r.field)] = fd
    return out

def _decode_proto_manual(data):
    """Manual protobuf decode (fallback)."""
    result = {}; offset = 0; data_len = len(data)
    while offset < data_len:
        header = 0; shift = 0
        while offset < data_len:
            b = data[offset]; offset += 1
            header |= (b & 0x7F) << shift
            if not (b & 0x80): break
            shift += 7
            if shift > 28: break
        if header == 0: break
        fn = header >> 3; wt = header & 0x7
        if fn == 0: break
        if wt == 0:
            v = 0; shift = 0
            while offset < data_len:
                b = data[offset]; offset += 1
                v |= (b & 0x7F) << shift
                if not (b & 0x80): break
                shift += 7
                if shift > 63: break
            result[fn] = v
        elif wt == 2:
            length = 0; shift = 0
            while offset < data_len:
                b = data[offset]; offset += 1
                length |= (b & 0x7F) << shift
                if not (b & 0x80): break
                shift += 7
                if shift > 28: break
            if length > data_len - offset: break
            value = data[offset:offset+length]; offset += length
            try:
                s = value.decode('utf-8')
                if s and all(31 < ord(c) < 127 or ord(c) in (9,10,13) for c in s):
                    result[fn] = s
                else:
                    nested = _decode_proto_manual(value)
                    result[fn] = nested if nested else value.hex()
            except UnicodeDecodeError:
                nested = _decode_proto_manual(value)
                result[fn] = nested if nested else value.hex()
        elif wt == 5: offset += 4
        elif wt == 1: offset += 8
        else: break
    return result

# =========================== MANUAL PROTOBUF ENCODE ===========================
def encode_varint(n):
    if n < 0: return b''
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)

def build_proto(fields):
    parts = []
    for k, v in fields.items():
        if isinstance(v, dict):
            nested = build_proto(v)
            parts.append(encode_varint((k << 3) | 2) + encode_varint(len(nested)) + nested)
        elif isinstance(v, int):
            parts.append(encode_varint((k << 3) | 0) + encode_varint(v))
        elif isinstance(v, (str, bytes)):
            ev = v.encode() if isinstance(v, str) else v
            parts.append(encode_varint((k << 3) | 2) + encode_varint(len(ev)) + ev)
    return b''.join(parts)

def encrypt_api(plain_hex):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
        pad(bytes.fromhex(plain_hex), AES.block_size)).hex()

def encrypt_api_bytes(plain_bytes):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(plain_bytes, AES.block_size))

encrypt_aes = encrypt_api

# =========================== SQUAD PROTOBUF BUILDERS ===========================
def _pb_varint(fn, val): return encode_varint((fn << 3) | 0) + encode_varint(val)
def _pb_length(fn, val):
    enc = val.encode('utf-8') if isinstance(val, str) else val
    return encode_varint((fn << 3) | 2) + encode_varint(len(enc)) + enc

def create_proto(fields):
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(field, str): field = int(field)
        if isinstance(value, dict):
            packet.extend(_pb_length(field, bytes(create_proto(value))))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    packet.extend(_pb_length(field, bytes(create_proto(item))))
                elif isinstance(item, str): packet.extend(_pb_length(field, item))
                elif isinstance(item, (bytes, bytearray)): packet.extend(_pb_length(field, bytes(item)))
                elif isinstance(item, bool): packet.extend(_pb_varint(field, 1 if item else 0))
                elif isinstance(item, int): packet.extend(_pb_varint(field, item))
        elif isinstance(value, bool): packet.extend(_pb_varint(field, 1 if value else 0))
        elif isinstance(value, int): packet.extend(_pb_varint(field, value))
        elif isinstance(value, str): packet.extend(_pb_length(field, value))
        elif isinstance(value, (bytes, bytearray)): packet.extend(_pb_length(field, bytes(value)))
    return bytes(packet)

def create_packet(Pk, N, K, V):
    if isinstance(K, str): K = bytes.fromhex(K) if len(K) == 32 else K.encode()
    if isinstance(V, str): V = bytes.fromhex(V) if len(V) == 32 else V.encode()
    PkEnc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(Pk), 16)).hex()
    L = len(PkEnc) // 2
    hexlen = hex(L)[2:]
    if len(hexlen) % 2 != 0: hexlen = '0' + hexlen
    pad_len = 12 - len(N) - len(hexlen)
    if pad_len < 0: pad_len = 0
    return bytes.fromhex(N + ('0' * pad_len) + hexlen + PkEnc)

# =========== SQUAD PACKETS ===========
def _sq_prefix(base, region="BD"):
    reg = str(region).upper() if region else "BD"
    if reg in ("ID", "BD"):
        return base + "19"
    if reg == "IND":
        return base + "14"
    return base + "15"   # default

OB55_MAP_RESOURCES = [
    {1: 3, 2: 394}, {1: 4, 2: 391}, {1: 5, 2: 192},
    {1: 29, 2: 204}, {1: 22, 2: 120}, {1: 14, 2: 175}, {1: 21},
]

# ==================== TEAM PACKETS (Glory region-aware) ====================
def create_team(key, iv, region="BD", game_version="1.132.21", mode=1, match_mode=1):
    region = (str(region).upper() if region else "BD")
    cmd = _sq_prefix("05", region)
    fields = {1: 1, 2: {2: bytes.fromhex("01"), 3: int(mode), 4: 3, 5: "en",
            8: {1: "IDC3", 2: 123, 3: region}, 9: 2,
            10: bytes.fromhex("01090a0b1219202729"), 11: 1, 13: int(match_mode),
            14: {1: "08FBA33B4BABE2790205390333330000009700050092005F72697EB2134DCBB2467625142201040e38e848dc0e748c3f6aa04d81000000ff1113090dcacfa16d",
                2: 478, 3: "7e585d55", 4: "y[Z]", 6: 12, 7: "15686677735a7506101c",
                8: str(game_version), 9: 3, 10: 1, 11: "03626253513637754174"},
            19: 329, 21: bytes.fromhex("374f521955"),
            24: OB55_MAP_RESOURCES, 27: "a_6534489873065906362"}}
    return create_packet(create_proto(fields).hex(), cmd, key, iv)


def team_fresh(account_id, key, iv, region="BD"):
    cmd = _sq_prefix("05", region)
    return create_packet(create_proto({1: 72, 2: {1: int(account_id)}}).hex(), cmd, key, iv)

def invite_player_in_team(target_uid, key, iv, region="BD"):
    reg = str(region).upper() if region else "BD"
    return create_packet(create_proto({1: 2, 2: {1: int(target_uid), 2: reg, 4: 1}}).hex(),
                         _sq_prefix("05", region), key, iv)

def accept_team_invite(target_uid, group_id, key, iv, region="BD", game_version="1.132.21"):
    reg = str(region).upper() if region else "BD"
    fields = {1: 4, 2: {1: int(target_uid), 3: int(target_uid),
        4: bytes.fromhex("0107090a0b120f19202729"), 8: 1,
        9: {1: "08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d",
            2: 235, 3: {14: 80, 11: 86}, 4: "{Y\\R", 6: 13, 7: {2: 4},
            8: str(game_version or "1.132.21"), 9: 2, 10: 1, 11: "0362625351"},
        10: str(group_id),
        11: {"1": "IDC3", "2": 107, "3": reg}, 13: "en", 16: "374f5219",
        20: {1: 21}, 23: "a_6534489873065906362",
        24: "https://dl-sg-production.freefiremobile.com/",
        27: {1: 2, 2: 4}}}
    return create_packet(create_proto(fields).hex(), _sq_prefix("05", region), key, iv)

def start_match_team(account_id, key, iv, region="BD", mode=1, match_mode=1):
    cmd = _sq_prefix("05", region)
    reg = str(region).upper() if region else "BD"
    fields = {
        1: 9,
        2: {
            1: int(account_id),
            3: int(mode),
            4: 3,
            7: {1: "IDC3", 2: 410, 3: reg},
            8: int(match_mode),
            13: int(match_mode),
            14: int(match_mode)
        }
    }
    return create_packet(create_proto(fields).hex(), cmd, key, iv)

def ready_for_game(uid, key, iv, region="BD"):
    cmd = _sq_prefix("05", region)
    return create_packet(create_proto({1: 15, 2: {1: int(uid), 2: 1}}).hex(), cmd, key, iv)


# ==================== REGION PROFILES (from Glory) ====================
REGION_PROFILES: Dict[str, Dict[str, Any]] = {
    "IND": {
        "pkg_name":            "com.garena.game.ffi",
        "apk_hash":            "dd9d4c174e0472d34b7fd34bd5924bc9",
        "app_dir":             "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==",
        "lib_arch":            "arm64",
        "lib_field_73":        3,
        "lib_field_76":        3,
        "cpu_arch_field_81":   "64",
        "cpu_details":         "ARM64 FP ASIMD AES | 2200 | 8",
        "screen_w":            2340,
        "screen_h":            1080,
        "dpi":                 "295",
        "mem_field_16":        5586,
        "gpu_renderer":        "Mali-G57 MC2",
        "gpu_version":         "OpenGL ES 3.2 v1.r38p1",
        "model":               "samsung SM-A155F",
        "os_version":          "Android OS 14 / API-34 (UP1A.231005.007/E156BXXS6AYD4)",
        "carrier":             "airtel",
        "net_type":            "CarrierDataNetwork",
        "net_apn":             "airtel",
        "net_gen":             "4G",
        "city":                "Coimbatore",
        "state":               "TN",
        "client_version_code": "2019121269",
        "memory_sig_94":       "KqsHT54jON6bxITmlrRyOrXWBqKqZ4BoqPzT/mhtriAfRt2dt7gC8pnAJfj11alcEUA5sD8BshSYQhxXT9RFmU6YzcI1FKK4MwxJcF4+kvelPD1H",
        "storage_95":          111207,
        "hotfix_106":          "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87",
        "hotfix_hash_107":     "1.6168622e0868ddbd",
        "mem_60": 108009, "mem_61": 3859, "mem_62": 5023,
        "mem_64": 3987,   "mem_65": 108009, "mem_66": 3987, "mem_67": 108009,
        "field_70":            4,
        "region_code_26":      "IND",
        "field_104":           11921,
        "default_client_version": "1.134.14",
        "play_pkg":            "com.garena.game.ffi",
    },
    "DEFAULT": {
        "pkg_name":            "com.dts.freefireth",
        "apk_hash":            "b8e0cd5e295eee42f5860d3c86e483dd",
        "app_dir":             "/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==",
        "lib_arch":            "arm",
        "lib_field_73":        2,
        "lib_field_76":        1,
        "cpu_arch_field_81":   "32",
        "cpu_details":         "ARMv7 VFPv3 NEON | 2002 | 8",
        "screen_w":            1672,
        "screen_h":            750,
        "dpi":                 "338",
        "mem_field_16":        3702,
        "gpu_renderer":        "Mali-G52",
        "gpu_version":         "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8",
        "model":               "samsung SM-E135F",
        "os_version":          "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)",
        "carrier":             "airtel",
        "net_type":            "CarrierDataNetwork",
        "net_apn":             "airtel",
        "net_gen":             "Cellular",
        "city":                "Khulna",
        "state":               "D",
        "client_version_code": "2019121229",
        "memory_sig_94":       "KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG",
        "storage_95":          111107,
        "hotfix_106":          "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6b2078db9d22dd98f8e9386a39af8462",
        "hotfix_hash_107":     "c8e41b7a93f02d56e1a94c7b8203f5d1",
        "mem_60": 52037, "mem_61": 5355, "mem_62": 3723,
        "mem_64": 5483,  "mem_65": 52037, "mem_66": 5483, "mem_67": 52037,
        "field_70":            2,
        "region_code_26":      "ID",
        "field_104":           53792,
        "default_client_version": "1.132.21",
        "play_pkg":            "com.dts.freefireth",
    },
}

def _get_region_profile(region: str) -> Dict[str, Any]:
    return REGION_PROFILES.get((region or "ID").upper(), REGION_PROFILES["DEFAULT"])

# ==================== VERSION / LOGIN ====================
def get_app_version(region: str = "ID") -> str:
    prof = _get_region_profile(region)
    try:
        return play_scraper(prof["play_pkg"]).get("version") or prof["default_client_version"]
    except Exception:
        return prof["default_client_version"]

# ==================== BR RANKED PACKETS (match.txt / TZR) ====================
# ==================== BR RANKED PACKET CONSTANTS ====================
_BRR_14_1 = "088B823F5EADA61E020101000000000000130002001100014F7328B60F0000004676251400000000000000000000000000000000000000ff00000000cacfa16d"
_BRR_14_3 = (
    "7e585b531407064e5c060f5c545605510454060e0f565a0855000f5700035a530501545107070f061109074b7d5c47424e1e"
    "061e091f1409034b0651787401576e46627e7d644e407464567f730e770f637c047f7f051506447b5a645670557f4279637f"
    "76515773704f597657585a5b565764410b115e59594c1e647e1a714642094a606a66470644425348544360134b7f4e400f6f"
    "7d705d426a1e410e0a150701447c7d404954417d7c43047e42537d64797c07467f780c5c6e0e797e0b140e4a460f66185362"
    "65196d0f7241625c4453437e5d4e1d7819574e44790c14044b1d704a5c70461740565e78586c404f455a5a03070f634e0640"
    "517f0a1b084b734f02707b5b4f79080300447a664575624c725b7d5552565b5c02051506004d060f475f4e737f7d5f0c6773"
    "42414c7066536701705f70615d4c510f1b054b701a0652646507764e1d055e055f600257431957057013771c61070b150644"
    "504e7f50407c6e770763610345696871036442551d4b4c007f74720b1404064e49710113505e4479517a405363634a434207"
    "004e78014d5f784f700a15024a59444b5f7f5e5f5c774554435f1362705041547c6641190b6c6c4005"
)
_BRR_14_7  = "1c07444b420505050507161c627f716373697b5f547150535453"
_BRR_14_11 = (
    "bbSQ68RnTqvPAtV2KyoVlUpGpMXJXdsTiFVIfJ+7BSOgmZQUjUvIfl0abSNF8A1HaobXTtLCKIlke271rUesYIqWs6tBxcqptWSE"
    "Nyp+OpIiHEebgPPkp8mJfTKx7/xyTOd5+r5nUtDiWOsvk4x70kFRzYYsXslFyxgcs7i+Gd8pistEh4oIKBhK/pqObAPonP2MRfyk"
    "XVlwr2aqYNWaiKvwg160yg5QMrxBhKPEktDUEREOLOOqTn7BgyPCchOSmO3O8665pTjHzZx4wKV+Hz7KcuPNqZMWBrsFwcw8/eAC"
    "ZfvSWDZKhXivvchspGQatFjdQV83z+czsP+ALOPx2Rvf1Yw1LAp5PgOw2clCOQ9hOxyyv8mq4RDK1cJDGOT/L8xrv08eZpExjA7g"
    "5P6uf0B8To3U8sKTKHevbdoRAC/lUfWL9PaS6jLp9cN9VLgpe1/xpLkc8dw9X4PpGswKOeeuR2Vm8oX15lhOWj3oLMfzgXssimHx"
    "rAQrRG/nHre5Nn4cXhnA/MAG3SrDErspw+lquHeq4ZGjUpxo+fjKk2SymcYgAO2RW0IsyV9b9vJ5j771OZd2PJs05ThGtVgFA/hW"
    "g/tAmYv5S0y4y52b1AOiaqtkmp6HNjguqYIaE90v5uOmlBOBeMwMD/Lb3mRs9vQRTZNxN3nsQ/2FZwMbt52n3pUNmSvfLyacmJ1n"
    "Zy2LDTIXAbRXgk561x4="
)

# ==================== TEAM PACKETS ====================
def ARIYAN_br_create_team(key, iv, game_version="1.132.21", region="BD"):
    # BR Ranked mode — field 14 uses BRR constants (mode 6)
    reg = str(region or "BD").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}],
            9: 2,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _BRR_14_1,
                2: 181,
                3: bytes.fromhex(_BRR_14_3),
                4: "vYY]", 6: 12,
                7: bytes.fromhex(_BRR_14_7),
                8: str(game_version or "1.132.21"), 9: 6, 10: 1,
                11: b"\x03" + _BRR_14_11.encode(),
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: OB55_MAP_RESOURCES,
        }
    }
    return ARIYAN_br_create_packet(ARIYAN_br_create_proto(fields).hex(), _ARIYAN_br_prefix(reg), key, iv)

def ARIYAN_br_create_proto(fields):
    """Alias to create_proto for match.txt BR Ranked packets."""
    return create_proto(fields)

def ARIYAN_br_create_packet(hex_data, prefix, key, iv):
    """Alias to create_packet for match.txt BR Ranked packets."""
    return create_packet(hex_data, prefix, key, iv)

def _ARIYAN_br_prefix(region="BD"):
    reg = str(region).upper() if region else "BD"
    if reg == "IND": return "0514"
    if reg == "BD": return "0519"
    return "0515"

def ARIYAN_br_join_match(account_id, group_id, key, iv, region="BD", game_version="1.132.21"):
    """BR Ranked - join match packet."""
    reg = str(region or "BD").upper()
    fields = {1: 4, 2: {1: int(account_id), 3: int(account_id),
        4: bytes.fromhex("0107090a0b120f19202729"), 8: 1,
        9: {1: "08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d",
            2: 235, 3: {14: 80, 11: 86}, 4: "{Y\\R", 6: 13, 7: {2: 4},
            8: str(game_version), 9: 2, 10: 1, 11: "0362625351"},
        10: str(group_id), 11: {1: "IDC3", 2: 107, 3: reg},
        13: "en", 16: "374f5219", 20: {1: 21}, 23: "a_6534489873065906362",
        24: "https://dl-sg-production.freefiremobile.com/", 27: {1: 2, 2: 4}}}
    return ARIYAN_br_create_packet(ARIYAN_br_create_proto(fields).hex(), _ARIYAN_br_prefix(reg), key, iv)

def ARIYAN_br_start_match(account_id, key, iv, region="BD"):
    """BR Ranked - start match packet."""
    reg = str(region or "BD").upper()
    fields = {1: 9, 2: {1: int(account_id), 7: {1: "IDC3", 2: 410, 3: reg}}}
    return ARIYAN_br_create_packet(ARIYAN_br_create_proto(fields).hex(), _ARIYAN_br_prefix(reg), key, iv)

def ARIYAN_br_get_team(account_id, key, iv):
    """BR Ranked - refresh/get team state packet."""
    return ARIYAN_br_create_packet(ARIYAN_br_create_proto({1: 72, 2: {1: int(account_id)}}).hex(), "0515", key, iv)

# Backward-compatibility aliases
KaWsAr_create_team = ARIYAN_br_create_team
KaWsAr_create_proto = ARIYAN_br_create_proto
KaWsAr_create_packet = ARIYAN_br_create_packet
_KaWsAr_br_prefix = _ARIYAN_br_prefix
KaWsAr_join_match = ARIYAN_br_join_match
KaWsAr_start_match = ARIYAN_br_start_match
KaWsAr_get_team = ARIYAN_br_get_team

# =========================== MAJORLOGIN / GETLOGIN ===========================

# ==================== get_payload & build_majorlogin_payload (LEVEL-UP-OUT REAL CLIENT) ====================
_REAL_CLIENT_PROFILE = {
    8:  "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)",
    9:  "Handheld",
    12: 1672,
    13: 750,
    14: "338",
    15: "ARMv7 VFPv3 NEON | 2002 | 8",
    16: 3702,
    17: "Mali-G52",
    18: "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8",
    24: "Handheld",
    25: "samsung SM-E135F",
    57: "7428b253defc164018c604a1ebbfebdf",
    60: 52037,
    61: 5355,
    62: 3723,
    63: 3,
    64: 5483,
    65: 52037,
    66: 5483,
    67: 52037,
    74: "/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/lib/arm",
    77: "7428b253defc164018c604a1ebbfebdf|/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/base.apk",
    90: "Khulna",
    91: "D",
    94: "KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG",
    96: '{"cur_rate":null,"support_etc2":false}',
    104: 53792,
    105: 1,
    106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6b2078db9d22dd98f8e9386a39af8462",
    107: DEFAULT_VERCFG_SIGN,
}

def _pb_encode_ordered(fields: Dict[int, Any]) -> bytes:
    buf = bytearray()
    for num in sorted(int(k) for k in fields.keys()):
        val = fields[num] if num in fields else fields.get(str(num))
        if val is None:
            continue
        if isinstance(val, bool):
            val = int(val)
        if isinstance(val, int):
            buf.extend(_pb_varint(num, val))
        elif isinstance(val, (bytes, bytearray)):
            buf.extend(_pb_length(num, bytes(val)))
        else:
            buf.extend(_pb_length(num, str(val)))
    return bytes(buf)

_FIELD_102_BYTES = bytes.fromhex("4503454457550c0766")

def _build_real_login_fields(access_token, open_id, platform, client_version, dev=None, lang_code="en", region="BD") -> Dict[int, Any]:
    plat_str = str(platform)
    plat_int = int(platform) if str(platform).isdigit() else 4
    reg = str(region or "BD").upper()
    f = dict(_REAL_CLIENT_PROFILE)
    f[107] = _VERCFG_SIGN_CACHE.get(reg, DEFAULT_VERCFG_SIGN)
    if isinstance(dev, dict):
        if dev.get("system_software"): f[8] = str(dev["system_software"])
        if dev.get("screen_width"):
            try: f[12] = int(dev["screen_width"])
            except Exception: pass
        if dev.get("screen_height"):
            try: f[13] = int(dev["screen_height"])
            except Exception: pass
        if f.get(12, 0) < f.get(13, 0):
            f[12], f[13] = f[13], f[12]
        if dev.get("screen_dpi"): f[14] = str(dev["screen_dpi"])
        if dev.get("processor_details"): f[15] = str(dev["processor_details"])
        if dev.get("memory"):
            try: f[16] = int(dev["memory"])
            except Exception: pass
        if dev.get("gpu_renderer"): f[17] = str(dev["gpu_renderer"])
        if dev.get("gpu_version"): f[18] = str(dev["gpu_version"])
        if dev.get("model"):
            br = str(dev.get("brand") or "").strip()
            md = str(dev["model"]).strip()
            f[25] = md if (not br or md.lower().startswith(br.lower())) else f"{br} {md}"
    is_arm64 = "ARM64" in str(f.get(15, "")).upper()
    f.update({
        3:   str(datetime.now())[:-7],
        4:   "free fire",
        5:   1 if plat_str in ("1", "4") else plat_int,
        7:   str(client_version or "1.132.21"),
        11:  "CarrierDataNetwork",
        19:  (dev or {}).get("unique_device_id") or f"Google|{uuid.uuid4()}",
        20:  (dev or {}).get("client_ip") or "103.145.112.210",
        21:  lang_code,
        22:  str(open_id),
        23:  plat_str,
        26:  reg,
        29:  str(access_token),
        30:  1,
        42:  "Cellular",
        73:  3 if is_arm64 else 2,
        74:  "/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/lib/" + ("arm64" if is_arm64 else "arm"),
        76:  1,
        78:  3,
        79:  2 if is_arm64 else 1,
        81:  "64" if is_arm64 else "32",
        83:  "2019121229",
        86:  "OpenGLES2",
        87:  8191,
        88:  plat_int,
        92:  random.randint(8000, 18000),
        93:  "android",
        95:  111107,
        97:  1,
        98:  1,
        99:  "0",
        100: plat_str,
        102: _FIELD_102_BYTES,
        103: 1,
    })
    return f

def _mini_random_ip(region="BD"):
    if str(region).upper() in ("IND", "IN"):
        a, b = random.choice([(27, 56), (27, 61), (49, 36), (106, 200), (157, 48), (223, 178)])
    else:
        a, b = random.choice([(42, 0), (59, 152), (103, 108), (103, 230), (118, 179), (27, 147)])
    return f"{a}.{b}.{random.randint(1, 254)}.{random.randint(2, 253)}"


async def get_server_time_async():
    from datetime import timezone
    try:
        r = await client.head("https://www.google.com", timeout=3.0)
        sd = r.headers.get("Date")
        if sd:
            dt = datetime.strptime(sd, "%a, %d %b %Y %H:%M:%S GMT")
            return int(dt.replace(tzinfo=timezone.utc).timestamp()), dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass
    return int(time.time()), time.strftime("%Y-%m-%d %H:%M:%S")


_NEW_DEVICE_NAMES = [
    "samsung SM-S918B",
    "samsung SM-S908B",
    "OnePlus CPH2449",
    "Xiaomi 2210132G",
    "Google Pixel 7 Pro",
    "Nothing A065",
]

_NEW_ANDROID_OS = [
    "Android OS 11 / API-30 (RP1A.200720.012)",
    "Android OS 12 / API-31 (SP1A.210812.016)",
    "Android OS 13 / API-33 (TP1A.220624.014)",
    "Android OS 14 / API-34 (UP1A.231005.007)",
    "Android OS 15 / API-35 (AP3A.240905.015.A2)",
]


def _build_ariyan_login_dict(access_token, open_id, ts_str, rand_ad_id, rand_ip,
                             region="BD", client_ver=None):
    reg = str(region or "BD").upper()
    chosen_device = random.choice(_NEW_DEVICE_NAMES)
    chosen_os = random.choice(_NEW_ANDROID_OS)
    ARIYAN_A9X = {}

    if reg in ("IND", "IN"):
        ARIYAN_A9X[3] = ts_str
        ARIYAN_A9X[4] = "free fire"
        ARIYAN_A9X[5] = 1
        ARIYAN_A9X[7] = str(client_ver or "1.134.21")
        ARIYAN_A9X[8] = chosen_os
        ARIYAN_A9X[9] = "Handheld"
        ARIYAN_A9X[10] = "WIFI"
        ARIYAN_A9X[11] = "WIFI"
        ARIYAN_A9X[12] = 1610
        ARIYAN_A9X[13] = 720
        ARIYAN_A9X[14] = "272"
        ARIYAN_A9X[15] = "ARM64 FP ASIMD AES | 5606 | 8"
        ARIYAN_A9X[16] = 7659
        ARIYAN_A9X[17] = "Adreno (TM) 610"
        ARIYAN_A9X[18] = "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)"
        ARIYAN_A9X[19] = rand_ad_id
        ARIYAN_A9X[20] = rand_ip
        ARIYAN_A9X[21] = "en"
        ARIYAN_A9X[22] = str(open_id)
        ARIYAN_A9X[23] = "4"
        ARIYAN_A9X[24] = "Handheld"
        ARIYAN_A9X[25] = chosen_device
        ARIYAN_A9X[26] = "IND"
        ARIYAN_A9X[29] = str(access_token)
        ARIYAN_A9X[30] = 1
        ARIYAN_A9X[41] = "WIFI"
        ARIYAN_A9X[42] = "WIFI"
        ARIYAN_A9X[57] = "7428b253defc164018c604a1ebbfebdf"
        ARIYAN_A9X[60] = 105308
        ARIYAN_A9X[61] = 71063
        ARIYAN_A9X[62] = 2425
        ARIYAN_A9X[64] = 71191
        ARIYAN_A9X[65] = 105308
        ARIYAN_A9X[66] = 71191
        ARIYAN_A9X[67] = 105308
        ARIYAN_A9X[73] = 3
        ARIYAN_A9X[74] = "/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/lib/arm64"
        ARIYAN_A9X[76] = 3
        ARIYAN_A9X[77] = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/base.apk"
        ARIYAN_A9X[78] = 3
        ARIYAN_A9X[79] = 2
        ARIYAN_A9X[81] = "64"
        ARIYAN_A9X[83] = "2019121269"
        ARIYAN_A9X[86] = "OpenGLES2"
        ARIYAN_A9X[87] = 4095
        ARIYAN_A9X[88] = 4
        ARIYAN_A9X[92] = 23280
        ARIYAN_A9X[93] = "android"
        ARIYAN_A9X[94] = "KqsHT0cG8J6T3KEYS5LdBYzcF7/3nDqu2jkhBqo5qOU5dHm1PoLlrhou3p5Rei7YKosANKYYDfUDguXUGUyDaZPlgPtHI8h/8YUY6YVDwfkg1fQf"
        ARIYAN_A9X[95] = 111207
        ARIYAN_A9X[96] = '{"cur_rate":[60,90,120],"support_etc2":false}'
        ARIYAN_A9X[97] = 1
        ARIYAN_A9X[99] = "4"
        ARIYAN_A9X[100] = "4"
        ARIYAN_A9X[104] = 35985
        ARIYAN_A9X[105] = 1
        ARIYAN_A9X[106] = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066"
        ARIYAN_A9X[107] = "1.1686d744a88f55b9"
    else:
        ARIYAN_A9X[3] = ts_str
        ARIYAN_A9X[4] = "free fire"
        ARIYAN_A9X[5] = 1
        ARIYAN_A9X[7] = str(client_ver or "1.132.21")
        ARIYAN_A9X[8] = chosen_os
        ARIYAN_A9X[9] = "Handheld"
        ARIYAN_A9X[10] = "WIFI"
        ARIYAN_A9X[11] = "WIFI"
        ARIYAN_A9X[12] = 1610
        ARIYAN_A9X[13] = 720
        ARIYAN_A9X[14] = "272"
        ARIYAN_A9X[15] = "ARM64 FP ASIMD AES | 5606 | 8"
        ARIYAN_A9X[16] = 7659
        ARIYAN_A9X[17] = "Adreno (TM) 610"
        ARIYAN_A9X[18] = "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)"
        ARIYAN_A9X[19] = rand_ad_id
        ARIYAN_A9X[20] = rand_ip
        ARIYAN_A9X[21] = "en"
        ARIYAN_A9X[22] = str(open_id)
        ARIYAN_A9X[23] = "4"
        ARIYAN_A9X[24] = "Handheld"
        ARIYAN_A9X[25] = chosen_device
        ARIYAN_A9X[26] = "BD"
        ARIYAN_A9X[29] = str(access_token)
        ARIYAN_A9X[30] = 1
        ARIYAN_A9X[41] = "WIFI"
        ARIYAN_A9X[42] = "WIFI"
        ARIYAN_A9X[57] = "7428b253defc164018c604a1ebbfebdf"
        ARIYAN_A9X[60] = 105308
        ARIYAN_A9X[61] = 71075
        ARIYAN_A9X[62] = 2425
        ARIYAN_A9X[64] = 71203
        ARIYAN_A9X[65] = 105308
        ARIYAN_A9X[66] = 71203
        ARIYAN_A9X[67] = 105308
        ARIYAN_A9X[73] = 2
        ARIYAN_A9X[74] = "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64"
        ARIYAN_A9X[76] = 1
        ARIYAN_A9X[77] = "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk"
        ARIYAN_A9X[78] = 3
        ARIYAN_A9X[79] = 2
        ARIYAN_A9X[81] = "64"
        ARIYAN_A9X[83] = "2019121229"
        ARIYAN_A9X[85] = 3
        ARIYAN_A9X[86] = "OpenGLES2"
        ARIYAN_A9X[87] = 4095
        ARIYAN_A9X[88] = 4
        ARIYAN_A9X[92] = 10123
        ARIYAN_A9X[93] = "android"
        ARIYAN_A9X[94] = "KqsHT/JBfwCTDMrgzKaDGNvGCbzfv1uZ2UygUeRU+Tgdrz78N42mIyaTLaKXIJ2Wx1WsVrUvLhxBcq2OO0dMoVwxYeruFFxb/8ByahXQZzVgE5Vq"
        ARIYAN_A9X[95] = 111207
        ARIYAN_A9X[96] = '{"cur_rate":[60,90,120],"support_etc2":false}'
        ARIYAN_A9X[97] = 1
        ARIYAN_A9X[99] = "4"
        ARIYAN_A9X[100] = "4"
        ARIYAN_A9X[102] = bytes.fromhex("43014246555d055663")
        ARIYAN_A9X[103] = 1
        ARIYAN_A9X[104] = 49863
        ARIYAN_A9X[105] = 1
        ARIYAN_A9X[106] = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066"
        ARIYAN_A9X[107] = "1.7808b26c4b1c200c"

    return ARIYAN_A9X


async def get_payload(access_token, open_id, platform, version,
                      lang_code="en", region="ID", uid_hint=None):
    _, server_time_str = await get_server_time_async()
    reg = str(region or "BD").upper()
    dev = get_device_for_account(str(uid_hint or open_id))
    rand_ip = dev.get("client_ip") or _mini_random_ip(reg)
    rand_ad_id = dev.get("unique_device_id") or f"Google|{uuid.uuid4()}"
    ARIYAN_A9X = _build_ariyan_login_dict(
        access_token, open_id, server_time_str, rand_ad_id, rand_ip,
        region=reg, client_ver=version,
    )
    enc_payload = bytes.fromhex(encrypt_aes(create_proto(ARIYAN_A9X).hex()))
    return enc_payload, enc_payload


async def build_majorlogin_payload(open_id, access_token, platform, client_version, dev, region="BD"):
    try:
        f = _build_real_login_fields(access_token, open_id, platform, client_version, dev=dev, region=region)
        return encrypt_api_bytes(_pb_encode_ordered(f))
    except Exception as e:
        print_error(f"build_majorlogin_payload: {e}"); return None


# ==================== GL Login HTTP (LEVEL-UP-OUT) ====================
async def gl_major_login(payload, login_url, release_version):
    url = f"{login_url.rstrip('/')}/MajorLogin"
    req_headers = {
        "Host": "loginbp.ppmainecoonghj.com",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer ",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": f"{release_version}",
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1",
    }
    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False; ssl_context.verify_mode = ssl.CERT_NONE
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
            async with session.post(url, headers=req_headers, data=payload, ssl=ssl_context) as response:
                response_content = await response.read()
                print_info(f"MAJOR-LOGIN status={response.status} len={len(response_content)}")
                if _check_majorlogin_ban(None, response_content):
                    return "BANNED"
                if response.status != 200 or len(response_content) < 40: return None
                best = None; best_score = -1; best_off = 0
                for offset in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                    if offset >= len(response_content): continue
                    cb = response_content[offset:]
                    cand = None
                    try: cand = decode_protobuf_dict(cb)
                    except Exception: cand = None
                    if not cand:
                        try:
                            c2 = decode_protobuf_2(cb)
                            if c2: cand = {str(k): {"data": v} for k, v in c2.items()}
                        except Exception: cand = None
                    if not cand: continue
                    keys = set(cand.keys())
                    has_jwt = ("8" in keys) or (8 in keys)
                    has_url = ("10" in keys) or (10 in keys)
                    score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                    if score > best_score:
                        best = cand; best_score = score; best_off = offset
                    if has_jwt and has_url: break
                if not best or (("8" not in best) and (8 not in best)):
                    version_config_invalidate()
                    return None
                best["__RAW_HEX__"] = response_content.hex()
                best["__OFFSET__"] = best_off
                return best
    except Exception as e:
        print_error(f"MAJOR-LOGIN {e}"); return None

async def gl_get_login_data(payload, jwt_token, server_url, release_version):
    url = f"{server_url.rstrip('/')}/GetLoginData"
    _host = server_url.replace("https://","").replace("http://","").split("/")[0] or "clientbp.ppmainecoonghj.com"
    hdrs = {
        "Host": _host, "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": f"{release_version}",
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1",
    }
    try:
        import aiohttp, ssl
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False; ssl_ctx.verify_mode = ssl.CERT_NONE
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as s:
            async with s.post(url, headers=hdrs, data=payload, ssl=ssl_ctx) as r:
                if r.status != 200: return None
                content = await r.read()
                for off in [0,64,48,32,80,16,128,8,96]:
                    if off >= len(content): continue
                    try:
                        from protobuf_decoder.protobuf_decoder import Parser
                        c = {str(f.id): f for f in Parser().parse(content[off:])}
                        if c and len(c) >= 3: return c
                    except Exception: pass
        return None
    except Exception: return None

def _check_majorlogin_ban(proto, raw_bytes: bytes = b"") -> bool:
    _BAN_STATUS = {2, 3, 8, 9, 10, 14, 15}
    status = getattr(proto, 'status', None) or getattr(proto, 'error_code', None)
    if status in _BAN_STATUS:
        return True
    _BAN_WORDS = ("protection bypass", "ban", "suspend", "frozen", "terminat", "block", "disabled", "restricted")
    msg = str(getattr(proto, 'error_msg', '') or getattr(proto, 'msg', '') or '').lower()
    if any(w in msg for w in _BAN_WORDS):
        return True
    if raw_bytes:
        low_raw = raw_bytes.decode("latin1", errors="ignore").lower()
        if any(w in low_raw for w in ("protection bypass", "suspended", "account banned", "frozen")):
            return True
    return False

async def send_majorlogin(data, release_version, server_url):
    try:
        url = f"{server_url}MajorLogin" if server_url.endswith('/') else f"{server_url}/MajorLogin"
        hdrs = headers.copy(); hdrs["ReleaseVersion"] = str(release_version)
        hdrs["X-GA-SV"] = str(int(time.time()))
        hdrs["Host"] = "loginbp.ppmainecoonghj.com"
        r = await client.post(url, headers=hdrs, data=data)
        if r.status_code != 200:
            print_error(f"[MAJORLOGIN] HTTP {r.status_code}"); return None
        c = r.content
        if _check_majorlogin_ban(None, c):
            return "BANNED"
        if len(c) < 40: return None
        for off in [0, 64] + list(range(128)):
            try:
                m = thunderFF_pb2.MajorLoginRes(); m.ParseFromString(c[off:])
                if _check_majorlogin_ban(m, c):
                    return "BANNED"
                if m.region and m.token: return m
            except Exception: continue
        version_config_invalidate()
        return None
    except Exception as e:
        print_error(f"[MAJORLOGIN] {e}")
        if "DecodeError" in repr(e):
            version_config_invalidate()
        return None

async def send_getlogin(data, base_url, token, release_version):
    try:
        url = f"{base_url.rstrip('/')}/GetLoginData"
        hdrs = headers.copy()
        hdrs["ReleaseVersion"] = release_version
        hdrs["X-GA-SV"] = str(int(time.time()))
        hdrs['Authorization'] = f"Bearer {token}"
        try:
            from urllib.parse import urlparse as _urlp
            hdrs['Host'] = (_urlp(base_url).hostname or "clientbp.ppmainecoonghj.com")
        except Exception:
            hdrs['Host'] = "clientbp.ppmainecoonghj.com"
        r = await client.post(url, headers=hdrs, data=data)
        if r.status_code != 200: return None
        c = r.content
        rp = thunderFF_pb2.GetLoginDataRes()
        ok = False
        try:
            rp.ParseFromString(c)
            if rp.functional_addrs or rp.informational_addrs: ok = True
        except Exception: pass
        if not ok:
            for off in range(min(128, len(c))):
                try:
                    cand = thunderFF_pb2.GetLoginDataRes(); cand.ParseFromString(c[off:])
                    if cand.functional_addrs or cand.informational_addrs:
                        rp = cand; break
                except Exception: continue
        dd = {}
        try:
            parsed = Parser().parse(c.hex())
            dd = await parse_results(parsed)
        except Exception: pass
        return rp, dd
    except Exception: return None

# =========================== HTTP PING ===========================
async def send_ping(account_id, token, release_version, ping_url=None):
    try:
        try: acc = int(account_id)
        except Exception: acc = 0
        now_ms = int(time.time() * 1000)
        payload = struct.pack("<Q", acc & 0xFFFFFFFFFFFFFFFF) + struct.pack("<Q", now_ms & 0xFFFFFFFFFFFFFFFF)
        req_id = secrets.token_urlsafe(18)[:22]
        hdrs = {
            'accept': '*/*', 'accept-encoding': 'deflate, gzip',
            'authorization': f'Bearer {token}',
            'content-type': 'application/x-www-form-urlencoded',
            'releaseversion': release_version,
            'user-agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
            'x-ga': 'v1 1',
            'x-unity-version': '2018.4.12f1',
        }
        r = await client.post(str(ping_url or PING_URL), headers=hdrs, content=payload, timeout=PING_TIMEOUT)
        return r.status_code == 200
    except Exception: return False

async def ping_worker(account_id, token, release_version, region="ID", ping_url=None):
    if not ENABLE_HTTP_PING: return
    _purl = str(ping_url or PING_URL)
    uid_str = str(account_id); ok_count = 0; fails = 0
    try:
        await asyncio.sleep(5.0 + random.uniform(0, 2.0))
        while True:
            ok = await send_ping(uid_str, token, release_version, _purl)
            if ok:
                ok_count += 1; fails = 0
                if DEBUG_TEAM_PACKETS and ok_count % 10 == 0: print_info(f"[PING] {uid_str} OK total={ok_count}")
            else:
                fails += 1
                if DEBUG_TEAM_PACKETS and fails <= 3: print_warning(f"[PING] {uid_str} fail #{fails}")
            await asyncio.sleep(max(5.0, PING_INTERVAL + random.uniform(-3.0, 3.0)))
    except asyncio.CancelledError: pass
    finally:
        if DEBUG_TEAM_PACKETS: print_info(f"[PING] Stopped {uid_str} OK={ok_count}")

# =========================== TCP STARTUP ===========================
async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region="ID", typ='OnLine'):
    if isinstance(key, str) and key:
        try: key = bytes.fromhex(key)
        except Exception: key = AES_KEY
    elif isinstance(key, dict) and "__bytes_hex__" in key:
        try: key = bytes.fromhex(key["__bytes_hex__"])
        except Exception: key = AES_KEY
    elif not isinstance(key, (bytes, bytearray)):
        key = AES_KEY

    if isinstance(iv, str) and iv:
        try: iv = bytes.fromhex(iv)
        except Exception: iv = AES_IV
    elif isinstance(iv, dict) and "__bytes_hex__" in iv:
        try: iv = bytes.fromhex(iv["__bytes_hex__"])
        except Exception: iv = AES_IV
    elif not isinstance(iv, (bytes, bytearray)):
        iv = AES_IV

    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = (await aes_encrypt(token.encode(), key, iv)).hex()
    enc_len = f"{len(enc)//2:08x}"
    reg = str(region).upper() if region else "BD"
    if typ == 'OnLine':
        pfx = '7219' if reg in ('ID', 'BD') else ('7214' if reg == 'IND' else '7215')
        return f"{pfx}{uid_hex}{ts_hex}00000000{enc_len}{enc}"
    pfx = '9219' if reg in ('ID', 'BD') else ('9214' if reg == 'IND' else '9215')
    return f"{pfx}{uid_hex}{ts_hex}{enc_len}{enc}"

async def send_keep_alive(region="BD"):
    try:
        reg = str(region).upper() if region else "BD"
        return bytes.fromhex("0219" if reg in ("ID", "BD") else ("0214" if reg == "IND" else "0215"))
    except Exception:
        return bytes.fromhex("0219")

# =========================== MATCH SEARCH PACKETS ===========================
BR_HEX = (
    "080112800a0a010110013a110a044944433110aa011a064555524f50453a100a044944433210311a064555524f5045"
    "40014a0801090a0b1219202758016291090a80013038384638324246303241393637363730323031303130303030"
    "30303030303030303031363030303130303135303030323232463937454545304630303030303034363736323531"
    "34303030303030303030303030303030303030303030303030303030303030303030303030306666303030303030"
    "3030636163666131366410241afb02735d5e571400024a775d45414d1a041b1c001f11010449715f4243481a001e"
    "1d071c1703004b1a4066785c524570735c51486775421b5c5a4c07504042685a63610816054e19025e7519600147"
    "7c015165406370195f5547404e4550640103020f1304064863754268676c755f65576e40467e5f0a417a4701026d"
    "675d6e73670b1108495a4c6a0b78470b740065645e525a057258425f584a447d4e6759440c11044e7c596d7f4b62"
    "5f7d04055a47505c4e1d6b5b4107447d7201057d7f0f14084e430457674f7e517d72015172415d027473577c4d61"
    "5f79535256780911030f4d5e027a797f614165067806505d53777750475e75064257076500460817014e741e7e50"
    "78487e7a7c465e7669767153497064605a7376677773550d160148037e18675966787f4c42607a645f577e7b44"
    "1b460776026b18685d0b110205490060020f70676175654674706671797f41067346677c4e06585e780f15074c57"
    "047b40517075415f6364027259674b5b0166407f7340600407770a22047a5d5c52300b3a0a167305067162727516"
    "134208312e3133302e3232480350015ae90403626253513635686e556f4e36416456324b796f566c636f47777648"
    "4f624e56526c4d727073504b4f43654177616848494176795556497273743752737149734a7a786b324752526837"
    "7a2f637664626d504f6a73552f79626d38547a4c69586d2f474351696d494b53486833447955726f39515152756c"
    "34545350626d6d624b7949565937545671577059455372323646572f59624578507338514f706d317372785455736c"
    "30796a434144444d4f34616a654b615753366361496c554b4963797a494e396d52516f715277687939797257476d"
    "337a644345337a6a61436f492f5a585233656f65365a42647a64677654636b6b665733356e4d4c6a6a56507256"
    "4b6433523172756174394e50514150724a5546627859696c4c5a3859707336654d5447666b6649793574666a526c"
    "314d4648706b51774c6373374439656378566c41636f374e664f6d2b30654756466c443474447870677138553359"
    "5973587645384842502f70666c767a737138316a32524f4d7857437556445442492f684735625462773166456e42"
    "49725162762b636144775147696f74554e316d4c4b77734379456f4766706746614251457645672b736a764c4c78"
    "704743334c304a5344532f74526169504354553344374e6249306547516651622f5a466f4c36455630775a324d6f"
    "583932414c572f5049752f56634663584e70596b356f7966326151416a536971486a2f363276354843644f525551"
    "303578754e6171795251625653704654303137655237675255636b4966366c6f447476342b514e4a4670766d7475"
    "7077707774396a5a5974437a4b56743657726d6e36785837706658456251555434684f3758a201050803108703a2"
    "01050804108103a20105080510c001a20105081d10cc01a2010408161078a20105080e10af01a201020815"
)

async def start_game_battle_royale(region, client_version, writer, key, iv):
    packet = bytes.fromhex(BR_HEX)
    try:
        proto = FYTFF_pb2.StartMatch(); proto.ParseFromString(packet)
        if hasattr(proto.main, 'region_list') and len(proto.main.region_list) > 0:
            proto.main.region_list[0].region = region
            if len(proto.main.region_list) > 1: proto.main.region_list[1].region = region
        if hasattr(proto.main, 'client_version'):
            proto.main.client_version.remote_version = client_version
        packet = proto.SerializeToString()
    except Exception: pass
    enc = (await aes_encrypt(packet, key, iv)).hex()
    plen = len(enc) // 2
    hl = hex(plen)[2:]
    hl = hl if len(hl) > 1 else "0" + hl
    reg = str(region).upper() if region else "BD"
    pfx = "031900" if reg in ("BD", "ID") else ("031400" if reg == "IND" else "031500")
    final = pfx + "0" * (6 - len(hl)) + hl + enc
    writer.write(bytes.fromhex(final)); await writer.drain()
    print_info(f"[BR] search sent ({plen}B) R={reg}")

# =========================== UDP HELPERS ===========================
async def has_ssan_zig(n):
    z = (n << 1) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while z >= 0x80: out.append((z & 0x7F) | 0x80); z >>= 7
    out.append(z); return bytes(out)

async def uleb_encode(n):
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)

async def zigzag_encode_signed(n):
    try: n = int(n)
    except Exception: n = 0
    zz = (n << 1) ^ (n >> 63)
    if zz < 0: zz = -zz
    out = bytearray()
    while True:
        b = zz & 0x7F; zz >>= 7
        if zz: b |= 0x80
        out.append(b)
        if not zz: break
    return bytes(out)

async def tea_enc(v0, v1, k0, k1, k2, k3):
    s = 0
    for _ in range(_ROUNDS):
        s = (s + _DELTA) & 0xFFFFFFFF
        v0 = (v0 + (((((v1<<4)&0xFFFFFFFF)+k0)&0xFFFFFFFF ^ ((v1+s)&0xFFFFFFFF) ^ (((v1>>5)+k1)&0xFFFFFFFF)))) & 0xFFFFFFFF
        v1 = (v1 + (((((v0<<4)&0xFFFFFFFF)+k2)&0xFFFFFFFF ^ ((v0+s)&0xFFFFFFFF) ^ (((v0>>5)+k3)&0xFFFFFFFF)))) & 0xFFFFFFFF
    return v0, v1

async def tea_dec(v0, v1, k0, k1, k2, k3):
    s = (_DELTA * _ROUNDS) & 0xFFFFFFFF
    for _ in range(_ROUNDS):
        v1 = (v1 - (((((v0<<4)&0xFFFFFFFF)+k2)&0xFFFFFFFF ^ ((v0+s)&0xFFFFFFFF) ^ (((v0>>5)+k3)&0xFFFFFFFF)))) & 0xFFFFFFFF
        v0 = (v0 - (((((v1<<4)&0xFFFFFFFF)+k0)&0xFFFFFFFF ^ ((v1+s)&0xFFFFFFFF) ^ (((v1>>5)+k1)&0xFFFFFFFF)))) & 0xFFFFFFFF
        s = (s - _DELTA) & 0xFFFFFFFF
    return v0, v1

async def tea_cbc_encrypt(padded, key_bytes):
    k0,k1,k2,k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0,4,8,12))
    out = bytearray(len(padded)); pc = bytearray(8); pi = bytearray(8)
    for i in range(0, len(padded), 8):
        x = bytearray(8)
        for j in range(8): x[j] = padded[i+j] ^ pc[j]
        e0,e1 = await tea_enc(struct.unpack_from("<I", x, 0)[0],
                              struct.unpack_from("<I", x, 4)[0], k0,k1,k2,k3)
        enc = bytearray(8)
        struct.pack_into("<I", enc, 0, e0); struct.pack_into("<I", enc, 4, e1)
        for j in range(8): out[i+j] = enc[j] ^ pi[j]
        pc[:] = out[i:i+8]; pi[:] = x
    return bytes(out)

async def tea_cbc_decrypt(body, key_bytes):
    k0,k1,k2,k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0,4,8,12))
    out = bytearray(len(body)); pi = bytearray(8); pc = bytearray(8)
    x = bytearray(8); dec = bytearray(8)
    for i in range(0, len(body), 8):
        for j in range(8): x[j] = body[i+j] ^ pi[j]
        d0,d1 = await tea_dec(struct.unpack_from("<I", x, 0)[0],
                              struct.unpack_from("<I", x, 4)[0], k0,k1,k2,k3)
        struct.pack_into("<I", dec, 0, d0); struct.pack_into("<I", dec, 4, d1)
        for j in range(8): out[i+j] = dec[j] ^ pc[j]
        pc[:] = body[i:i+8]; pi[:] = dec
    return bytes(out)

async def build_padded(content):
    pad_len = (8 - (len(content) + 10) % 8) % 8
    return bytes([pad_len, 0, 0]) + b"\x00" * pad_len + content + b"\x00" * 7

async def encode_header(layout, so, cmd, oid, flags, length, k, v80):
    out = bytearray()
    for code in layout:
        val = {0:so, 1:cmd, 2:oid, 3:flags, 4:length}[code]
        if _FIELD_SIZES[code] == 1: out.append((val & 0xFF) ^ k)
        else:
            v = ((val & 0xFFFF) ^ v80) & 0xFFFF
            out.append(v & 0xFF); out.append((v >> 8) & 0xFF)
    return bytes(out)

async def crc7_buff(crc, buf):
    c = crc & 0x7F
    for b in buf: c = CRC7_TABLE[((2*(c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F

async def sv_frame(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]; v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0]) + await encode_header(layout, so, cmd, oid, flags, len(body), k, v80)
    pkt = bytearray(hdr + body)
    pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
    return bytes(pkt)

async def build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]; v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0])
    for code in layout:
        val = {0:so, 1:cmd, 2:oid, 3:flags, 4:len(body)}[code]
        if _FIELD_SIZES[code] == 1: hdr.append((val & 0xFF) ^ k)
        else:
            v = ((val & 0xFFFF) ^ v80) & 0xFFFF
            hdr.append(v & 0xFF); hdr.append((v >> 8) & 0xFF)
    pkt = bytearray(hdr + body)
    pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
    return bytes(pkt)

async def layouts_from_mask(mask):
    ru = [int(c) for c in str(mask).strip()]
    nr = [c for c in ru if c != 2]
    return ru, nr

async def build_hello_packet(text, key, layout):
    data = text.encode("utf-8")
    if len(data) > 25: raise ValueError("too long")
    content = b"\x10\x00\x00\x00" + data + b"\x00" * (29 - 4 - len(data))
    k = key[0] if key else 10
    v80 = ((k << 8) | k) & 0xFFFF
    layout = [int(c) for c in str(layout).strip()] if isinstance(layout, str) else list(layout)
    padded = await build_padded(content)
    enc_body = await tea_cbc_encrypt(padded, key)
    hdr = await encode_header(layout, 1, 1, 0, 1, len(enc_body), k, v80)
    pkt = bytearray([0x63, 0x00]) + hdr + enc_body
    pkt[1] = await crc7_buff(0, pkt[2:]) & 0x7F
    return bytes(pkt).hex()

async def classify(frame):
    cmd = frame["cmd"]
    name = MESSAGE_ID_TO_NAME.get(cmd, f"UNKNOWN_{cmd}")
    if name == "UDP_HELLO": return "HELLO"
    if name == "UDP_ACK": return "ACK"
    if name == "UDP_PING": return "PING"
    if name == "RUDP_JOIN_MATCH": return "JOIN_MATCH"
    if name.startswith("RUDP_"): return name
    if name.startswith("UDP_"): return name
    return "DATA"

async def reply_for(frame, key, mask, ack_key=0x68, ping_key=0x6D, hello_key=0x5B, ack_style="short"):
    _, nr = await layouts_from_mask(mask)
    typ = await classify(frame)
    if typ == "HELLO":
        if ack_style == "echo":
            content = frame["content"] if frame["content"] else b"\x10\x00\x00\x00"
            return typ, await build_packet(hello_key, nr, 1, 1, None, 1, content, key)
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, b"\x01\x00", key)
    if typ == "ACK":
        content = frame["content"] if frame["content"] else b"\x01\x00"
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, content, key)
    if typ == "PING":
        c = frame["content"]
        counter = c[:4] if len(c) >= 4 else c
        return typ, await build_packet(ping_key, nr, 0, 3, None, 0, counter + b"\x00\x00\x00", key, encrypted=False)
    if typ == "JOIN_MATCH":
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, b"\x02\x00", key)
    return typ, None

_PROC_T0 = time.monotonic()

async def keepalive_ping(sock, ip, port, key_bytes, mask, stop_event):
    nr = (await layouts_from_mask(mask))[1]
    ping_keys = [0x66, 0x6D, 0x69, 0x6C, 0x6B, 0x6E, 0x6F, 0x70]
    loop = asyncio.get_event_loop(); i = 0
    while not stop_event.is_set():
        pk = ping_keys[i % len(ping_keys)]
        counter = (int((time.monotonic() - _PROC_T0) * 1000) + 120000) & 0xFFFFFFFF
        pkt = await build_packet(pk, nr, 0, 3, None, 0, struct.pack("<I", counter) + b"\x00\x00",
                                 key_bytes, encrypted=False)
        try: await loop.sock_sendto(sock, pkt, (ip, port))
        except Exception: pass
        i += 1
        try: await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(3.0, 0.4))
        except asyncio.TimeoutError: pass

async def try_header(buf, layout, k, v80):
    off = 2; out = {}
    for code in layout:
        size = _FIELD_SIZES[code]
        if off + size > len(buf): return None
        out[_FIELD_NAMES[code]] = ((buf[off] ^ k) if size == 1
                                    else ((buf[off] | (buf[off+1] << 8)) ^ v80) & 0xFFFF)
        off += size
    out["headerLen"] = off
    return out

async def oicq_unpad(padded):
    if not padded or len(padded) < 8: return None
    if not all(padded[-1-i] == 0 for i in range(7)): return None
    pad_len = padded[0] & 0x07
    s = 3 + pad_len; e = len(padded) - 7
    return padded[s:e] if s < e else b""

async def decode_packet(packet, key, mask=None):
    data = bytes(packet) if isinstance(packet, bytes) else bytes.fromhex(packet)
    if len(data) < 8: return None
    k = key[0]; v80 = ((k << 8) | k) & 0xFFFF
    crc_ok = (data[1] & 0x7F) == await crc7_buff(0, data[2:])
    candidates = []
    if mask:
        ru, nr = await layouts_from_mask(mask)
        layouts = [("RUDP", ru), ("nonRUDP", nr)]
    else:
        layouts = [("RUDP", list(p)) for p in itertools.permutations([0,1,2,3,4])]
        layouts += [("nonRUDP", list(p)) for p in itertools.permutations([0,1,3,4])]
    for kind, layout in layouts:
        f = await try_header(data, layout, k, v80)
        if not f: continue
        if f["flags"] > 7 or f["sendOption"] > 7: continue
        if f["flags"] & 4:
            if f["headerLen"] + 3 > len(data): continue
            ack_ext = 3 + (data[f["headerLen"] + 2] ^ k)
        else:
            ack_ext = 0
        hdr_len = f["headerLen"] + ack_ext
        if hdr_len + f["length"] != len(data): continue
        body = data[hdr_len:hdr_len+f["length"]]
        content = None
        if f["flags"] & 1:
            if len(body) < 8 or len(body) % 8 != 0: continue
            padded = await tea_cbc_decrypt(body, key)
            content = await oicq_unpad(padded)
            if content is None: continue
        else: content = body
        score = (1 if crc_ok else 0) + (1 if content is not None else 0)
        candidates.append({"kind":kind, "layout":layout, "headerLen":hdr_len,
            "msgKey":data[0], "cmd":f["cmd"], "flags":f["flags"],
            "sendOption":f["sendOption"], "orderId":f.get("orderId"),
            "length":f["length"], "content":content, "crcOk":crc_ok,
            "score":score, "total":len(data)})
    if not candidates: return None
    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates[0]

async def build_match_startup_packets(token, udp_key, match_code, account_id, block_val,
                                      server_ip="", region="ID", client_version="1.132.21",
                                      client_version_code="2019121229", access_token="",
                                      mode_id=BR_MODE_ID, map_id=BR_MAP_ID,
                                      client_launch_ticks=None):
    token = token.strip()
    udp_key = bytes.fromhex(udp_key)
    match_code = [int(ch) for ch in str(match_code).strip()]
    thunder_jwt = token[:660] if len(token) > 660 else token
    sharma_jwt = token[660:] if len(token) > 660 else ""
    eth = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    esh = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt
    garena420 = await has_ssan_zig(len(eth)) + eth
    reg = str(region).upper() if region else "ID"
    if client_launch_ticks is None:
        client_launch_ticks = int((time.time() - random.uniform(25.0, 90.0)) * 10_000_000) + 621355968000000000
    csoversea_block = (
        bytes.fromhex(
            "ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d"
            "3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e"
            "3137302e3233303b33352e3138352e3138332e35370000000000000100000000000000000000000001"
            "00000000000100000000030200"
        )
        + await has_ssan_zig(int(client_launch_ticks))
        + b"\x02\x00"
    )
    mid = bytes.fromhex('0000000001010101030101') + await has_ssan_zig(len(reg)) + reg.encode()
    mid += bytes.fromhex('0001030001000004')
    mid += await has_ssan_zig(len(client_version)) + client_version.encode()
    mid += await has_ssan_zig(len(client_version_code)) + client_version_code.encode()
    mid += csoversea_block
    clean_ip = server_ip.split(':')[0] if server_ip else "0.0.0.0"
    mid += await has_ssan_zig(len(clean_ip)) + clean_ip.encode()
    if access_token:
        clean_acc = access_token.strip()
        mid += await has_ssan_zig(len(clean_acc)) + clean_acc.encode()
    mid += await has_ssan_zig(len(esh)) + esh
    tg = (await uleb_encode(int(account_id)) + await uleb_encode(int(block_val)) +
          await uleb_encode(1) + await uleb_encode(int(mode_id)) +
          await uleb_encode(int(block_val)) + await uleb_encode(int(map_id)) + mid)
    process = await sv_frame(0x5E, match_code, 2, 447, 0, 1, garena420, udp_key)
    loading = await sv_frame(0x5A, match_code, 2, 448, 1, 1, tg, udp_key)
    return process.hex(), loading.hex()

# =========================== MOVEMENT 2001 ===========================
async def build_movement_packet_2001(key_bytes, msg_key, player_state, x, y, z,
                                     tick, counter, move_state, account_uid,
                                     room_code, phase="arena"):
    if phase == "game":
        TAIL = (b"\x00"*7 + b"\x93\xca\xd5\xf9\x0b" + b"\x8e\xfe\xfc\xf7\x0b"
                + b"\xf4\xe0\xfe\xf7\x03" + b"\x00\x00")
    else:
        TAIL = (b"\x00"*7 + b"\xbd\xb6\xe1\xf3\x03" + b"\x00"
                + b"\xc4\xb6\xe1\xfb\x0b" + b"\x00\x00")
    body = bytearray()
    body += await uleb_encode(int(account_uid))
    body += await uleb_encode(int(player_state))
    body += await zigzag_encode_signed(int(x))
    body += await zigzag_encode_signed(int(y))
    body += await zigzag_encode_signed(int(z))
    body += b"\x00"
    body += await uleb_encode(int(move_state))
    body += TAIL
    body += await uleb_encode(int(tick))
    body += b"\x00\x00\x00"
    body += await uleb_encode(int(counter))
    body = bytes(body)
    k = key_bytes[0]; v80 = ((k << 8) | k) & 0xFFFF
    h = bytearray()
    h.append(msg_key & 0xFF); h.append(0x00); h.append(0x00 ^ k)
    h += ((2001 ^ v80) & 0xFFFF).to_bytes(2, "little")
    h += ((len(body) ^ v80) & 0xFFFF).to_bytes(2, "little")
    h.append(0x00 ^ k)
    h[1] = (await crc7_buff(0, bytes(h[2:]) + body)) & 0x7F
    return bytes(h) + body

class MovementTracker:
    PLAYER_STATE = {"idle":0, "walk":1, "run":2, "sprint":3, "jump":4, "crouch":5, "prone":6}
    def __init__(self, pattern="circle", radius=180):
        self.pattern = pattern; self.radius = int(radius)
        self.tick = 0; self.counter = 0
        self.angle = random.uniform(0, 6.2832)
        self.speed_multiplier = 1.0; self.dir_flip = 1
        self._next_speed_roll = time.time()
        self.state = "walk"; self.state_start = time.time()
        self.state_duration = random.uniform(2.0, 4.0)
        self._roll_new_speed()
    def _roll_new_speed(self):
        try:
            lo, hi = float(MOVEMENT_SPEED_MIN), float(MOVEMENT_SPEED_MAX)
            if hi < lo: lo, hi = hi, lo
            self.speed_multiplier = round(random.uniform(lo, hi), 2)
        except Exception: self.speed_multiplier = 1.0
        self._next_speed_roll = time.time() + MOVEMENT_UPDATE_SPEED_EVERY
    def _pick_next_state(self):
        r = random.random()
        ci = MOVEMENT_STATE_IDLE_CHANCE
        cw = ci + MOVEMENT_STATE_WALK_CHANCE
        cr = cw + MOVEMENT_STATE_RUN_CHANCE
        cs = cr + MOVEMENT_STATE_SPRINT_CHANCE
        cj = cs + MOVEMENT_STATE_JUMP_CHANCE
        cc = cj + MOVEMENT_STATE_CROUCH_CHANCE
        if r < ci: return "idle", random.uniform(0.6, 1.6)
        elif r < cw: return "walk", random.uniform(1.6, 3.0)
        elif r < cr: return "run", random.uniform(2.0, 4.0)
        elif r < cs: return "sprint", random.uniform(1.2, 2.5)
        elif r < cj: return "jump", random.uniform(0.35, 0.65)
        elif r < cc: return "crouch", random.uniform(1.2, 2.5)
        else: return "prone", random.uniform(1.5, 3.5)
    def _generate_movement(self):
        p = (self.pattern or "circle").lower()
        x = y = z = 0; ms = 0
        if p == "circle":
            self.angle += 0.35 * self.dir_flip
            if self.angle > 6.2832: self.angle -= 6.2832
            elif self.angle < 0: self.angle += 6.2832
            x = int(self.radius * random.uniform(0.9, 1.1) * (1.0 if self.angle % 3.14 < 1.57 else -1.0))
            y = int(self.radius * random.uniform(0.4, 0.6))
            z = int(self.radius * random.uniform(0.9, 1.1) * (1.0 if self.angle % 6.28 < 3.14 else -1.0))
            ms = 0x0F
        else:
            x = random.randint(-self.radius, self.radius)
            y = random.randint(-40, 40)
            z = random.randint(-self.radius, self.radius)
            ms = random.choice([0x01, 0x02, 0x04, 0x08, 0x0F])
        return x, y, z, ms
    def next(self):
        now = time.time()
        if now >= self._next_speed_roll: self._roll_new_speed()
        if now - self.state_start > self.state_duration:
            old = self.state
            self.state, self.state_duration = self._pick_next_state()
            self.state_start = now
            if old != self.state:
                print_info(f"[MOVE] {old} -> {self.state} ({self.state_duration:.2f}s)")
        self.tick = (self.tick + 1) & 0xFFFFFFFF
        self.counter = (self.counter + 1) & 0xFFFFFFFF
        ps = self.PLAYER_STATE.get(self.state, 1)
        if self.state in ("idle", "crouch", "prone"): x = y = z = 0; move_state = 0
        else: x, y, z, move_state = self._generate_movement()
        return ps, x, y, z, move_state, self.tick, self.counter, self.speed_multiplier, self.state

async def movement_worker(sock, ip, port, udp_key_bytes, match_code, account_id, stop_event, match_index):
    loop = asyncio.get_event_loop(); addr = (ip, port)
    tracker = MovementTracker(pattern=MOVEMENT_PATTERN, radius=MOVEMENT_RADIUS)
    sent = 0
    try:
        await asyncio.sleep(bypass_jitter(3.0, 0.5))
        while not stop_event.is_set():
            try:
                ps, x, y, z, ms, tick, cnt, sm, st = tracker.next()
                pkt = await build_movement_packet_2001(udp_key_bytes, 0x6B, ps, x, y, z, tick, cnt, ms,
                                                       account_id, match_code, phase="arena")
                await loop.sock_sendto(sock, pkt, addr); sent += 1
                if sent % 30 == 0: print_info(f"[MOVE] #{match_index} sent={sent} {st}({ps}) rate={sm}x")
                base = MOVEMENT_TICK_MS / 1000.0
                try: smx = max(0.7, min(float(sm), 1.6))
                except Exception: smx = 1.0
                wait = max(0.10, min(base / smx, 0.40))
                wait = bypass_packet_jitter(wait, 0.20)
                try: await asyncio.wait_for(stop_event.wait(), timeout=wait); break
                except asyncio.TimeoutError: pass
            except asyncio.CancelledError: break
            except Exception: await asyncio.sleep(0.5)
    except asyncio.CancelledError: pass
    finally: print_info(f"[MOVE] #{match_index} stopped sent={sent}")

async def anti_afk_worker(tricks: MatchTricks, stop_event, match_index):
    fires = 0
    try:
        await asyncio.sleep(bypass_jitter(6.0, 0.8))
        while not stop_event.is_set():
            try:
                if tricks.fire_at_best_target(strategy="nearest", weapon_id=101):
                    fires += 1
                w = random.uniform(ANTI_AFK_MIN_INTERVAL, ANTI_AFK_MAX_INTERVAL)
                w = bypass_packet_jitter(w, 0.25)
                try: await asyncio.wait_for(stop_event.wait(), timeout=w); break
                except asyncio.TimeoutError: pass
            except asyncio.CancelledError: break
            except Exception: await asyncio.sleep(1.0)
    except asyncio.CancelledError: pass
    finally:
        if DEBUG_TEAM_PACKETS and fires > 0: print_info(f"[AFK] #{match_index} Fires={fires}")


# ==================== GLORY MOVEMENT SYSTEM (MoveState + auto_move_loop) ====================
# ==================== MOVEMENT PRIMITIVES ====================
def read_varint(data: bytes, offset: int) -> Tuple[int, int]:
    r, s = 0, 0
    while True:
        if offset >= len(data):
            raise IndexError("offset out of bounds")
        b = data[offset]
        offset += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return r, offset

MSG_PLAYER_STATE_SYNC = next(
    (mid for mid, name in MESSAGE_ID_TO_NAME.items() if name == "UDP_PLAYER_STATE_SYNC"),
    2001,
)

async def zigzag_encode(n):
    z = ((n << 1) ^ (n >> 63)) & 0xFFFFFFFFFFFFFFFF
    return await uleb_encode(z)

def zigzag_decode(n):
    return (n >> 1) ^ -(n & 1)

def read_varints(buf):
    out = []
    off = 0
    while off < len(buf):
        v, off = read_varint(buf, off)
        out.append(v)
    return out

def float_to_u32(f):
    return struct.unpack("<I", struct.pack("<f", float(f) + 0.0))[0]

# ==================== AUTO MOVE & PHASE 2000/2001 (REAL CAPTURE SYNC) ====================
AUTO_MOVE_SPAWN_TIMEOUT = 15.0
AUTO_MOVE_TICK_INTERVAL = 0.16
AUTO_MOVE_DEFAULT_RTT = 45
AUTO_MOVE_MSG_KEYS = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109]
AUTO_MOVE_RUN_SPEED = 450.0
AUTO_MOVE_TURN_PER_TICK = 18.0
AUTO_MOVE_RADIUS = 2500.0
ENABLE_LEGACY_ANTI_AFK_FIRE = True

class MoveState:
    def __init__(self):
        self.session_start = time.time()
        self.slot = None
        self.server_pos = None
        self.server_physx_state = None
        self.server_vel_y = 0
        self.server_update_seq = 0
        self.pending_ack = None
        self.rtt_ms = None
        self.ping_sent = {}
        self.cmd_counts = collections.Counter()
        self.undecoded = 0
        self.last_2001_head = None
        self.owner_uid = None

    def diagnostics(self):
        top = ", ".join(f"{c}x{n}" for c, n in self.cmd_counts.most_common(10)) or "none"
        return (f"cmds[{top}] | undecoded {self.undecoded} | "
                f"2001 seq {self.server_update_seq} | slot {self.slot}")

    def on_server_frame(self, frame):
        self.cmd_counts[frame["cmd"]] += 1
        if frame.get("kind") == "RUDP" and frame.get("orderId") is not None:
            oid = frame["orderId"]
            if self.pending_ack is None or ((oid - self.pending_ack) & 0xFFFF) < 0x8000:
                self.pending_ack = oid
        if frame["cmd"] == MSG_PLAYER_STATE_SYNC:
            self._on_own_state(frame["content"] or b"")
        elif frame["cmd"] == 3:
            c = frame["content"] or b""
            if len(c) >= 4:
                sent = self.ping_sent.pop(struct.unpack_from("<I", c, 0)[0], None)
                if sent is not None:
                    self.rtt_ms = int((time.time() - sent) * 1000)

    def _on_own_state(self, content):
        try:
            v = read_varints(content)
        except Exception:
            self.last_2001_head = f"unparseable {content[:12].hex()}"
            return
        self.last_2001_head = v[:4]
        if len(v) < 16 or v[0] != 0 or v[1] != 2:
            return
        self.slot = v[2]
        self.server_pos = (zigzag_decode(v[3]), zigzag_decode(v[4]), zigzag_decode(v[5]))
        self.server_vel_y = zigzag_decode(v[12])
        self.server_physx_state = v[14]
        self.server_update_seq += 1

async def build_player_state_sync_2001(key_bytes, mask, msg_key, slot, pos, stick, move_input, vel,
                                     physx_state, physx_pose, facing, net_tick, counter_ms,
                                     ack_order=None):
    body = bytearray()
    body += await uleb_encode((5 << 24) | int(slot))
    for value in (*pos, *stick, *move_input, *vel):
        body += await zigzag_encode(int(round(value)))
    body += await uleb_encode(int(physx_state))
    body += await uleb_encode(int(physx_pose))
    for f in facing:
        body += await uleb_encode(float_to_u32(f))
    body += b"\x00\x00"
    body += await uleb_encode(int(net_tick))
    body += b"\x00\x00\x00"
    body += await uleb_encode(int(counter_ms))
    body = bytes(body)

    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    flags = 4 if ack_order is not None else 0
    nr = (await layouts_from_mask(mask))[1]
    hdr = bytearray([msg_key & 0xFF, 0])
    hdr += await encode_header(nr, 0, MSG_PLAYER_STATE_SYNC, None, flags, len(body), k, v80)
    if ack_order is not None:
        a = ((int(ack_order) & 0xFFFF) ^ v80) & 0xFFFF
        hdr += bytes([a & 0xFF, a >> 8, k])
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)

async def phase_tick_2000_worker(sock, ip, port, key_bytes, mask, state, stop_event):
    loop = asyncio.get_running_loop()
    nr = (await layouts_from_mask(mask))[1]
    tick_val = 60
    prev_physx = None
    try:
        while not stop_event.is_set():
            if state.slot is not None:
                cur_px = state.server_physx_state
                if prev_physx is not None and prev_physx != cur_px and cur_px in (3, 4):
                    tick_val = 60
                prev_physx = cur_px
                tick_val += 60
                body = await uleb_encode(tick_val)
                ack_ord = None
                if state.pending_ack is not None:
                    ack_ord, state.pending_ack = state.pending_ack, None
                flags = 4 if ack_ord is not None else 0
                k = key_bytes[0]
                v80 = ((k << 8) | k) & 0xFFFF
                hdr = bytearray([random.choice(AUTO_MOVE_MSG_KEYS) & 0xFF, 0])
                hdr += await encode_header(nr, 0, 2000, None, flags, len(body), k, v80)
                if ack_ord is not None:
                    a = ((int(ack_ord) & 0xFFFF) ^ v80) & 0xFFFF
                    hdr += bytes([a & 0xFF, a >> 8, k])
                pkt = bytearray(hdr + body)
                pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
                try:
                    await loop.sock_sendto(sock, bytes(pkt), (ip, port))
                except Exception:
                    pass
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(1.85, 0.15))
                return
            except asyncio.TimeoutError:
                pass
    except asyncio.CancelledError:
        pass

async def auto_move_loop(sock, ip, port, key_bytes, mask, state, stop_event, label=""):
    loop = asyncio.get_running_loop()

    async def wait(seconds):
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=seconds)
            return True
        except asyncio.TimeoutError:
            return False

    next_report = time.time() + AUTO_MOVE_SPAWN_TIMEOUT
    while state.slot is None or state.server_pos is None:
        if time.time() > next_report and DEBUG_TEAM_PACKETS:
            print_warning(f"[MOVE]{label} waiting own-state: {state.diagnostics()}")
            next_report = time.time() + AUTO_MOVE_SPAWN_TIMEOUT
        if await wait(0.15):
            return

    pos = list(state.server_pos)
    seen_seq = state.server_update_seq
    heading = random.uniform(-math.pi, math.pi)
    anchor = list(pos)
    target = None
    target_set_at = 0.0
    last_send = time.time()

    while not stop_event.is_set():
        now = time.time()
        dt_ms = max(10.0, (now - last_send) * 1000.0)
        last_send = now

        if state.server_update_seq != seen_seq and state.server_pos:
            seen_seq = state.server_update_seq
            sx, sy, sz = state.server_pos
            if (state.server_physx_state or 0) != 0 or math.hypot(sx - pos[0], sz - pos[2]) > 800.0 or abs(sy - pos[1]) > 300.0:
                pos = [sx, sy, sz]
                if (state.server_physx_state or 0) == 0:
                    anchor = list(pos)

        px_state = int(state.server_physx_state or 0)
        ux, uz = math.sin(heading), math.cos(heading)
        stick = (round(ux * 100), 0.0, round(uz * 100))

        if px_state != 0:
            # In plane / freefall / parachute: mirror server trajectory cleanly with slight natural drift
            move_input = (-71, 71) if px_state in (2, 4) else (0, 0)
            vel = (0, int(state.server_vel_y or 0), 0)
            pose = 5 if px_state == 4 else 0
            heading += random.uniform(-0.08, 0.08)
        else:
            if target is None or (now - target_set_at) > 8.0:
                ang = random.uniform(-math.pi, math.pi)
                dist = random.uniform(400.0, AUTO_MOVE_RADIUS)
                target = (anchor[0] + math.sin(ang) * dist, pos[1], anchor[2] + math.cos(ang) * dist)
                target_set_at = now
            dx = target[0] - pos[0]
            dz = target[2] - pos[2]
            if math.hypot(dx, dz) < 120.0:
                target = None
                move_input = (0, 0)
                vel = (0, 0, 0)
                pose = 0
            else:
                want = math.atan2(dx, dz)
                diff = (want - heading + math.pi) % (2 * math.pi) - math.pi
                max_turn = math.radians(AUTO_MOVE_TURN_PER_TICK)
                heading += max(-max_turn, min(max_turn, diff))
                ux, uz = math.sin(heading), math.cos(heading)
                stick = (ux * 100, 0.0, uz * 100)
                move_input = (stick[0], stick[2])
                speed = AUTO_MOVE_RUN_SPEED * random.uniform(0.85, 1.05)
                step = speed * dt_ms / 100.0
                vel = (ux * speed, 0, uz * speed)
                pose = 2
                pos[0] += ux * step
                pos[2] += uz * step

        facing = (math.sin(heading), 0.0, math.cos(heading))
        rtt = state.rtt_ms if state.rtt_ms is not None else AUTO_MOVE_DEFAULT_RTT
        ack = None
        if state.pending_ack is not None:
            ack, state.pending_ack = state.pending_ack, None
        try:
            pkt = await build_player_state_sync_2001(
                key_bytes, mask, random.choice(AUTO_MOVE_MSG_KEYS), state.slot,
                pos, stick, move_input, vel, px_state, pose, facing,
                max(10, min(1000, rtt)),
                int((now - state.session_start) * 1000),
                ack_order=ack)
            await loop.sock_sendto(sock, pkt, (ip, port))
        except Exception as e:
            if DEBUG_TEAM_PACKETS:
                print_warning(f"[MOVE]{label} send err: {e}")

        if await wait(bypass_packet_jitter(AUTO_MOVE_TICK_INTERVAL, 0.2)):
            return

# =========================== PLAY GAME ===========================
async def play_game(server_ip_port, thunder, sharma, udp_key, match_code,
                    account_id, player_region, client_version, key, iv,
                    match_index, on_match_complete=None, bot_uid=None):
    t0 = time.time()
    ping_task = anti_task = move_task = tick_task = None
    sock = None
    ping_stop = asyncio.Event(); anti_stop = asyncio.Event(); move_stop = asyncio.Event()
    uid_str = str(account_id)
    stat_uid = str(bot_uid or account_id)
    move_state = MoveState()
    move_state.owner_uid = uid_str
    completed = False
    try:
        ip, port = server_ip_port.split(":"); port = int(port)
        rip = await resolve_host_cloudflare(ip)
        loop = asyncio.get_event_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: sock.bind(('0.0.0.0', 0))
        except Exception: pass
        optimize_udp_socket(sock); sock.setblocking(False)
        udp_key_bytes = bytes.fromhex(udp_key)
        async def _send_rudp_async(cmd: int, payload: bytes):
            try:
                ru, nr = await layouts_from_mask(match_code)
                if cmd == CMD_GIN_CHECK_INFO:
                    pkt = await build_packet(MSG_KEY_GIN_CHECK, ru, 1, cmd, 0, 1, payload, udp_key_bytes, encrypted=True)
                else:
                    pkt = await build_packet(0x68, nr, 0, cmd, None, 0, payload, udp_key_bytes, encrypted=False)
                await loop.sock_sendto(sock, pkt, (rip, port))
            except Exception as e:
                if DEBUG_TEAM_PACKETS:
                    print_warning(f"[TRICKS #{match_index}] cmd={cmd} err: {e}")

        def _send_rudp_sync(cmd: int, payload: bytes):
            loop.create_task(_send_rudp_async(cmd, payload))

        tricks = MatchTricks(
            send_rudp_fn=_send_rudp_sync,
            self_account_id=int(account_id) if str(account_id).isdigit() else 0,
            self_team_id=0,
            fire_cmd=CMD_FIRE,
        )
        await asyncio.sleep(bypass_hello_delay())
        hello_tag = f"{account_id}_{random.randint(1000, 9999)}"
        hello = await build_hello_packet(hello_tag, udp_key_bytes, match_code)
        await loop.sock_sendto(sock, bytes.fromhex(hello), (rip, port))
        ack_state = "waiting_for_hello_reply"
        thunder_sent = False; join_match_rcv = False; local_closed = False
        send_lock = asyncio.Lock(); anti_started = False
        ping_task = asyncio.create_task(keepalive_ping(sock, rip, port, udp_key_bytes, match_code, ping_stop))
        last_activity = time.time()
        print_info(f"🚀 [MATCH #{match_index}] UDP Handshake -> {server_ip_port}")

        async def start_workers():
            nonlocal anti_task, move_task, tick_task, anti_started
            if anti_started: return
            anti_started = True
            tick_task = asyncio.create_task(phase_tick_2000_worker(
                sock, rip, port, udp_key_bytes, match_code, move_state, move_stop))
            move_task = asyncio.create_task(auto_move_loop(
                sock, rip, port, udp_key_bytes, match_code, move_state, move_stop, label=f" #{match_index}"))
            if ENABLE_LEGACY_ANTI_AFK_FIRE:
                anti_task = asyncio.create_task(anti_afk_worker(tricks, anti_stop, match_index))
                if DEBUG_TEAM_PACKETS: print_success(f"[AFK] Worker #{match_index}")

        async def send_startup():
            nonlocal ack_state, thunder_sent
            if thunder_sent: return
            async with send_lock:
                if thunder_sent: return
                try:
                    await loop.sock_sendto(sock, bytes.fromhex(thunder), (rip, port))
                    thunder_sent = True
                    await asyncio.sleep(bypass_jitter(0.1, 0.05))
                    _, nr = await layouts_from_mask(match_code)
                    ack = await build_packet(0x68, nr, 0, 2, None, 1, b"\x01\x00", udp_key_bytes)
                    await loop.sock_sendto(sock, ack, (rip, port))
                    await asyncio.sleep(bypass_jitter(0.2, 0.05))
                    await loop.sock_sendto(sock, bytes.fromhex(sharma), (rip, port))
                    ack_state = "thunder_sharma_sent"
                    print_success(f"[MATCH #{match_index}] Startup delivered")
                    await start_workers()
                    if tricks.send_gin_check():
                        print_info(f"[MATCH #{match_index}] GIN Check (CMD {CMD_GIN_CHECK_INFO}) sent")
                except Exception as e: print_error(f"[MATCH #{match_index}] startup: {e}")

        while not local_closed:
            if time.time() - t0 > MAX_MATCH_DURATION: break
            if bot_state.is_paused(stat_uid): break
            try:
                resp, saddr = await asyncio.wait_for(loop.sock_recvfrom(sock, 65535), timeout=1.5)
                if resp:
                    last_activity = time.time()
                    frame = await decode_packet(resp, udp_key_bytes, match_code)
                    if frame:
                        try:
                            move_state.on_server_frame(frame)
                            if move_state.server_pos and str(account_id).isdigit():
                                sx, sy, sz = move_state.server_pos
                                tricks.update_player(int(account_id), x=sx, y=sy, z=sz)
                        except Exception: pass
                        pt = await classify(frame)
                        if frame['cmd'] in (CMD_MATCH_END, CMD_DEAD):
                            print_success(f"[MATCH #{match_index}] END cmd={frame['cmd']}")
                            try: await add_glory(1, uid=stat_uid)
                            except Exception: pass
                            completed = True; local_closed = True; continue
                        if frame['cmd'] == 101:
                            try:
                                _, nr = await layouts_from_mask(match_code)
                                a = await build_packet(0x68, nr, 0, 2, None, 1, b"\x01\x00", udp_key_bytes)
                                await loop.sock_sendto(sock, a, saddr)
                            except Exception: pass
                            continue
                        if pt in ["ACK", "PING", "HELLO", "JOIN_MATCH"]:
                            if pt == "HELLO" and ack_state == "waiting_for_hello_reply":
                                _, r = await reply_for(frame, udp_key_bytes, match_code, ack_style="short")
                                if r: await loop.sock_sendto(sock, r, saddr)
                                ack_state = "ack_sent_waiting"
                            elif pt == "ACK":
                                if ack_state == "waiting_for_hello_reply":
                                    _, r = await reply_for(frame, udp_key_bytes, match_code)
                                    if r: await loop.sock_sendto(sock, r, saddr)
                                    ack_state = "ready_to_send_thunder"
                                elif ack_state == "ack_sent_waiting":
                                    ack_state = "ready_to_send_thunder"
                                else:
                                    _, r = await reply_for(frame, udp_key_bytes, match_code)
                                    if r: await loop.sock_sendto(sock, r, saddr)
                            elif pt == "PING":
                                _, r = await reply_for(frame, udp_key_bytes, match_code)
                                if r: await loop.sock_sendto(sock, r, saddr)
                            elif pt == "JOIN_MATCH" and not join_match_rcv:
                                _, r = await reply_for(frame, udp_key_bytes, match_code)
                                if r: await loop.sock_sendto(sock, r, saddr); join_match_rcv = True
            except asyncio.TimeoutError:
                if ack_state == "ready_to_send_thunder" and not thunder_sent:
                    await send_startup()
                elif ack_state == "waiting_for_hello_reply":
                    if (time.time() - last_activity) > 5.0:
                        try:
                            hp = await build_hello_packet(hello_tag, udp_key_bytes, match_code)
                            await loop.sock_sendto(sock, bytes.fromhex(hp), (rip, port))
                        except Exception: pass
                        last_activity = time.time()
                    if (time.time() - t0) > 25.0:
                        print_warning(f"[MATCH #{match_index}] Handshake timeout"); break
                elif ack_state == "thunder_sharma_sent":
                    if (time.time() - last_activity) > MATCH_IDLE_TIMEOUT:
                        print_success(f"[MATCH #{match_index}] Finished naturally (UDP idle)")
                        try: await add_glory(1, uid=stat_uid)
                        except Exception: pass
                        completed = True; break
                continue
            except BlockingIOError: await asyncio.sleep(0.05)
            except OSError: await asyncio.sleep(0.5); continue
            except Exception: await asyncio.sleep(0.5); continue
            if ack_state == "ready_to_send_thunder" and not thunder_sent:
                await start_startup_safe(send_startup)
        return f"match #{match_index} finished"
    except Exception as e:
        print_error(f"[MATCH #{match_index}] {e}"); return f"match #{match_index} error"
    finally:
        if completed:
            try: bot_state.increment_match(stat_uid)
            except Exception: pass
            if on_match_complete:
                try: asyncio.create_task(on_match_complete())
                except Exception: pass
        anti_stop.set(); move_stop.set()
        for t in (anti_task, move_task, tick_task):
            if t:
                try: await asyncio.wait_for(t, timeout=2.0)
                except Exception:
                    t.cancel()
                    try: await t
                    except Exception: pass
        ping_stop.set()
        if ping_task:
            ping_task.cancel()
            try: await ping_task
            except asyncio.CancelledError: pass
        if sock:
            try: sock.close()
            except Exception: pass
        rem = await _dec_match(stat_uid)
        total = await _get_total_match_count()
        _cap_txt = f"{rem}/{MAX_CONCURRENT_MATCHES}" if MAX_CONCURRENT_MATCHES > 0 else f"{rem} live"
        if completed:
            print_success(f"✅ [MATCH #{match_index}] Complete | UID: {stat_uid} | Active: {_cap_txt} · Next slot ready")
        else:
            print_success(f"🏁 [MATCH #{match_index}] Match Closed | Active: {_cap_txt} | Total Live: {total}")
        try: bot_state.update_status(stat_uid, "IN_MATCH" if rem > 0 else "ONLINE", rem)
        except Exception: pass

async def start_startup_safe(fn):
    try: await fn()
    except Exception: pass

# =========================== CLAN JOIN (dedup) ===========================
def _get_region_from_jwt(jwt_token):
    try:
        p = jwt_token.split('.')[1]
        p += '=' * (-len(p) % 4)
        d = json.loads(base64.urlsafe_b64decode(p))
        return (d.get('lock_region') or d.get('noti_region') or 'ID').upper()
    except Exception:
        return "ID"

def _get_region_url(region):
    r = str(region).upper()
    if r == "IND": return "https://client.ind.freefiremobile.com"
    if r in ("BR", "US", "NA"): return "https://client.us.freefiremobile.com"
    return "https://clientbp.ppmainecoonghj.com"

def _create_clan_payload(clan_id):
    try:
        raw = encode_varint(0x08) + encode_varint(int(clan_id))   # field 1 varint - no pb2 needed
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None

async def join_clan(jwt_token, clan_id):
    try:
        region = _get_region_from_jwt(jwt_token)
        base_url = _get_region_url(region)
        payload = _create_clan_payload(clan_id)
        if not payload: return False, "payload build failed"
        hdrs = {
            "Expect": "100-continue",
            "Authorization": f"Bearer {jwt_token}",
            "X-Unity-Version": "2018.4.12f1", "X-GA": "v1 1",
            "ReleaseVersion": "OB55", "Content-Type": "application/octet-stream",
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Host": base_url.replace("https://", ""),
            "Connection": "Keep-Alive", "Accept-Encoding": "gzip",
        }
        r = await client.post(base_url.rstrip("/") + "/RequestJoinClan", headers=hdrs,
                              content=payload, timeout=15.0)
        print_info(f"[CLAN] Join status: {r.status_code} | Region: {region}")
        if r.status_code == 200:
            print_success(f"[CLAN] Join request sent for clan {clan_id}")
            return True, ""
        return False, r.text.strip()[:120]
    except Exception as e:
        print_error(f"[CLAN] Join error: {e}")
        return False, str(e)


# =========================== FRIEND REQUEST ===========================
async def _process_social_packet(raw_bytes, account_data, tag="MAIN"):
    try:
        hex_data = raw_bytes.hex()
        candidates = []
        if len(raw_bytes) >= 6:
            plen = raw_bytes[4]
            if 0 < plen <= (len(raw_bytes) - 5):
                try:
                    inner = bytes(raw_bytes[5:5 + plen])
                    d0 = decode_protobuf_dict_safe(inner) or _wrap_manual(inner)
                    if d0: candidates.append((5, d0))
                except Exception: pass
        for off in [5, 6, 10, 8, 12, 4, 0]:
            if off >= len(hex_data): continue
            try: inner = bytes.fromhex(hex_data[off:])
            except Exception: continue
            decoded = decode_protobuf_dict_safe(inner) or _wrap_manual(inner)
            if decoded: candidates.append((off, decoded))
        if not candidates: return
        candidates.sort(key=lambda x: len(x[1]) if isinstance(x[1], dict) else 0, reverse=True)
        best_off, decoded = candidates[0]
        def _v(c, k):
            if not isinstance(c, dict): return None
            v = c.get(k) if k in c else c.get(str(k))
            if isinstance(v, dict) and "data" in v: return v["data"]
            return v
        f5w = decoded.get("5") or decoded.get(5) if isinstance(decoded, dict) else None
        f5 = f5w["data"] if isinstance(f5w, dict) and "data" in f5w else f5w
        target = None
        if isinstance(f5, dict):
            for fk in [1, 2, 3, 4, 6]:
                c = _v(f5, fk)
                if c and str(c).isdigit() and 6 <= len(str(c)) <= 15:
                    target = str(c); break
        if not target: return
        own = str(account_data.get('account_id', '')) if account_data else ''
        if own and target == own: return
        if not _accept_friend_request or not account_data: return
        jwt = account_data.get('token'); srv = account_data.get('server_url')
        rel = account_data.get('release_version'); own_id = account_data.get('account_id')
        if not (jwt and srv and rel and own_id): return
        url = f"{srv.rstrip('/')}/ConfirmFriendRequest"
        fields = {"1": int(target), "2": int(own_id)}
        try:
            payload = bytes.fromhex(encrypt_api(create_proto(fields).hex()))
            hdrs = {
                "authorization": f"Bearer {jwt}",
                "host": srv.replace("https://", "").replace("http://", "").split("/")[0],
                "x-ga": "v1 1", "content-type": "application/x-www-form-urlencoded",
                "accept-encoding": "deflate, gzip", "releaseversion": f"{rel}",
                "user-agent": "UnityPlayer/2022.3.47f1", "accept": "*/*",
                "x-unity-version": "2022.3.47f1",
            }
            async with httpx.AsyncClient(verify=False, timeout=8.0) as s:
                r = await s.post(url, headers=hdrs, content=payload)
                if r.status_code == 200 and len(r.content) > 0:
                    print_success(f"[FRIEND-{tag}]  {target}")
        except Exception: pass
    except Exception: pass

def _wrap_manual(inner):
    try:
        alt = _decode_proto_manual(inner)
        if alt and len(alt) > 0:
            return {str(k): {"data": v} for k, v in alt.items()}
    except Exception: pass
    return None

def _raw_fields_multi(data: bytes) -> dict:
    out = {}
    offset = 0; data_len = len(data)
    while offset < data_len:
        header = 0; shift = 0
        while offset < data_len:
            b = data[offset]; offset += 1
            header |= (b & 0x7F) << shift
            if not (b & 0x80): break
            shift += 7
            if shift > 28: break
        if header == 0: break
        fn = header >> 3; wt = header & 0x7
        if wt == 0:
            v = 0; shift = 0
            while offset < data_len:
                b = data[offset]; offset += 1
                v |= (b & 0x7F) << shift
                if not (b & 0x80): break
                shift += 7
        elif wt == 2:
            ln = 0; shift = 0
            while offset < data_len:
                b = data[offset]; offset += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80): break
                shift += 7
            if ln > data_len - offset: break
            v = bytes(data[offset:offset+ln]); offset += ln
        elif wt == 5: v = bytes(data[offset:offset+4]); offset += 4
        elif wt == 1: v = bytes(data[offset:offset+8]); offset += 8
        else: break
        out.setdefault(fn, []).append(v)
    return out


def _parse_team_roster(inner: bytes):
    """0500 team state -> (team_code, member_uids) supporting f4=1, f4=10, f4=12."""
    team_code = None
    uids = set()
    try:
        top = _raw_fields_multi(inner)
        subcmd = top.get(4, [None])[0]
        team_objs = []
        for f5 in top.get(5, []):
            if not isinstance(f5, (bytes, bytearray)):
                continue
            mf = _raw_fields_multi(bytes(f5))
            team_objs.append(mf)
            for f1 in mf.get(1, []):
                if isinstance(f1, (bytes, bytearray)):
                    sub_f1 = _raw_fields_multi(bytes(f1))
                    if subcmd == 12:
                        for v in sub_f1.get(1, []):
                            if isinstance(v, int) and v > 100000:
                                uids.add(str(v))
                    else:
                        team_objs.append(sub_f1)
        for obj in team_objs:
            for code_b in obj.get(11, []):
                if isinstance(code_b, (bytes, bytearray)):
                    s = bytes(code_b).decode("utf-8", "ignore").strip()
                    if s.isdigit() and len(s) == 7:
                        team_code = s
            for m in obj.get(6, []):
                if isinstance(m, (bytes, bytearray)):
                    mm = _raw_fields_multi(bytes(m))
                    for v in mm.get(1, []):
                        if isinstance(v, int) and v > 100000:
                            uids.add(str(v))
                            break
    except Exception:
        pass
    return team_code, uids


# =========================== TEAM INVITE HANDLER ===========================
async def _handle_team_invite(hex_data, pl, uid_str, current_account_data,
                              current_key, current_iv, writer, ts=None):
    ts = ts or _team_state
    try:
        if DEBUG_TEAM_PACKETS:
            print_info(f"[TEAM-IN {uid_str}] len={pl} hex={hex_data[:80]}")

        # Parse server roster (f4=1, f4=10, f4=12) and mark confirmed server members
        try:
            for _roff in (10, 8, 6):
                if len(hex_data) <= _roff + 8: continue
                try:
                    _tc, _uids = _parse_team_roster(bytes.fromhex(hex_data[_roff:]))
                except Exception:
                    continue
                if _tc:
                    async with ts["lock"]:
                        if not ts.get("team_code"):
                            ts["team_code"] = _tc
                for _u in _uids:
                    await _team_member_join(_u, ts=ts, confirmed=True)
                if _tc or _uids:
                    break
        except Exception:
            pass

        candidates = []
        for off in [10, 8, 6, 12, 14, 4, 16, 0, 20, 2]:
            if off >= len(hex_data) or len(hex_data) - off < 4: continue
            try: inner = bytes.fromhex(hex_data[off:])
            except Exception: continue

            dec = decode_protobuf_dict_safe(inner)
            if dec and isinstance(dec, dict) and len(dec) > 0:
                candidates.append((off, "parser", dec)); continue

            alt = _decode_proto_manual(inner)
            if alt and len(alt) > 0:
                candidates.append((off, "manual", {str(k): {"data": v} for k, v in alt.items()}))

        if not candidates:
            return False

        candidates.sort(key=lambda x: len(x[2]) if isinstance(x[2], dict) else 0, reverse=True)
        best_off, decoder, dec = candidates[0]
        if DEBUG_TEAM_PACKETS:
            print_info(f"[TEAM-IN {uid_str}] decoded@{best_off}/{decoder} fields={list(dec.keys())[:20]}")

        def _unwrap(d, keys):
            if not isinstance(d, dict): return None
            for k in keys:
                v = d.get(k) if k in d else d.get(str(k))
                if isinstance(v, dict) and "data" in v: return v["data"]
                if isinstance(v, dict): return v
            return None

        target_dict = None
        for kp in [["5"], ["4"], ["6"], ["2"], ["1"]]:
            u = _unwrap(dec, kp)
            if isinstance(u, dict) and len(u) >= 3:
                target_dict = u
                if DEBUG_TEAM_PACKETS:
                    print_info(f"[TEAM-IN {uid_str}] nested@{kp[0]}")
                break
        if target_dict is None: target_dict = dec

        def _g(d, k):
            if not isinstance(d, dict): return None
            v = d.get(k) if k in d else d.get(str(k))
            if isinstance(v, dict) and "data" in v: return v["data"]
            if isinstance(v, dict):
                for kk in ["1","2","3","4","5","6","7","8"]:
                    vv = v.get(kk) if kk in v else v.get(int(kk))
                    if isinstance(vv, dict) and "data" in vv: return vv["data"]
            return v

        async with ts["members_lock"]:
            confirmed_in_team = uid_str in ts.get("confirmed_members", set())

        def _is_valid_group_id(val):
            if not isinstance(val, str):
                return False
            s = val.strip()
            if not (16 <= len(s) <= 48):
                return False
            if s.startswith(("a_", "http", "OB", "IDC", "com.")):
                return False
            return True

        group_id = None
        for k in list(target_dict.keys()):
            c = _g(target_dict, k)
            if _is_valid_group_id(c):
                group_id = c
                if DEBUG_TEAM_PACKETS or not confirmed_in_team:
                    print_success(f"[TEAM-IN {uid_str}]  group_id@f{k}: {c[:24]}...")
                break
        if not group_id:
            for k in list(dec.keys()):
                c = _g(dec, k)
                if _is_valid_group_id(c):
                    group_id = c
                    if DEBUG_TEAM_PACKETS or not confirmed_in_team:
                        print_success(f"[TEAM-IN {uid_str}]  group_id@root.f{k}: {c[:24]}...")
                    break

        all_f = list(target_dict.keys()) + list(dec.keys())
        tc = None
        for k in all_f:
            c = _g(target_dict, k) or _g(dec, k)
            if c and str(c).isdigit() and len(str(c)) == 7:
                tc = str(c); break
        if tc:
            async with ts["lock"]:
                prev_tc = ts.get("team_code")
                ts["team_code"] = tc
            if prev_tc != tc or DEBUG_TEAM_PACKETS:
                print_success(f"[TEAM-IN {uid_str}]  Team Code: {tc}")

        own_acc = str(current_account_data.get('account_id')) if current_account_data else None
        async with ts["lock"]:
            known_peers = set(ts.get("peers", {}).keys()) | set(ts.get("known_uids", set()))
            ldr_uid = ts.get("leader_uid")

        inviter = None
        candidates_uid = []
        for k in all_f:
            c = _g(target_dict, k) or _g(dec, k)
            cs = str(c) if c is not None else ""
            if cs.isdigit() and 8 <= len(cs) <= 15 and cs != uid_str and cs != own_acc and cs != tc:
                candidates_uid.append(cs)
        # Prefer actual squad leader or connected peer over arbitrary numbers
        if ldr_uid and ldr_uid in candidates_uid:
            inviter = ldr_uid
        else:
            for cs in candidates_uid:
                if cs in known_peers:
                    inviter = cs; break
        if not inviter and ldr_uid and ldr_uid != uid_str:
            inviter = ldr_uid
        elif not inviter and candidates_uid:
            inviter = candidates_uid[0]

        is_member = (ldr_uid != uid_str)
        if inviter and group_id and is_member:
            if confirmed_in_team:
                return True
            cur_ep = int(ts.get("epoch", 0))
            last_map = ts.setdefault("last_accept", {})
            prev_ts = last_map.get((uid_str, cur_ep, group_id), 0.0)
            if (time.time() - prev_ts) < 2.5:
                return True
            last_map[(uid_str, cur_ep, group_id)] = time.time()
            print_success(f"[TEAM-IN {uid_str}]  ACCEPT: inviter={inviter} group={group_id[:16]}...")
            accepted = False
            _reg = str(current_account_data.get('region', 'BD')) if isinstance(current_account_data, dict) else 'BD'
            _gv = str(current_account_data.get('client_version', '1.132.21')) if isinstance(current_account_data, dict) else '1.132.21'
            for attempt in range(3):
                try:
                    acc = accept_team_invite(int(inviter), group_id, current_key, current_iv, region=_reg, game_version=_gv)
                    if writer and not writer.is_closing():
                        writer.write(acc); await writer.drain()
                        print_success(f"🤝 [SQUAD] {uid_str} accepted invite")
                        accepted = True; break
                except Exception as e:
                    print_warning(f"[SQUAD] {uid_str} accept err #{attempt+1}: {e}")
                await asyncio.sleep(0.4)
            if accepted:
                await _team_member_join(uid_str, ts=ts, confirmed=False)
            return True
        return False
    except Exception as e:
        print_warning(f"[TEAM-IN {uid_str}] error: {e}")
        return False

# =========================== FUNCTIONAL (MAIN) — BATTLE ROYALE ONLY ===========================
async def functional_battle_royale(addrs, starter_packet, account_region, client_version,
                                    key, iv, account_id="", account_data=None,
                                    account_level=2, max_reconnects=10, group_id=None):
    ts = _get_team_state(group_id)
    reconnects = 0
    if not addrs or ":" not in str(addrs):
        addrs = "202.81.106.94:39699"
    ip, port = addrs.split(":")
    play_matches: List[asyncio.Task] = []
    no_response_count = 0
    search_attempts = 0
    last_start_time = 0.0
    uid_str = str(account_id)
    current_level = int(account_level or 2)
    consecutive_parse_failures = 0
    current_token = starter_packet
    current_key = key; current_iv = iv
    current_account_data = account_data
    reconnect_count_total = 0
    region_index = 0
    current_search_region = str(account_region or "BD").upper()
    _writer_ref = {"w": None}
    _team_active = {"flag": True}
    _search_started_at = {"t": None}
    session_loaded_at = time.time()

    async def trigger_post_match_refresh():
        try:
            for wait_s in (3.0, 7.0, 12.0):
                await asyncio.sleep(wait_s)
                cd = bot_state.account_credentials.get(uid_str)
                if cd:
                    await refresh_account_profile(cd)
                cb = getattr(bot_state, "on_match_complete_cb", None)
                if cb:
                    try:
                        await cb(uid_str)
                    except Exception:
                        pass
        except Exception: pass

    # =========== LEADER: create  invite-loop  ready  start (with auto-recovery, 4/4 full squad) ===========
    async def _team_coordinator(my_epoch: int):
        try:
            # Wait strictly until ALL 4 bots (TEAM_BOTS) are connected in ts["peers"] before forming a team!
            wait_log_at = time.time()
            while _team_active["flag"]:
                if bot_state.is_paused(uid_str) or ts.get("epoch") != my_epoch:
                    return
                async with ts["lock"]:
                    n = len(ts["peers"])
                    is_leader = (ts["leader_uid"] == uid_str)
                if is_leader and n >= TEAM_BOTS:
                    await asyncio.sleep(0.5)
                    async with ts["lock"]:
                        n = len(ts["peers"])
                        is_leader = (ts["leader_uid"] == uid_str)
                    if is_leader and n >= TEAM_BOTS:
                        break
                elif is_leader and (time.time() - wait_log_at) >= 15.0:
                    print_info(f"⏳ [SQUAD] Waiting for full squad ({n}/{TEAM_BOTS} online) before creating team...")
                    wait_log_at = time.time()
                await asyncio.sleep(0.4 if is_leader else 1.0)

            if not _team_active["flag"] or ts.get("epoch") != my_epoch:
                return

            # Unlimited continuous loop gate (if MAX_CONCURRENT_MATCHES > 0, enforce cap; 0 = unlimited)
            hold_logged = False
            while MAX_CONCURRENT_MATCHES > 0 and _team_active["flag"] and ts.get("epoch") == my_epoch:
                if bot_state.is_paused(uid_str):
                    return
                async with ts["lock"]:
                    is_leader = (ts["leader_uid"] == uid_str)
                if not is_leader:
                    await asyncio.sleep(1.5)
                    continue
                _am = await _get_match_count(uid_str)
                if _am < MAX_CONCURRENT_MATCHES:
                    # Wait briefly (up to 4s) so squad peers finishing the same match also drop < MAX
                    sync_wait_end = time.time() + 4.0
                    while _team_active["flag"] and ts.get("epoch") == my_epoch and time.time() < sync_wait_end:
                        async with ts["lock"]:
                            peer_ids = [p for p in ts["peers"].keys() if p != uid_str]
                        if not peer_ids:
                            break
                        all_peers_ready = True
                        for _p in peer_ids:
                            if (await _get_match_count(_p)) >= MAX_CONCURRENT_MATCHES:
                                all_peers_ready = False
                                break
                        if all_peers_ready:
                            break
                        await asyncio.sleep(0.4)
                    break
                if not hold_logged:
                    print_info(f"⏸️ [SQUAD] {uid_str} holding at {_am}/{MAX_CONCURRENT_MATCHES} live matches")
                    hold_logged = True
                await asyncio.sleep(2.0)

            if not _team_active["flag"] or ts.get("epoch") != my_epoch:
                return
            async with ts["lock"]:
                n = len(ts["peers"])
                if ts["leader_uid"] != uid_str or n < TEAM_BOTS:
                    return

            await asyncio.sleep(TEAM_READY_DELAY)
            print_info(f"👑 [SQUAD] Forming team ({n}/{TEAM_BOTS} online) · Leader: {uid_str}")

            async with ts["lock"]:
                ts["team_code"] = None
                ts["pk_code"] = None
                ts["searching"] = False
                ts["search_started_at"] = None
                ts["last_accept"] = {}

            own_id_num = None
            if current_account_data: own_id_num = current_account_data.get('account_id')
            if not own_id_num:
                try: own_id_num = int(uid_str)
                except Exception: own_id_num = 0

            try:
                pkt = create_team(current_key, current_iv, region=account_region, game_version=client_version)
                if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                    _writer_ref["w"].write(pkt); await _writer_ref["w"].drain()
                    await _team_member_reset(keep_leader=False, ts=ts)
                    await _team_member_join(uid_str, ts=ts, confirmed=True)
            except Exception as e:
                print_error(f"[SQUAD] create_team error: {e}")

            await asyncio.sleep(TEAM_CREATE_WAIT)

            heartbeat_stop = asyncio.Event()
            async def heartbeat_loop():
                while not heartbeat_stop.is_set():
                    try:
                        if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                            pkt = team_fresh(int(own_id_num), current_key, current_iv, region=account_region)
                            _writer_ref["w"].write(pkt); await _writer_ref["w"].drain()
                    except Exception: pass
                    try: await asyncio.wait_for(heartbeat_stop.wait(), timeout=TEAM_HEARTBEAT_INTERVAL)
                    except asyncio.TimeoutError: pass
            hb_task = asyncio.create_task(heartbeat_loop())

            invite_start = time.time()
            cycle = 0
            while time.time() - invite_start < TEAM_INVITE_MAX_TIME:
                if not _team_active["flag"] or ts.get("epoch") != my_epoch or bot_state.is_paused(uid_str):
                    break
                cnt = await _team_member_count(ts=ts)
                if cnt >= TEAM_SIZE:
                    print_success(f"✅ [SQUAD] Full team ({cnt}/{TEAM_SIZE}) ready!")
                    break
                # Dynamically snapshot peers every cycle so all bots are invited until confirmed in roster
                async with ts["lock"]:
                    live_peers = dict(ts["peers"])
                invite_targets = []
                for peer_uid, info in live_peers.items():
                    if peer_uid == uid_str: continue
                    pa = None
                    try: pa = info["data"].get("account_id")
                    except Exception: pass
                    invite_targets.append(int(pa or peer_uid))
                if USER_GAME_UID:
                    invite_targets.append(int(USER_GAME_UID))

                cycle += 1
                sent_any = False
                for tuid in invite_targets:
                    async with ts["members_lock"]:
                        joined = str(tuid) in ts.get("confirmed_members", set()) or (
                            str(tuid) in ts["members"] and cycle == 1
                        )
                    if joined: continue
                    try:
                        inv = invite_player_in_team(tuid, current_key, current_iv, region=account_region)
                        if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                            _writer_ref["w"].write(inv); await _writer_ref["w"].drain()
                            sent_any = True
                    except Exception as e:
                        if DEBUG_TEAM_PACKETS: print_warning(f"[SQUAD] invite err: {e}")
                    await asyncio.sleep(0.2)
                if sent_any and (cycle == 1 or cycle % 4 == 0):
                    print_info(f"📨 [SQUAD] Sent invites -> {cnt}/{TEAM_SIZE} joined (cycle #{cycle})")
                try: await asyncio.wait_for(heartbeat_stop.wait(), timeout=TEAM_INVITE_CYCLE_WAIT)
                except asyncio.TimeoutError: pass

            final_cnt = await _team_member_count(ts=ts)
            heartbeat_stop.set()
            try: hb_task.cancel(); await asyncio.gather(hb_task, return_exceptions=True)
            except Exception: pass

            if final_cnt < TEAM_SIZE:
                if _team_active["flag"] and ts.get("epoch") == my_epoch:
                    await _trigger_squad_restart(ts, f"Incomplete squad ({final_cnt}/{TEAM_SIZE}) -> auto-rebuilding team")
                return

            await asyncio.sleep(TEAM_FINAL_WAIT)
            search_logged = False
            incomplete_since = None
            while _team_active["flag"] and ts.get("epoch") == my_epoch:
                try:
                    if bot_state.is_paused(uid_str): break
                    if MAX_CONCURRENT_MATCHES > 0 and await _get_match_count(uid_str) >= MAX_CONCURRENT_MATCHES:
                        _search_started_at["t"] = None
                        search_logged = False
                        await asyncio.sleep(2.5)
                        continue
                    async with ts["lock"]:
                        if ts["leader_uid"] != uid_str: break
                    _tcnt = await _team_member_count(ts=ts)
                    if _tcnt < TEAM_SIZE:
                        if incomplete_since is None:
                            incomplete_since = time.time()
                        elif (time.time() - incomplete_since) >= 8.0:
                            await _trigger_squad_restart(ts, f"Member dropped ({_tcnt}/{TEAM_SIZE}) -> auto-rebuilding team")
                            break
                        await asyncio.sleep(2.0)
                        continue
                    incomplete_since = None

                    oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                    try:
                        rdy = ready_for_game(int(oid), current_key, current_iv, region=account_region)
                        if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                            _writer_ref["w"].write(rdy); await _writer_ref["w"].drain()
                    except Exception as e:
                        if DEBUG_TEAM_PACKETS: print_warning(f"[SQUAD] ready err: {e}")
                    await asyncio.sleep(0.6)
                    # Re-check 4/4 right before sending start_match_team
                    if await _team_member_count(ts=ts) < TEAM_SIZE:
                        continue
                    sm = start_match_team(int(oid), current_key, current_iv, region=account_region)
                    if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                        _writer_ref["w"].write(sm); await _writer_ref["w"].drain()
                        now_s = asyncio.get_running_loop().time()
                        if _search_started_at["t"] is None:
                            _search_started_at["t"] = now_s
                        async with ts["lock"]:
                            ts["searching"] = True
                            if ts.get("search_started_at") is None:
                                ts["search_started_at"] = now_s
                        if not search_logged:
                            print_info(f"⚔️ [SEARCH] Searching BR Ranked match ({current_search_region}, {TEAM_SIZE}/{TEAM_SIZE} team, {int(MATCH_SEARCH_TIMEOUT)}s timeout)...")
                            search_logged = True
                        try:
                            for _puid in list(ts["peers"].keys()):
                                _pam = await _get_match_count(_puid)
                                if MAX_CONCURRENT_MATCHES <= 0 or _pam < MAX_CONCURRENT_MATCHES:
                                    bot_state.update_status(_puid, "SEARCHING", _pam)
                        except Exception: pass
                except Exception as e:
                    if DEBUG_TEAM_PACKETS: print_warning(f"[SQUAD] start err: {e}")
                try: await asyncio.wait_for(asyncio.sleep(START_MATCH_INTERVAL), timeout=START_MATCH_INTERVAL + 0.5)
                except asyncio.TimeoutError: pass
        except asyncio.CancelledError: raise
        except Exception as e:
            print_error(f"[SQUAD] coordinator error: {e}")

    async def _member_match_trigger(my_epoch: int):
        try:
            await asyncio.sleep(TEAM_READY_DELAY + TEAM_MEMBER_START_DELAY)
            while _team_active["flag"] and ts.get("epoch") == my_epoch:
                async with ts["lock"]:
                    is_ldr = (ts["leader_uid"] == uid_str)
                _am = await _get_match_count(uid_str)
                if not is_ldr and (MAX_CONCURRENT_MATCHES <= 0 or _am < MAX_CONCURRENT_MATCHES):
                    break
                await asyncio.sleep(1.5 if is_ldr else 2.0)
            if not _team_active["flag"] or ts.get("epoch") != my_epoch: return
            my_id = current_account_data.get('account_id', uid_str) if current_account_data else uid_str
            while _team_active["flag"] and ts.get("epoch") == my_epoch:
                try:
                    if bot_state.is_paused(uid_str): break
                    async with ts["lock"]:
                        if ts["leader_uid"] == uid_str:
                            await asyncio.sleep(1.5)
                            continue
                    if MAX_CONCURRENT_MATCHES > 0 and await _get_match_count(uid_str) >= MAX_CONCURRENT_MATCHES:
                        _search_started_at["t"] = None
                        await asyncio.sleep(2.0)
                        continue
                    if await _team_member_count(ts=ts) < TEAM_SIZE:
                        await asyncio.sleep(0.35)
                        continue
                    if _writer_ref["w"] and not _writer_ref["w"].is_closing():
                        try:
                            rdy = ready_for_game(int(my_id), current_key, current_iv, region=account_region)
                            _writer_ref["w"].write(rdy); await _writer_ref["w"].drain()
                            if _search_started_at["t"] is None:
                                _search_started_at["t"] = asyncio.get_running_loop().time()
                            try: bot_state.update_status(uid_str, "SEARCHING", await _get_match_count(uid_str))
                            except Exception: pass
                        except Exception as e:
                            if DEBUG_TEAM_PACKETS: print_warning(f"[SQUAD] member ready err: {e}")
                except Exception: pass
                try: await asyncio.wait_for(asyncio.sleep(START_MATCH_INTERVAL), timeout=START_MATCH_INTERVAL + 0.5)
                except asyncio.TimeoutError: pass
        except asyncio.CancelledError: raise
        except Exception: pass

    try:
        while True:
            writer = None; gateway_ping_task = None
            team_coord_task = None; member_trigger_task = None
            try:
                if bot_state.is_paused(uid_str):
                    try: bot_state.update_status(uid_str, "PAUSED", await _get_match_count(uid_str))
                    except Exception: pass
                    await asyncio.sleep(2.0)
                    continue

                if current_account_data:
                    fresh = None
                    lookup_uid = str(current_account_data.get('auth_uid') or current_account_data.get('uid') or "")
                    if lookup_uid:
                        fresh = cache_get(lookup_uid)
                    if not fresh and current_account_data.get('auth_token'):
                        fresh = cache_get(f"tok_{current_account_data['auth_token'][:20]}")
                    if not fresh and current_account_data.get('account_id'):
                        fresh = cache_get(str(current_account_data['account_id']))
                    if fresh:
                        current_account_data = fresh
                        current_key = fresh['aes_ak']; current_iv = fresh['iv_i']
                        current_token = await build_tcp_startup_packet(
                            fresh['account_id'], fresh['token'], fresh['server_time'],
                            current_key, current_iv,
                            region=fresh.get('region', account_region), typ='OnLine')
                        session_loaded_at = time.time()
                        try:
                            lv = int(fresh.get('level', current_level) or current_level)
                            if lv != current_level: current_level = lv
                        except Exception: pass
                    elif (not current_token) or (reconnect_count_total > 0 and (time.time() - session_loaded_at) >= TOKEN_CACHE_TTL):
                        print_warning(f"[FUNC] Cache miss/expired {uid_str} -> re-login")
                        try:
                            if current_account_data.get('auth_uid'):
                                cache_invalidate(str(current_account_data['auth_uid']))
                            if current_account_data.get('auth_token'):
                                cache_invalidate(f"tok_{current_account_data['auth_token'][:20]}")
                        except Exception: pass
                        raise ConnectionError("Cache expired")

                try:
                    if uid_str in bot_state.accounts:
                        ll = int(bot_state.accounts[uid_str].get('level', current_level) or current_level)
                        if ll != current_level:
                            print_info(f"[LEVEL] {uid_str}: {current_level} -> {ll}")
                            current_level = ll
                except Exception: pass

                rip = await resolve_host_cloudflare(ip)
                reader, writer = await asyncio.open_connection(rip, int(port))
                _writer_ref["w"] = writer
                raw_sock = writer.get_extra_info('socket')
                if raw_sock: optimize_tcp_socket(raw_sock)
                await asyncio.sleep(bypass_hello_delay())
                writer.write(bytes.fromhex(current_token)); await writer.drain()
                try:
                    ka = await send_keep_alive(account_region)
                    if ka and not writer.is_closing():
                        writer.write(ka); await asyncio.wait_for(writer.drain(), timeout=3)
                except Exception: pass

                async def func_gateway_keepalive():
                    ka_bytes = await send_keep_alive(account_region)
                    while True:
                        await asyncio.sleep(bypass_ka_jitter(3.0))
                        try:
                            if writer and not writer.is_closing():
                                writer.write(ka_bytes); await writer.drain()
                        except Exception: break
                gateway_ping_task = asyncio.create_task(func_gateway_keepalive())

                connection_start_time = asyncio.get_running_loop().time()
                last_watchdog_check = connection_start_time
                _search_started_at["t"] = None
                search_attempts = 0
                if account_region:
                    current_search_region = str(account_region).upper()
                elif reconnect_count_total > 0 and (reconnect_count_total % REGION_ROTATE_EVERY_N == 0):
                    region_index = (region_index + 1) % len(REGION_ROTATION_LIST)
                    current_search_region = REGION_ROTATION_LIST[region_index]
                    print_warning(f"[REGION ROTATE] {uid_str} -> {current_search_region}")
                else:
                    current_search_region = REGION_ROTATION_LIST[region_index]

                async with ts["lock"]:
                    my_epoch = int(ts.get("epoch", 0))
                    ts["peers"][uid_str] = {
                        "writer": writer, "data": current_account_data,
                        "key": current_key, "iv": current_iv}
                    ts.setdefault("known_uids", set()).add(uid_str)
                    # Deterministic fixed leader: lock once all TEAM_BOTS UIDs are known so brief match reconnects don't flip leader
                    if len(ts["known_uids"]) >= TEAM_BOTS:
                        ts["fixed_leader"] = min(ts["known_uids"])
                        ts["leader_uid"] = ts["fixed_leader"]
                    elif ts.get("fixed_leader"):
                        ts["leader_uid"] = ts["fixed_leader"]
                    elif ts["leader_uid"] is None or uid_str < str(ts["leader_uid"]):
                        ts["leader_uid"] = uid_str

                print_success(f"🔌 [ONLINE] {uid_str} connected (Lv.{current_level} · {current_search_region})")

                if TEAM_MODE:
                    team_coord_task = asyncio.create_task(_team_coordinator(my_epoch))
                    member_trigger_task = asyncio.create_task(_member_match_trigger(my_epoch))
                else:
                    #  Always Battle Royale
                    await start_game_battle_royale(current_search_region, client_version, writer, current_key, current_iv)
                    _search_started_at["t"] = asyncio.get_running_loop().time()
                    print_info(f"⚔️ [SEARCH] Solo BR Ranked searching ({current_search_region})...")

                recv_buf = bytearray()
                async def _read_next_frame():
                    while True:
                        if len(recv_buf) >= 5:
                            if recv_buf[1] == 0:
                                flen = int.from_bytes(recv_buf[2:5], "big")
                                total_len = 5 + flen
                                if flen <= 262144:
                                    while len(recv_buf) < total_len:
                                        more = await asyncio.wait_for(reader.read(8192), timeout=2.0)
                                        if not more:
                                            raise ConnectionError("closed")
                                        recv_buf.extend(more)
                                    frame = bytes(recv_buf[:total_len])
                                    del recv_buf[:total_len]
                                    return frame
                            frame = bytes(recv_buf)
                            recv_buf.clear()
                            return frame
                        chunk = await asyncio.wait_for(reader.read(8192), timeout=0.3)
                        if not chunk:
                            raise ConnectionError("closed")
                        recv_buf.extend(chunk)

                while True:
                    if TEAM_MODE and int(ts.get("epoch", 0)) != my_epoch:
                        raise ConnectionError("Squad cycle restart")
                    play_matches[:] = [m for m in play_matches if not m.done()]
                    active = await _get_match_count(uid_str)
                    if bot_state.is_paused(uid_str):
                        try: bot_state.update_status(uid_str, "PAUSED", active)
                        except Exception: pass
                        await asyncio.sleep(1.0)
                        last_watchdog_check = asyncio.get_running_loop().time()
                        no_response_count = 0
                        continue

                    holding_max = (MAX_CONCURRENT_MATCHES > 0 and active >= MAX_CONCURRENT_MATCHES)
                    forming_team = (TEAM_MODE and await _team_member_count(ts=ts) < TEAM_SIZE)
                    if TEAM_MODE and not forming_team and ts.get("searching") and _search_started_at["t"] is None:
                        _search_started_at["t"] = ts.get("search_started_at") or asyncio.get_running_loop().time()
                    if holding_max:
                        st_label = "IN_MATCH"
                    elif _search_started_at["t"] is not None or (TEAM_MODE and ts.get("searching") and not forming_team):
                        st_label = "SEARCHING"
                    elif active > 0:
                        st_label = "IN_MATCH"
                    elif TEAM_MODE and forming_team:
                        st_label = "IN_TEAM"
                    else:
                        st_label = "ONLINE"
                    try: bot_state.update_status(uid_str, st_label, active)
                    except Exception: pass

                    now = asyncio.get_running_loop().time()
                    any_peer_holding = False
                    if MAX_CONCURRENT_MATCHES > 0 and TEAM_MODE and (forming_team or _search_started_at["t"] is None) and not holding_max:
                        try:
                            async with ts["lock"]:
                                _pids = list(ts["peers"].keys())
                            for _pid in _pids:
                                if await _get_match_count(_pid) >= MAX_CONCURRENT_MATCHES:
                                    any_peer_holding = True
                                    break
                        except Exception:
                            pass
                    # Keep team-wait clock reset while waiting for peers to come online or holding at cap
                    waiting_peers = (TEAM_MODE and len(ts["peers"]) < TEAM_BOTS)
                    if holding_max or any_peer_holding or waiting_peers:
                        connection_start_time = now
                        last_watchdog_check = now
                        no_response_count = 0
                    elif forming_team or _search_started_at["t"] is None:
                        no_response_count = 0
                        if (now - connection_start_time) >= (MATCH_SEARCH_TIMEOUT + 30.0):
                            await _trigger_squad_restart(ts, f"Team wait >{int(MATCH_SEARCH_TIMEOUT+30)}s -> restarting squad")
                            raise ConnectionError("Team wait restart")
                    elif now - last_watchdog_check >= MATCH_WATCHDOG_CHECK:
                        last_watchdog_check = now
                        search_attempts += 1
                        sd = now - _search_started_at["t"]
                        if sd >= 45 and (not TEAM_MODE or ts.get("leader_uid") == uid_str):
                            print_info(f"⏳ [SEARCH] Still searching {int(sd)}s / {int(MATCH_SEARCH_TIMEOUT)}s...")
                        if sd >= MATCH_SEARCH_TIMEOUT or search_attempts >= MAX_SEARCH_ATTEMPTS:
                            await _trigger_squad_restart(ts, f"No match in {int(MATCH_SEARCH_TIMEOUT)}s -> restarting search")
                            raise ConnectionError("Search timeout 90s - restart")

                    try:
                        data = await _read_next_frame()
                    except asyncio.TimeoutError:
                        if not holding_max and not forming_team and _search_started_at["t"] is not None:
                            no_response_count += 1
                            if TEAM_MODE:
                                if no_response_count > TEAM_IDLE_ITERS_TEAM:
                                    raise ConnectionError("Team idle timeout")
                            else:
                                if no_response_count > 120:
                                    raise ConnectionError("idle")
                        continue

                    if not data: raise ConnectionError("closed")
                    hex_data = data.hex()
                    pl = len(data)
                    no_response_count = 0

                    if DEBUG_TEAM_PACKETS and not hex_data.startswith("0300") and not hex_data.startswith("0600"):
                        print_info(f"[RAW-IN {uid_str}] len={pl} prefix={hex_data[:24]}")

                    if hex_data.startswith("0600") and pl > 20:
                        await _process_social_packet(data, current_account_data, tag="MAIN")
                        continue

                    if hex_data.startswith("05") and pl > 10:
                        await _handle_team_invite(hex_data, pl, uid_str, current_account_data,
                                                  current_key, current_iv, writer, ts=ts)
                        continue

                    if hex_data.startswith("0300") and 10 < pl < 30:
                        continue

                    if hex_data.startswith("0300") and pl >= 150:
                        print_success(f"🎯 [MATCH FOUND] {uid_str} ({current_search_region}) -> connecting UDP...")
                        async with ts["lock"]:
                            ts["searching"] = False
                            ts["search_started_at"] = None
                        _search_started_at["t"] = None

                        for tk in (team_coord_task, member_trigger_task):
                            if tk and not tk.done():
                                tk.cancel()
                                try: await tk
                                except asyncio.CancelledError: pass
                        team_coord_task = None; member_trigger_task = None
                        _team_active["flag"] = False

                        try:
                            res = {}
                            try:
                                res = json.loads(await decode_protobuf(hex_data[10:]))
                            except Exception:
                                res = {}
                            if not isinstance(res, dict) or ("5" not in res and "42" not in res):
                                for _moff in (10, 8, 6, 12, 4, 0):
                                    if _moff >= len(hex_data): continue
                                    try:
                                        _cand = decode_protobuf_dict_safe(bytes.fromhex(hex_data[_moff:]))
                                        if isinstance(_cand, dict) and ("5" in _cand or "42" in _cand):
                                            res = _cand
                                            break
                                    except Exception: pass

                            token = udp_key = match_code = server_ip_port = None
                            match_account_id = block_val = None
                            if '42' in res and 'data' in res['42']:
                                match_code = res['42']['data']
                            if '5' in res and 'data' in res['5']:
                                r5 = res['5']['data']
                                server_ip_port = r5.get('2', {}).get('data')
                                udp_key = r5.get('3', {}).get('data')
                                token = r5.get('4', {}).get('data')
                                if '42' in r5: match_code = r5['42']['data']
                            if '1' in res and 'data' in res['1']:
                                match_account_id = res['1']['data']
                            if '5' in res and 'data' in res['5']:
                                block_val = res['5']['data'].get('1', {}).get('data')

                            effective = match_account_id or account_id or "BD_BOT"
                            if token and udp_key and match_code and server_ip_port:
                                try:
                                    async with ts["lock"]:
                                        ts["pk_code"] = str(match_code)
                                        ts["team_code"] = str(match_code)
                                    if DEBUG_TEAM_PACKETS:
                                        print_colored(f"[PK] Room={match_code} Server={server_ip_port} Key={udp_key}", Colors.MAGENTA)
                                except Exception: pass

                                acc_tok = current_account_data.get('access_token', '') if current_account_data else ""
                                #  Always Battle Royale
                                mid, mp = BR_MODE_ID, BR_MAP_ID
                                tag = "BATTLE_ROYALE"
                                thunder, sharma = await build_match_startup_packets(
                                    token, udp_key, match_code, effective, block_val or 0,
                                    server_ip=server_ip_port, region=account_region,
                                    client_version=client_version, access_token=acc_tok,
                                    mode_id=mid, map_id=mp)
                                match_index = await _inc_match(uid_str)
                                try: bot_state.increment_match_started()
                                except Exception: pass
                                total = await _get_total_match_count()

                                new_match = asyncio.create_task(play_game(
                                    server_ip_port, thunder, sharma, udp_key, match_code,
                                    effective, current_search_region, client_version,
                                    current_key, current_iv,
                                    match_index=match_index, on_match_complete=trigger_post_match_refresh,
                                    bot_uid=uid_str))
                                play_matches.append(new_match)
                                consecutive_parse_failures = 0
                                active_now = await _get_match_count(uid_str)
                                try: bot_state.update_status(uid_str, "IN_MATCH", active_now)
                                except Exception: pass
                                _mcap = f"{active_now}/{MAX_CONCURRENT_MATCHES}" if MAX_CONCURRENT_MATCHES > 0 else f"{active_now} live"
                                print_success(f"🎯 [MATCH FOUND] {uid_str} ({current_search_region}) -> {server_ip_port} | Match #{match_index} ({_mcap}) · Offline {NEW_MATCH_DELAY:.1f}s -> reload token")

                                # LW FLOW style: detach peer, close TCP, sleep 6s offline, reset reconnects, reload token
                                async with ts["lock"]:
                                    ts["peers"].pop(uid_str, None)
                                await _team_member_leave(uid_str, ts=ts)
                                try:
                                    writer.close()
                                    await asyncio.wait_for(writer.wait_closed(), timeout=0.3)
                                except Exception: pass
                                await asyncio.sleep(NEW_MATCH_DELAY)
                                reconnects = 0
                                reconnect_count_total += 1
                                break
                            else:
                                consecutive_parse_failures += 1
                                print_warning(f"[FUNC] Non-match big pkt #{consecutive_parse_failures}")
                                if consecutive_parse_failures >= MAX_CONSECUTIVE_PARSE_FAILURES:
                                    consecutive_parse_failures = 0
                                try: writer.close(); await writer.wait_closed()
                                except Exception: pass
                                await asyncio.sleep(NON_MATCH_RECONNECT_DELAY)
                                break
                        except Exception as e:
                            print_error(f"[FUNC] Match parse: {e}")
                            consecutive_parse_failures += 1
                            try: writer.close(); await writer.wait_closed()
                            except Exception: pass
                            await asyncio.sleep(NON_MATCH_RECONNECT_DELAY)
                            break

                    if 30 <= pl <= 40: continue

            except asyncio.CancelledError:
                print_warning(f"[FUNC] Cancelled — cancel {len(play_matches)} UDP")
                for m in play_matches:
                    if not m.done(): m.cancel()
                if play_matches:
                    await asyncio.gather(*play_matches, return_exceptions=True)
                play_matches.clear()
                if gateway_ping_task: gateway_ping_task.cancel()
                async with ts["lock"]:
                    ts["peers"].pop(uid_str, None)
                    if not ts.get("fixed_leader") and ts["leader_uid"] == uid_str:
                        ts["leader_uid"] = min(ts["peers"].keys()) if ts["peers"] else None
                        if DEBUG_TEAM_PACKETS and ts["leader_uid"]:
                            print_info(f"[TEAM] new leader: {ts['leader_uid']}")
                await _team_member_leave(uid_str, ts=ts)
                raise
            except Exception as e:
                if gateway_ping_task: gateway_ping_task.cancel()
                err_s = str(e)
                is_clean_restart = ("restart" in err_s.lower() or "search timeout" in err_s.lower())
                if not is_clean_restart:
                    print_warning(f"🔌 [RECONNECT] {uid_str}: {err_s}")
                play_matches[:] = [m for m in play_matches if not m.done()]
                if writer:
                    try: writer.close(); await writer.wait_closed()
                    except Exception: pass
                if "Cache expired" in err_s:
                    print_warning(f"[LOGIN] Refreshing session for {uid_str}")
                    break
                if is_clean_restart:
                    reconnects = 0
                    await asyncio.sleep(0.7)
                    continue
                reconnect_count_total += 1
                reconnects += 1
                if reconnects > max_reconnects:
                    reconnects = 0
                    await asyncio.sleep(3)
                    continue
                await asyncio.sleep(bypass_human_reconnect_delay(reconnects))
            finally:
                _team_active["flag"] = False
                for tk in (team_coord_task, member_trigger_task):
                    if tk and not tk.done():
                        tk.cancel()
                        try: await tk
                        except (asyncio.CancelledError, Exception): pass
                if gateway_ping_task: gateway_ping_task.cancel()
                if writer:
                    try: writer.close(); await writer.wait_closed()
                    except Exception: pass
                async with ts["lock"]:
                    ts["peers"].pop(uid_str, None)
                    if not ts.get("fixed_leader") and ts["leader_uid"] == uid_str:
                        ts["leader_uid"] = min(ts["peers"].keys()) if ts["peers"] else None
                        if DEBUG_TEAM_PACKETS and ts["leader_uid"]:
                            print_info(f"[TEAM] new leader: {ts['leader_uid']}")
                await _team_member_leave(uid_str, ts=ts)
                _team_active["flag"] = True
    except asyncio.CancelledError:
        for m in play_matches:
            if not m.done(): m.cancel()
        if play_matches: await asyncio.gather(*play_matches, return_exceptions=True)
        play_matches.clear()
        raise

# =========================== INFORMATIONAL ===========================
async def informational(addrs, starter_packet, key, iv, region="ID", max_reconnects=3):
    reconnects = 0
    if not addrs or ":" not in str(addrs):
        return
    ip, port = addrs.split(":")
    if str(port) == "39699":
        # Port 39699 is gateway functional port, do not duplicate chat connection on it
        return
    while True:
        writer = None; ping_task = None
        try:
            rip = await resolve_host_cloudflare(ip)
            reader, writer = await asyncio.open_connection(rip, int(port))
            rs = writer.get_extra_info('socket')
            if rs: optimize_tcp_socket(rs)
            writer.write(bytes.fromhex(starter_packet)); await writer.drain()
            reconnects = 0
            try:
                ka = await send_keep_alive(region)
                if ka and not writer.is_closing():
                    writer.write(ka); await asyncio.wait_for(writer.drain(), timeout=3)
            except Exception: pass
            async def info_ka():
                ka = await send_keep_alive(region)
                while True:
                    await asyncio.sleep(bypass_ka_jitter(3.0))
                    try:
                        if writer and not writer.is_closing():
                            writer.write(ka); await writer.drain()
                    except Exception: break
            ping_task = asyncio.create_task(info_ka())
            while True:
                data = await reader.read(8192)
                if not data: raise ConnectionError("closed")
        except asyncio.CancelledError:
            if ping_task: ping_task.cancel()
            if writer:
                try: writer.close(); await writer.wait_closed()
                except Exception: pass
            raise
        except Exception:
            if ping_task: ping_task.cancel()
            if writer:
                try: writer.close(); await writer.wait_closed()
                except Exception: pass
            reconnects += 1
            if reconnects > max_reconnects:
                await asyncio.sleep(3); reconnects = 0
            else: await asyncio.sleep(1)

# =========================== ACCOUNT HELPERS ===========================
def _register_credentials(ad):
    try:
        acc_id = str(ad['account_id'])
        bot_state.account_credentials[acc_id] = ad
        if ad.get('auth_uid'): bot_state.account_credentials[str(ad['auth_uid'])] = ad
        if ad.get('auth_token'): bot_state.account_credentials[f"tok_{ad['auth_token'][:20]}"] = ad
    except Exception: pass

async def refresh_account_profile(ad_or_uid):
    try:
        if isinstance(ad_or_uid, str):
            uid = str(ad_or_uid); ad = bot_state.account_credentials.get(uid)
        else:
            ad = ad_or_uid; uid = str(ad.get('account_id')) if ad else "?"
        if not ad: return
        url = ad.get('server_url'); token = ad.get('token')
        rel = ad.get('release_version'); payload = ad.get('login_payload_data')
        if not (url and token and rel and payload): return
        res = await send_getlogin(payload, url, token, rel)
        if not res: return
        rp, dd = res
        def _si(v, d):
            try:
                if v is None or v == "": return d
                return int(v)
            except Exception: return d
        level = _si(get_proto_field(dd, 6, None), None)
        exp = _si(get_proto_field(dd, 7, None), None)
        likes = _si(get_proto_field(dd, 8, None), None)
        try: nick = rp.nickname or get_proto_field(dd, 4, "") or ""
        except Exception: nick = ""
        if level is None and exp is None: return
        level = level if level is not None else 1
        exp = exp if exp is not None else 0
        likes = likes if likes is not None else 0
        acc_id = str(ad['account_id'])
        old_lv = 0; old_ex = 0
        try:
            if acc_id in bot_state.accounts:
                old_lv = int(bot_state.accounts[acc_id].get('level', 0) or 0)
                old_ex = int(bot_state.accounts[acc_id].get('exp', 0) or 0)
        except Exception: pass
        try: bot_state.update_exp(acc_id, exp, level)
        except Exception: pass
        if likes > 0 and acc_id in bot_state.accounts:
            bot_state.accounts[acc_id]["likes"] = likes
        if nick and acc_id in bot_state.accounts:
            bot_state.accounts[acc_id]["nickname"] = nick
        _update_cache_profile(ad, level, exp)
        ad['level'] = level; ad['exp'] = exp
        if likes > 0: ad['likes'] = likes
        if nick: ad['nickname'] = nick
        pass
    except Exception: pass

async def process_account_uid_pass(uid, password, region_hint=None):
    cached = cache_get(uid)
    if cached and cached.get('token') and cached.get('access_token'):
        if DEBUG_TEAM_PACKETS: print_success(f"[CACHE] {uid} loaded")
        acc_id = str(cached['account_id'])
        bot_state.register_account(
            uid=acc_id,
            nickname=cached.get('nickname', f"Player_{acc_id}"),
            region=cached.get('region', GEN_REGION or 'IND'),
            level=cached.get('level', 1),
            exp=cached.get('exp', 0),
            likes=cached.get('likes', 0),
            token=cached.get('token'),
            auth_uid=str(uid),
        )
        _register_credentials(cached); return cached
    print_info(f"[LOGIN] UID {uid}...")
    try:
        region_hint = str(region_hint or GEN_REGION or "IND").upper()
        lang_hint = REGION_LANG.get(region_hint, "en")
        vc = await version_config(region_hint)
        if not vc: return None
        # version_config returns (latest_release_version, remote_version,
        #                        server_url, gop_1, app_version)
        rel, cv, su, _gop_1, _app_ver = vc
        tg = await get_access_token(uid, password)
        if tg == "BANNED": return "BANNED"
        if not tg: return None
        oid, at, pf = tg
        dev = get_device_for_account(uid)
        lpd_gl = None
        try:
            ml_payload, gl_payload = await get_payload(at, oid, str(pf), cv, lang_code=lang_hint, region=region_hint, uid_hint=uid)
            lpd = ml_payload
            lpd_gl = gl_payload
        except Exception:
            lpd = await build_majorlogin_payload(oid, at, pf, cv, dev, region=region_hint)
        if not lpd: return None
        mresp = await send_majorlogin(lpd, rel, su)
        if mresp == "BANNED": return "BANNED"
        if mresp is None: return None
        gl = await send_getlogin(lpd_gl or lpd, mresp.url, mresp.token, rel)
        if gl is None: return None
        rp, dd = gl
        acc_id = str(mresp.account_id)
        level = int(get_proto_field(dd, 6, 1) or 1)
        exp = int(get_proto_field(dd, 7, 0) or 0)
        likes = int(get_proto_field(dd, 8, 0) or 0)
        nick = rp.nickname or get_proto_field(dd, 4, f"Player_{acc_id}")
        region = mresp.region or get_proto_field(dd, 3, "ID")
        bot_state.register_account(
            uid=acc_id, nickname=nick, region=region,
            level=level, exp=exp, likes=likes,
            token=mresp.token, auth_uid=str(uid),
        )
        print_success(f"[OK] {acc_id} | {nick} | Lvl{level} | BATTLE ROYALE")
        ad = {
            'account_id': mresp.account_id, 'nickname': nick, 'region': region,
            'level': level, 'exp': exp, 'likes': likes,
            'open_id': oid, 'access_token': at, 'platform': str(pf),
            'token': mresp.token, 'server_time': mresp.server_time,
            'aes_ak': mresp.aes_ak, 'iv_i': mresp.iv_i,
            'functional_addrs': rp.functional_addrs or get_proto_field(dd, 14),
            'informational_addrs': rp.informational_addrs or get_proto_field(dd, 32),
            'release_version': rel, 'client_version': cv, 'server_url': mresp.url,
            'login_host': str(su),
            'login_payload_data': lpd_gl or lpd,
            'auth_type': 'guest', 'auth_uid': uid, 'auth_password': password,
        }
        _register_credentials(ad); cache_set(uid, ad); return ad
    except Exception as e:
        print_error(f"process_account_uid_pass: {e}")
        traceback.print_exc(); return None

async def process_account_token(access_token):
    cache_key = f"tok_{access_token[:20]}"
    cached = cache_get(cache_key)
    if cached:
        acc_id = str(cached['account_id'])
        bot_state.register_account(uid=acc_id,
            nickname=cached.get('nickname', f"Player_{acc_id}"),
            region=cached.get('region', 'ID'),
            level=cached.get('level', 1), exp=cached.get('exp', 0),
            likes=cached.get('likes', 0))
        _register_credentials(cached); return cached
    print_info("[LOGIN] Token...")
    try:
        vc = await version_config()
        if not vc: return None
        rel, cv, su, _gop_1, _app_ver = vc
        import requests
        url = f"https://100067.connect.garena.com/oauth/token/inspect?token={access_token}"
        hdrs = {"User-Agent": "GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)"}
        resp = await asyncio.to_thread(requests.get, url, headers=hdrs, timeout=10)
        d = resp.json()
        if 'error' in d: return None
        oid = d.get('open_id'); pf = d.get('platform', 4)
        if not oid: return None
        dev = get_device_for_account(oid)
        lpd, lpd_gl = await get_payload(access_token, oid, str(pf), cv, region="ID", uid_hint=oid)
        if not lpd: return None
        mresp = await send_majorlogin(lpd, rel, su)
        if mresp == "BANNED": return "BANNED"
        if mresp is None: return None
        gl = await send_getlogin(lpd_gl or lpd, mresp.url, mresp.token, rel)
        if gl is None: return None
        rp, dd = gl
        acc_id = str(mresp.account_id)
        level = int(get_proto_field(dd, 6, 1) or 1)
        exp = int(get_proto_field(dd, 7, 0) or 0)
        likes = int(get_proto_field(dd, 8, 0) or 0)
        nick = rp.nickname or get_proto_field(dd, 4, f"Player_{acc_id}")
        region = mresp.region or get_proto_field(dd, 3, "ID")
        bot_state.register_account(
            uid=acc_id, nickname=nick, region=region,
            level=level, exp=exp, likes=likes,
            token=mresp.token,
        )
        ad = {
            'account_id': mresp.account_id, 'nickname': nick, 'region': region,
            'level': level, 'exp': exp, 'likes': likes,
            'open_id': oid, 'access_token': access_token, 'platform': str(pf),
            'token': mresp.token, 'server_time': mresp.server_time,
            'aes_ak': mresp.aes_ak, 'iv_i': mresp.iv_i,
            'functional_addrs': rp.functional_addrs or get_proto_field(dd, 14),
            'informational_addrs': rp.informational_addrs or get_proto_field(dd, 32),
            'release_version': rel, 'client_version': cv, 'server_url': mresp.url,
            'login_payload_data': lpd,
            'auth_type': 'token', 'auth_token': access_token,
        }
        _register_credentials(ad); cache_set(cache_key, ad); return ad
    except Exception as e:
        print_error(f"process_account_token: {e}"); return None

async def run_account_worker(ad, label, group_id=None, clan_override=None):
    acc_id = str(ad['account_id'])
    info_task = None; exp_task = None; ping_task = None; cap_task = None
    if not ad.get('token'):
        print_warning(f"[CACHE] {label} missing JWT token -> re-login")
        cache_invalidate(str(ad.get('auth_uid') or label))
        return
    try:
        reg = ad.get('region', 'ID')
        tcp_online = await build_tcp_startup_packet(
            ad['account_id'], ad['token'], ad['server_time'],
            ad['aes_ak'], ad['iv_i'], region=reg, typ='OnLine')
        tcp_chat = await build_tcp_startup_packet(
            ad['account_id'], ad['token'], ad['server_time'],
            ad['aes_ak'], ad['iv_i'], region=reg, typ='ChaT')

        _eff_clan = str(clan_override) if clan_override else (CLAN_ID if AUTO_JOIN_CLAN else "")
        if _eff_clan:
            #  dedup: pehle se clan mein ho toh request mat bhejo
            _auid = str(ad.get('auth_uid') or acc_id)
            _done = set()
            if os.path.exists(CLAN_STATE_FILE):
                try:
                    with open(CLAN_STATE_FILE, "r", encoding="utf-8") as _cf:
                        _done = set(json.load(_cf))
                except Exception:
                    _done = set()
            if _auid in _done:
                print_info(f"[CLAN] {_auid} already in clan (saved) - skip")
            else:
                _okj = False
                for _ct in range(2):
                    try:
                        await asyncio.sleep(1.0 if _ct == 0 else 15.0)
                        _okj, _errj = await join_clan(ad['token'], _eff_clan)
                        if _okj: break
                        if "ALREADY_IN" in str(_errj).upper():
                            print_info(f"[CLAN] {_auid} already in a clan - done")
                            _okj = True; break
                    except Exception as _ce:
                        print_warning(f"[CLAN] {_ce}")
                if _okj:
                    _done.add(_auid)
                    try:
                        with open(CLAN_STATE_FILE, "w", encoding="utf-8") as _cf:
                            json.dump(sorted(_done), _cf)
                    except Exception:
                        pass

        if USER_GAME_UID:
            #  captain ki friend request har 20s auto-accept (invite tabhi deliver hota hai)
            async def _cap_friend_loop():
                while True:
                    await asyncio.sleep(20)
                    try:
                        _url = f"{ad['server_url'].rstrip('/')}/ConfirmFriendRequest"
                        _pl = bytes.fromhex(encrypt_api(create_proto({"1": int(USER_GAME_UID), "2": int(acc_id)}).hex()))
                        _hd = {
                            "authorization": f"Bearer {ad['token']}",
                            "host": ad['server_url'].replace("https://", "").split("/")[0],
                            "x-ga": "v1 1", "content-type": "application/x-www-form-urlencoded",
                            "accept-encoding": "deflate, gzip",
                            "releaseversion": str(ad.get('release_version', 'OB55')),
                            "user-agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)", "accept": "*/*",
                            "x-unity-version": "2018.4.12f1",
                        }
                        await client.post(_url, headers=_hd, content=_pl, timeout=8.0)
                    except Exception:
                        pass
            cap_task = asyncio.create_task(_cap_friend_loop())
        info_task = None
        if ad.get('informational_addrs') and ad['informational_addrs'] != ad.get('functional_addrs'):
            try:
                info_task = asyncio.create_task(informational(ad['informational_addrs'], tcp_chat,
                                                              ad['aes_ak'], ad['iv_i'], region=reg))
            except Exception:
                info_task = None
        if ENABLE_HTTP_PING:
            _phost = str(ad.get('login_host') or PING_URL).rstrip('/')
            _purl = _phost if _phost.endswith('/Ping') else (_phost + '/Ping')
            ping_task = asyncio.create_task(ping_worker(acc_id, ad['token'], ad.get('release_version', 'OB55'), region=reg, ping_url=_purl))
            if DEBUG_TEAM_PACKETS: print_success(f"[PING] Started {acc_id}")

        async def exp_refresher():
            try:
                f = bot_state.account_credentials.get(acc_id)
                if f: await refresh_account_profile(f)
            except Exception: pass
            while True:
                await asyncio.sleep(EXP_REFRESH_INTERVAL + random.uniform(-3.0, 3.0))
                try:
                    f = bot_state.account_credentials.get(acc_id)
                    if f: await refresh_account_profile(f)
                except Exception: pass
        exp_task = asyncio.create_task(exp_refresher())
        #  Always Battle Royale
        await functional_battle_royale(
            ad['functional_addrs'], tcp_online, ad.get('region', 'BD'), ad.get('client_version', '1.132.21'),
            ad['aes_ak'], ad['iv_i'], account_id=acc_id, account_data=ad,
            account_level=int(ad.get('level', 2) or 2), group_id=group_id
        )
    except asyncio.CancelledError: raise
    except Exception as e: print_error(f"run_account_worker {label}: {e}")
    finally:
        for t in (info_task, exp_task, ping_task, cap_task):
            if t and not t.done(): t.cancel()
        for t in (info_task, exp_task, ping_task, cap_task):
            if t:
                try: await t
                except Exception: pass

async def account_loop_guest(uid, password, region_override=None, clan_override=None, group_id=None):
    while True:
        try:
            print_info(f"[LOGIN] Guest {uid}...")
            try: bot_state.update_status(str(uid), "CONNECTING")
            except Exception: pass
            ad = await process_account_uid_pass(uid, password, region_hint=region_override)
            if ad == "BANNED":
                print_error(f"[BANNED] Account {uid} permanently banned — stopping worker")
                try: bot_state.update_status(str(uid), "ERROR")
                except Exception: pass
                break
            if not ad:
                print_error(f"Login failed {uid}, retry 15s")
                try: bot_state.update_status(str(uid), "ERROR")
                except Exception: pass
                await asyncio.sleep(15); continue
            if region_override:
                ad['region'] = region_override
            if ad.get('account_id'):
                bot_state.register_account(
                    uid=str(ad['account_id']),
                    nickname=ad.get('nickname', f"Player_{ad['account_id']}"),
                    region=ad.get('region', 'BD'),
                    level=ad.get('level', 1),
                    exp=ad.get('exp', 0),
                    likes=ad.get('likes', 0),
                    token=ad.get('token'),
                    auth_uid=str(uid),
                )
            await run_account_worker(ad, uid, group_id=group_id, clan_override=clan_override)
            print_warning(f"Session end {uid}, reconnect 3s")
            await asyncio.sleep(3)
        except asyncio.CancelledError:
            print_warning(f"Worker {uid} stopped")
            try: bot_state.update_status(str(uid), "OFFLINE")
            except Exception: pass
            break
        except Exception as e:
            print_error(f"Error {uid}: {e}, retry 10s")
            await asyncio.sleep(10)

async def account_loop_token(token):
    label = token[:10]
    while True:
        try:
            ad = await process_account_token(token)
            if not ad:
                print_error("Login token fail, retry 15s")
                await asyncio.sleep(15); continue
            acc_id = str(ad['account_id'])
            await run_account_worker(ad, acc_id)
            await asyncio.sleep(3)
        except asyncio.CancelledError:
            print_warning(f"Token {label} stopped"); break
        except Exception as e:
            print_error(f"Token error: {e}, retry 10s")
            await asyncio.sleep(10)

def load_accounts():
    accounts = []
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list): accounts = data
        except Exception as e: print_error(f"load: {e}")
    if not accounts and FALLBACK_UID and FALLBACK_PASSWORD:
        accounts.append({"uid": FALLBACK_UID, "password": FALLBACK_PASSWORD})
    return accounts

# =========================== MAIN ===========================
async def main():
    global TEAM_SIZE, TEAM_BOTS, USER_GAME_UID, CLAN_ID, AUTO_JOIN_CLAN, GEN_NAME_PREFIX
    print_colored("TZR BR RANK GLORY BOT")
    loop = asyncio.get_running_loop()

    async def _ask(prompt: str) -> str:
        return (await loop.run_in_executor(None, input, prompt)).strip()

    print_info("1) Mere saath khelo   (3 bots + tum - friend request + invite)")
    print_info("2) Normal             (3 bots per isolated team: 3=1 team, 6=2 teams, 9=3 teams)")
    _mode = (await _ask("Option chuno (1/2): ")).lower()
    if _mode.startswith("1") or "mere" in _mode or "me" == _mode:
        TEAM_SIZE = 4
        TEAM_BOTS = 3
        USER_GAME_UID = await _ask("Apna game UID do: ")
        if not USER_GAME_UID.isdigit():
            print_warning("UID sahi nahi - normal mode (3 bots per team)")
            TEAM_SIZE, TEAM_BOTS, USER_GAME_UID = 3, 3, ""
        else:
            print_success(f"[MODE] 3 bots + captain {USER_GAME_UID}")
            print_info("[i] 3 bots ko friend request bhejo - wo auto-accept karenge")
    else:
        TEAM_SIZE = 3
        TEAM_BOTS = 3
        print_success("[MODE] normal - 3 bots per isolated team")
    _clan = await _ask("Clan UID (khali = skip): ")
    if _clan.isdigit():
        CLAN_ID, AUTO_JOIN_CLAN = _clan, True
        print_success(f"[CLAN] clan {_clan} set - sab bots join karenge")
    print_info(f"Match interval: {START_MATCH_INTERVAL}s | Offline: {NEW_MATCH_DELAY}s")
    print_info("Mode: BATTLE ROYALE ONLY")
    print_info(f"GLORY counter resumed: {GLORY_COUNT}")

    #  accounts ensure - kam hain to TZR guest banao
    _accs = load_accounts()
    if len(_accs) < TEAM_BOTS:
        _need = TEAM_BOTS - len(_accs)
        _pfx = await _ask("Bot naam prefix (khali = TZR_): ")
        if _pfx:
            GEN_NAME_PREFIX = _pfx if _pfx.endswith("_") else _pfx + "_"
        print_info(f"[GEN] accounts {len(_accs)}/{TEAM_BOTS} - {_need} naye {GEN_NAME_PREFIX}xxxx accounts ban rahe...")
        try:
            _gen = await auto_generate_accounts(_need)
            print_success(f"[GEN] {_gen}/{_need} accounts save hue")
        except Exception as _ge:
            print_warning(f"[GEN] fail: {_ge}")
    _accs = load_accounts()
    if USER_GAME_UID:
        _accs = _accs[:TEAM_BOTS]



    async def on_account_added(data):
        if "token" in data and data["token"]:
            t = str(data["token"]).strip()
            task = asyncio.create_task(account_loop_token(t))
            bot_state.account_workers[t[:10]] = task
        elif "uid" in data and "password" in data:
            u = str(data["uid"]).strip(); p = str(data["password"]).strip()
            task = asyncio.create_task(account_loop_guest(u, p))
            bot_state.account_workers[u] = task

    async def on_refresh_account(uid):
        await refresh_account_profile(uid)

    try:
        bot_state.refresh_callbacks["on_account_added"] = on_account_added
        bot_state.refresh_callbacks["on_refresh_account"] = on_refresh_account
    except Exception: pass

    if not _accs:
        print_warning(f"No accounts in {ACCOUNTS_FILE}.")
    else:
        _team_cnt = max(1, (len(_accs) + TEAM_BOTS - 1) // TEAM_BOTS)
        print_success(f"[BOOT] Found {len(_accs)} account(s) -> Launching {_team_cnt} isolated team(s) ({TEAM_BOTS} per team)")
    for idx, acc in enumerate(_accs):
        _gid = f"squad_{(idx // TEAM_BOTS) + 1}"
        if acc.get("token"):
            t = asyncio.create_task(account_loop_token(acc["token"]))
            bot_state.account_workers[acc["token"][:10]] = t
        elif acc.get("uid") and acc.get("password"):
            u = str(acc["uid"])
            t = asyncio.create_task(account_loop_guest(u, acc["password"], group_id=_gid))
            bot_state.account_workers[u] = t

    try:
        while True: await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        print_warning("Shutting down...")
        for t in list(bot_state.account_workers.values()): t.cancel()
        await asyncio.gather(*bot_state.account_workers.values(), return_exceptions=True)
        print_success("Closed.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("stopped")