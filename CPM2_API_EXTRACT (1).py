"""CPM2-related source extract from cpm_tool_bot_fixed.py.
Prepared for code review. Not a standalone API server or guaranteed-working client.
Embedded API keys and user credentials have been redacted.
"""


# --- Original source lines 40-51 ---

    import aiohttp
    return aiohttp


# ═══════════════════════════════════════════
#  🔐 ES3 ENCRYPTION  (CPM1 & CPM2 file tools)
# ═══════════════════════════════════════════

import io as _io
import zipfile as _zipfile
import gzip as _gzip
import warnings as _warnings

# --- Original source lines 64-75 ---


_warnings.filterwarnings('ignore')

# Firebase API keys
_CPM1_API_KEY = "<REDACTED_FIREBASE_API_KEY>"
_CPM2_API_KEY = "<REDACTED_FIREBASE_API_KEY>"

# Per-user ES3 state (file bytes, names, step, etc.)
_es3_user_data: dict = {}


def _es3_decrypt(file_data: bytes, key_str: str) -> bytes:

# --- Original source lines 3729-3740 ---

# ═══════════════════════════════════════════

def games_kb(uid=0):
    rows = [
        [InlineKeyboardButton(text="🚗 CPM 1", callback_data="game_cpm1"),
         InlineKeyboardButton(text="🏎 CPM 2", callback_data="game_cpm2")],
    ]
    rows.append([InlineKeyboardButton(text="🎁 Giveaway", callback_data="gw_menu")])
    rows.extend(_panel_rows())
    rows.append([InlineKeyboardButton(text="🔑 Redeem Key", callback_data="key_redeem")])
    if has_admin(uid, "moderator"):
        rows.append([InlineKeyboardButton(text="👑 Admin Panel", callback_data="admin_menu")])

# --- Original source lines 3784-3799 ---






# ── CPM2 menu keyboard ─────────────────────
def _cpm2_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔑 Gen CPM2 ES3 Key",    callback_data="cpm2_key_gen")],
        [InlineKeyboardButton(text="🔄 CPM1 → CPM2 Transfer", callback_data="cpm2_transfer")],
        [InlineKeyboardButton(text="◂ Games",                 callback_data="game_menu")],
    ])


# ── CPM1 ES3 TOOLS menu ────────────────────
def _cpm1_es3_menu_kb():

# --- Original source lines 3832-3853 ---

class SES3(StatesGroup):
    # CPM1 key gen
    cpm1_key_file     = State()
    cpm1_key_email    = State()
    cpm1_key_password = State()
    # CPM2 key gen
    cpm2_key_file     = State()
    cpm2_key_email    = State()
    cpm2_key_password = State()
    # CPM1 → CPM2 transfer
    transfer_cpm1_file     = State()
    transfer_cpm1_email    = State()
    transfer_cpm1_password = State()
    transfer_cpm2_file     = State()
    transfer_cpm2_email    = State()
    transfer_cpm2_password = State()
    # ES3 file ops (km reset, bumpers, unlocks)
    es3_file      = State()
    es3_key_input = State()


def _es3_back_kb(dest="cpm1_es3_tools"):

# --- Original source lines 3910-3990 ---

        f"\n\n  🔑 Your key:\n\n  <code>{key}</code>",
        reply_markup=_es3_back_kb()
    )


# ── CPM2 ES3 KEY GEN ──────────────────────

@rt.callback_query(F.data == "cpm2_key_gen")
async def cb_cpm2_key_gen(cb: CallbackQuery, state: FSMContext):
    err = _game_gate(cb.from_user.id)
    if err: await cb.answer(err, show_alert=True); return
    if not HAS_ES3_CRYPTO: await cb.answer("✗ pycryptodome not installed.", show_alert=True); return
    await state.set_state(SES3.cpm2_key_file)
    try:
        await cb.message.edit_text(
            hdr("🔑", "𝗖𝗣𝗠𝟮  𝗘𝗦𝟯  𝗞𝗘𝗬") +
            "\n\n  📁 Send your CPM2 ES3 file:",
            reply_markup=_es3_back_kb("game_cpm2")
        )
    except Exception: pass
    await cb.answer()


@rt.message(SES3.cpm2_key_file, F.document)
async def p_cpm2_key_file(msg: Message, state: FSMContext):
    file_info = await bot.get_file(msg.document.file_id)
    data = await bot.download_file(file_info.file_path)
    await state.update_data(
        cpm2_key_bytes=data.read(),
        cpm2_key_filename=msg.document.file_name or "cpm2.es3"
    )
    await state.set_state(SES3.cpm2_key_email)
    await msg.answer("  📧 Enter your CPM2 email:", reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.cpm2_key_email)
async def p_cpm2_key_email(msg: Message, state: FSMContext):
    await state.update_data(cpm2_key_email=msg.text.strip())
    await state.set_state(SES3.cpm2_key_password)
    await msg.answer("  🔐 Enter your CPM2 password:", reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.cpm2_key_password)
async def p_cpm2_key_password(msg: Message, state: FSMContext):
    await _del_msg(msg)
    d = await state.get_data()
    await state.clear()
    m = await msg.answer("  ⏳ Logging in to CPM2…")
    token, local_id = await asyncio.to_thread(
        _es3_login, d["cpm2_key_email"], msg.text.strip(), _CPM2_API_KEY)
    if not token:
        await m.edit_text("  ❌ CPM2 login failed. Check email/password.",
                          reply_markup=_es3_back_kb("game_cpm2"))
        return
    key = _es3_key_from_file(d["cpm2_key_filename"], local_id)
    await m.edit_text(
        hdr("✅", "𝗖𝗣𝗠𝟮  𝗘𝗦𝟯  𝗞𝗘𝗬") +
        f"\n\n  🔑 Your key:\n\n  <code>{key}</code>",
        reply_markup=_es3_back_kb("game_cpm2")
    )


# ── CPM1 → CPM2 TRANSFER ──────────────────

@rt.callback_query(F.data == "cpm2_transfer")
async def cb_cpm2_transfer(cb: CallbackQuery, state: FSMContext):
    err = _game_gate(cb.from_user.id)
    if err: await cb.answer(err, show_alert=True); return
    if not HAS_ES3_CRYPTO: await cb.answer("✗ pycryptodome not installed.", show_alert=True); return
    await state.set_state(SES3.transfer_cpm1_file)
    try:
        await cb.message.edit_text(
            hdr("🔄", "𝗖𝗣𝗠𝟭  →  𝗖𝗣𝗠𝟮  𝗧𝗥𝗔𝗡𝗦𝗙𝗘𝗥") +
            "\n\n  Step 1/6 — 📁 Send your CPM1 ES3 save file:",
            reply_markup=_es3_back_kb("game_cpm2")
        )
    except Exception: pass
    await cb.answer()


@rt.message(SES3.transfer_cpm1_file, F.document)

# --- Original source lines 3995-4083 ---

        t_cpm1_bytes=data.read(),
        t_cpm1_filename=msg.document.file_name or "cpm1.es3"
    )
    await state.set_state(SES3.transfer_cpm1_email)
    await msg.answer("  Step 2/6 — 📧 Enter your CPM1 email:",
                     reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.transfer_cpm1_email)
async def p_transfer_cpm1_email(msg: Message, state: FSMContext):
    await state.update_data(t_cpm1_email=msg.text.strip())
    await state.set_state(SES3.transfer_cpm1_password)
    await msg.answer("  Step 3/6 — 🔐 Enter your CPM1 password:",
                     reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.transfer_cpm1_password)
async def p_transfer_cpm1_password(msg: Message, state: FSMContext):
    await _del_msg(msg)
    await state.update_data(t_cpm1_password=msg.text.strip())
    await state.set_state(SES3.transfer_cpm2_file)
    await msg.answer("  Step 4/6 — 📁 Send an empty CPM2 ES3 save file:",
                     reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.transfer_cpm2_file, F.document)
async def p_transfer_cpm2_file(msg: Message, state: FSMContext):
    file_info = await bot.get_file(msg.document.file_id)
    data = await bot.download_file(file_info.file_path)
    await state.update_data(
        t_cpm2_bytes=data.read(),
        t_cpm2_filename=msg.document.file_name or "cpm2.es3"
    )
    await state.set_state(SES3.transfer_cpm2_email)
    await msg.answer("  Step 5/6 — 📧 Enter your CPM2 email:",
                     reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.transfer_cpm2_email)
async def p_transfer_cpm2_email(msg: Message, state: FSMContext):
    await state.update_data(t_cpm2_email=msg.text.strip())
    await state.set_state(SES3.transfer_cpm2_password)
    await msg.answer("  Step 6/6 — 🔐 Enter your CPM2 password:",
                     reply_markup=_es3_back_kb("game_cpm2"))


@rt.message(SES3.transfer_cpm2_password)
async def p_transfer_cpm2_password(msg: Message, state: FSMContext):
    await _del_msg(msg)
    d = await state.get_data()
    pw2 = msg.text.strip()
    await state.clear()
    m = await msg.answer("  ⏳ Logging in to CPM1…")

    def _do_transfer():
        token1, lid1 = _es3_login(d["t_cpm1_email"], d["t_cpm1_password"], _CPM1_API_KEY)
        if not token1:
            return None, "CPM1 login failed"
        key1 = _es3_key_from_file(d["t_cpm1_filename"], lid1)
        token2, lid2 = _es3_login(d["t_cpm2_email"], pw2, _CPM2_API_KEY)
        if not token2:
            return None, "CPM2 login failed"
        key2 = _es3_key_from_file(d["t_cpm2_filename"], lid2)
        try:
            decrypted = _es3_decrypt(d["t_cpm1_bytes"], key1)
            cpm1_data = json.loads(decrypted.decode("utf-8"))
            encrypted = _es3_encrypt(json.dumps(cpm1_data).encode("utf-8"), key2)
            return encrypted, None
        except Exception as e:
            return None, str(e)[:80]

    await m.edit_text("  ⏳ Processing transfer…")
    result_bytes, error = await asyncio.to_thread(_do_transfer)
    if error:
        await m.edit_text(f"  ❌ Transfer failed: {error}",
                          reply_markup=_es3_back_kb("game_cpm2"))
        return
    from aiogram.types import BufferedInputFile as _BIF
    await m.delete()
    await msg.answer_document(
        _BIF(result_bytes, filename=d["t_cpm2_filename"]),
        caption="  ✅ <b>Transfer complete!</b> Import this file into CPM2.",
        reply_markup=_es3_back_kb("game_cpm2")
    )


# ── CPM1 ES3 FILE OPERATIONS (km reset, bumpers, unlocks) ──

_ES3_OPS = {

# --- Original source lines 4193-4204 ---

#  🚀 /start
# ═══════════════════════════════════════════

# ═══════════════════════════════════════════
#  🔧 CPM1 FIX BRIDGE (WOOF proven methods)
#  Layout/buttons/token/source/owner/CPM2/giveaway/access/panel
#  and CLOTHES are untouched. Only broken CPM1 paths delegate
#  to the bundled cpm1_core/cpm1_clone engine.
# ═══════════════════════════════════════════
try:
    import cpm1_clone as _woof
except Exception as _woof_err:  # engine files must sit next to this file

# --- Original source lines 7684-7695 ---





# ═══════════════════════════════════════════
#  🚀 EXTRA TOOLS · CPM1 + CPM2 ENGINE + VINYL
# ═══════════════════════════════════════════
import math as _math_x

SOURCE_ACCOUNT = ('faraonemogupaffnemozepremalasi@gmail.com', 'aki123')

def login_source_account():

# --- Original source lines 7746-7757 ---

    except Exception as e:
        return {"ok": False, "message": str(e)[:120]}


FIFTY_M_CF = 'https://europe-west1-cpm-2-7cea1.cloudfunctions.net'
CPM2_API_KEY = 'AIzaSyCQDz9rgjgmvmFkvVfmvr2-7fT4tfrzRRQ'
_C2_CF = 'https://europe-west1-cpm-2-7cea1.cloudfunctions.net'
_C2_OG = 'https://cpm-2.ogames.kz/api'
_C2_OG_KEY = '320b93f3e7f4410aa52ce24da363ad04'
_C2_BUNDLE = 'com.olzhas.carparking.multyplayer2'
_C2_UA = 'UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)'
_C2_HASH = 'F05A72840B40DC4FAADF539C5E38062527AE6422'

# --- Original source lines 7792-7803 ---

            return None
    return None

def c2_login_sync(email, password):
    try:
        r = http_session.post("https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=" + CPM2_API_KEY,
                              json={"email": email, "password": password, "returnSecureToken": True}, timeout=20)
        j = r.json()
        if "idToken" in j: return {"ok": True, "token": j["idToken"], "uid": j["localId"]}
        return {"ok": False, "message": j.get("error", {}).get("message", "login failed")}
    except Exception as e:
        return {"ok": False, "message": str(e)[:100]}

# --- Original source lines 7985-8009 ---


def c2_change_email(email, pw, new_email):
    a = c2_login_sync(email, pw)
    if not a.get("ok"): return {"ok": False, "message": "Login failed"}
    try:
        r = http_session.post("https://identitytoolkit.googleapis.com/v1/accounts:update?key=" + CPM2_API_KEY,
                              json={"idToken": a["token"], "email": new_email, "returnSecureToken": True}, timeout=20)
        j = r.json()
        if j.get("email"): return {"ok": True, "message": "Email changed to %s" % new_email}
        return {"ok": False, "message": str(j.get("error", {}).get("message", "failed"))[:90]}
    except Exception as e:
        return {"ok": False, "message": str(e)[:90]}

def c2_change_password(email, pw, new_pw):
    a = c2_login_sync(email, pw)
    if not a.get("ok"): return {"ok": False, "message": "Login failed"}
    if len(new_pw) < 6: return {"ok": False, "message": "Password min 6 chars"}
    try:
        r = http_session.post("https://identitytoolkit.googleapis.com/v1/accounts:update?key=" + CPM2_API_KEY,
                              json={"idToken": a["token"], "password": new_pw, "returnSecureToken": True}, timeout=20)
        j = r.json()
        if j.get("idToken"): return {"ok": True, "message": "Password changed"}
        return {"ok": False, "message": str(j.get("error", {}).get("message", "failed"))[:90]}
    except Exception as e:
        return {"ok": False, "message": str(e)[:90]}

# --- Original source lines 8018-8029 ---

    except Exception: pass
    return None

def farm_login(email, pw):
    try:
        r = http_session.post("https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=" + CPM2_API_KEY,
                              json={"email": email, "password": pw, "returnSecureToken": True}, timeout=20)
        d = r.json()
        if "idToken" in d: return {"token": d["idToken"], "uid": d["localId"]}
    except Exception: pass
    return None


# --- Original source lines 8192-8213 ---

except Exception:
    pass
import types as _vtypes

CPM1_API_KEY = "AIzaSyBW1ZbMiUeDZHYUO2bY8Bfnf5rRgrQGPTM"
CPM2_API_KEY = "AIzaSyCQDz9rgjgmvmFkvVfmvr2-7fT4tfrzRRQ"
CPM1_DATABASE_URL = "https://carparkingmultiplayer-dc1d2.firebaseio.com"
CPM1_API_BASE = "https://us-central1-carparkingmultiplayer-dc1d2.cloudfunctions.net"
CPM2_API_BASE = "https://europe-west1-cpm-2-7cea1.cloudfunctions.net"
CPM1_CARS_FUNCTION = "GetAllCars2"
CPM1_FALLBACK_BASES = ("https://europe-west1-cp-multiplayer.cloudfunctions.net","https://us-central1-cp-multiplayer.cloudfunctions.net")
CPM2_CARS_FUNCTION_CANDIDATES = ("GetAllCars24_1","GetAllCars23_1","GetAllCars22_1","GetAllCars21_1","GetAllCars20_2")
CPM2_SAVE_CAR_FUNCTION = "SaveCar22_1"
CPM2_SAVE_CAR_FUNCTION_CANDIDATES = ("SaveCar24_1","SaveCar23_1","SaveCar22_1","SaveCar21_1","SaveCar20_2")
CPM1_UNSUPPORTED_CLOUD_ERROR = "CPM1_CLOUD_UNSUPPORTED_OR_NEW_FORMAT"
VINYL_COSTS = {"inspect_cpm1": 10, "inspect_cpm2": 10, "transfer": 15, "police": 10, "airsus": 10}

# --- aiohttp -> requests shim (original async engine runs unchanged over requests) ---
class _VResp:
    def __init__(self, r):
        self._r = r; self.status = r.status_code; self.headers = r.headers
    async def __aenter__(self): return self

# --- Original source lines 8662-8679 ---

            lc = _parse_cpm1_memorypack_vinyls(rb)
            if lc: res["cars"] = lc; return res
    res["error"] = CPM1_UNSUPPORTED_CLOUD_ERROR
    return res

async def _call_cpm2_function(fn, tok, lid):
    ep = _encrypt_value(json.dumps({}), lid)
    if not ep: return False, None
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    async def do(s):
        try:
            async with s.post(f"{CPM2_API_BASE}/{fn}", json={"data": ep}, headers=h, timeout=aiohttp.ClientTimeout(total=15)) as r:
                try: b = await r.json(content_type=None)
                except: return False, None
                if r.status != 200 or not isinstance(b, dict) or "result" not in b: return False, None
            res = b.get("result")
            if isinstance(res, str):
                try: res = json.loads(res)

# --- Original source lines 8683-8699 ---

    shared = _balance_http_session.get()
    if shared: return await do(shared)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as own:
        return await do(own)

async def _call_cpm2_payload(fn, tok, payload, session):
    global _save_car_function_name
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    async def try_ep(fnc):
        try:
            async with session.post(f"{CPM2_API_BASE}/{fnc}", json={"data": payload}, headers=h, timeout=aiohttp.ClientTimeout(total=20)) as r:
                text = await r.text()
                log.info(f"[SaveCar] {fnc} → {r.status} — {text[:180]}")
                if r.status == 404: return None
                try: body = json.loads(text)
                except: return False, {"_raw": text[:300], "_status": r.status}
                if r.status != 200: return False, {"_raw": text[:300], "_status": r.status, "_body": body}

# --- Original source lines 8711-8722 ---

            log.error(f"[SaveCar] {fnc} exception: {ex}")
            return False, {"_exception": str(ex)}
    if _save_car_function_name:
        r = await try_ep(_save_car_function_name)
        if r is not None: return r
    for fnc in CPM2_SAVE_CAR_FUNCTION_CANDIDATES:
        if fnc == _save_car_function_name: continue
        r = await try_ep(fnc)
        if r is None: continue
        _save_car_function_name = fnc
        return r
    return False, {"_raw": "All SaveCar 404"}

# --- Original source lines 8735-8765 ---

        if nc != 1: return nc
    if res.get("success") is False: return "success=false"
    if res.get("error"): return str(res["error"])
    return None

async def _read_raw_cars_cpm2(tok, lid):
    global _cars_function_name
    if _cars_function_name:
        try:
            ok, v = await _call_cpm2_function(_cars_function_name, tok, lid)
            if ok: return v
        except: pass
    results = await asyncio.gather(*(_call_cpm2_function(n, tok, lid) for n in CPM2_CARS_FUNCTION_CANDIDATES), return_exceptions=True)
    for n, r in zip(CPM2_CARS_FUNCTION_CANDIDATES, results):
        if isinstance(r, Exception): continue
        ok, v = r
        if ok:
            _cars_function_name = n
            return v
    return None

async def _auth_vinyl(email, password, session):
    a = {}
    for i in range(3):
        a = await firebase_verify_password(email, password, api_key=CPM2_API_KEY, session=session)
        er = (a.get("error") or {}).get("message", "")
        tr = bool(a.get("error", {}).get("transient")) or any(m in er.upper() for m in ("SERVICE_UNAVAILABLE","CONNECTION_ERROR","TOO_MANY_ATTEMPTS","TIMEOUT"))
        if not tr: break
        if i < 2: await asyncio.sleep(0.35 * (2**i))
    tok = str(a.get("idToken") or ""); lid = str(a.get("localId") or "")
    ec = str((a.get("error") or {}).get("message") or "AUTH_FAILED")

# --- Original source lines 8770-8781 ---

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
            tok, lid, ae = await _auth_vinyl(email, password, s)
            if ae: res["error"] = ae; return res
            t = set_balance_session(s)
            try: v = await _read_raw_cars_cpm2(tok, lid)
            finally: reset_balance_session(t)
        if v is None: res["error"] = "CARS_UNAVAILABLE"; return res
        if isinstance(v, list) and len(v) == 0:
            res["cars"] = []
            return res
        cars = _parse_memorypack_cloud_vinyls(v, lid)

# --- Original source lines 8807-8824 ---

            if not isinstance(d.get("window_raw"), (bytes, bytearray)):
                res["error"] = f"DONOR_NO_WINDOW:{d.get('name')}"; return res
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as s:
            tok, lid, ae = await _auth_vinyl(tgt_email, tgt_pw, s)
            if ae:
                res["error"] = f"CPM2_AUTH_FAILED: {ae}"; return res
            t = set_balance_session(s)
            try:
                ep = []
                for tgt, dn in pairs:
                    pl = _encode_save_car_fields(tgt, dn, lid)
                    ok, sr = await _call_cpm2_payload(_save_car_function_name or CPM2_SAVE_CAR_FUNCTION, tok, pl, s)
                    if not ok:
                        sc = _function_error_code(sr)
                        if sc is not None: res["server_code"] = sc
                        if sc is not None: res["error"] = f"SAVE_REJECTED: {tgt.get('name')} (code={sc})"
                        else:
                            diag = ""

# --- Original source lines 8830-8841 ---

                        return res
                    res["sent"] += 1
                    ep.append((str(tgt.get("instance_id") or ""), dn.get("vinyls_raw"), dn.get("window_raw")))
                for at in range(7):
                    if at: await asyncio.sleep(float(at))
                    vv = await _read_raw_cars_cpm2(tok, lid)
                    vc = _parse_memorypack_cloud_vinyls(vv, lid)
                    if vc is None: continue
                    vm = {str(c.get("instance_id")): c for c in vc if c.get("instance_id")}
                    cnt = 0
                    for iid, dv, dw in ep:
                        x = vm.get(iid)

# --- Original source lines 8892-8915 ---

    return base64.b64encode(enc).decode("ascii")

async def execute_api_unlock(email, password, car_index, mode):
    out = {"sent": 0, "verified": 0, "total": 1, "error": "", "mode": mode}
    snap = await open_cloud_vinyl_session(email, password)
    if snap.get("error"): out["error"] = f"CPM2: {snap['error']}"; return out
    cars = snap.get("cars") or []
    target = next((c for c in cars if c.get("index") == car_index), None)
    if not target: out["error"] = "Car not found"; return out
    if not target.get("transferable"): out["error"] = "Car not accessible"; return out
    if not isinstance(target.get("style_fields"), dict): out["error"] = "Style missing"; return out
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45)) as s:
            tok, lid, err = await _auth_vinyl(email, password, s)
            if err: out["error"] = f"Auth: {err}"; return out
            try: pl = _encode_unlock_payload(target, lid, mode)
            except Exception as ee: out["error"] = f"Encode: {ee}"; return out
            ok, sr = await _call_cpm2_payload(_save_car_function_name or CPM2_SAVE_CAR_FUNCTION, tok, pl, s)
            if not ok:
                code = _function_error_code(sr)
                if code is None and isinstance(sr, dict):
                    if "_raw" in sr: diag = f"HTTP {sr.get('_status')}: {sr['_raw'][:180]}"
                    elif "_exception" in sr: diag = f"Exc: {sr['_exception'][:180]}"
                    elif "_body" in sr: diag = f"Body: {str(sr['_body'])[:180]}"

# --- Original source lines 8919-8930 ---

                return out
            out["sent"] = 1
            expected = str(target.get("instance_id"))
            for at in range(5):
                if at: await asyncio.sleep(float(at))
                vv = await _read_raw_cars_cpm2(tok, lid)
                vc = _parse_memorypack_cloud_vinyls(vv, lid)
                if vc is None: continue
                for c in vc:
                    if str(c.get("instance_id")) != expected: continue
                    st = c.get("style_fields", {})
                    if not isinstance(st, dict) or 5 not in st: continue

# --- Original source lines 8948-8967 ---

# STARS HANDLERS
# ==========================================================


# ================================================================
#  CPM2 VINYL TRANSFER - FLASK ENDPOINTS
# ================================================================
VINYL_SESS = {}

def _vrun(coro):
    return _vx_asyncio.run(coro)

async def firebase_verify_cpm2_password(email, password):
    """CPM2 login - proveren sync engine (FLANKER)."""
    r = c2_login_sync(email, password)
    if r.get("ok"):
        return {"idToken": r["token"], "localId": r["uid"]}
    return {"error": {"message": str(r.get("message", "AUTH_FAILED"))[:90]}}

# ---------------- SINHRONI CLOUD READERI (zamena za shim - provereno radi) ----------------

# --- Original source lines 9021-9032 ---

        return res
    token, lid = lg["token"], lg["uid"]
    payload = _encrypt_value(json.dumps({}), lid)
    h = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    v = None
    for fn in CPM2_CARS_FUNCTION_CANDIDATES:
        try:
            r = http_session.post(FIFTY_M_CF + "/" + fn, json={"data": payload}, headers=h, timeout=20)
            if r.status_code == 404: continue
            j = r.json()
            if "result" not in j: continue
            v = j["result"]

# --- Original source lines 9050-9061 ---

    res["cars"] = [{**c, "name": names.get(str(c["id"]), "Car " + str(c["id"]))} for c in cars]
    return res

def _c2_save_payload_sync(token, payload_str):
    h = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    for fn in CPM2_SAVE_CAR_FUNCTION_CANDIDATES:
        try:
            r = http_session.post(FIFTY_M_CF + "/" + fn, json={"data": payload_str}, headers=h, timeout=20)
            if r.status_code == 404: continue
            try:
                j = r.json()
            except Exception:

# --- Original source lines 9081-9092 ---

                res["error"] = "DONOR_NO_VINYLS:" + str(d.get("name")); return res
            if not isinstance(d.get("window_raw"), (bytes, bytearray)):
                res["error"] = "DONOR_NO_WINDOW:" + str(d.get("name")); return res
        a = c2_login_sync(tgt_email, tgt_pw)
        if not a.get("ok"):
            res["error"] = "CPM2_AUTH_FAILED: " + str(a.get("message", ""))[:60]; return res
        token, lid = a["token"], a["uid"]
        ep = []
        for tgt, dn in pairs:
            pl = _encode_save_car_fields(tgt, dn, lid)
            ok, sr = _c2_save_payload_sync(token, pl)
            if not ok:

# --- Original source lines 9134-9145 ---

_EMBEDDED_CAR_NAMES = {'1': 'BMW 135I', '2': 'VW scirocco', '3': 'BMW M5 2015', '5': 'Chevy camaro', '6': 'subaru brz', '7': 'lexus lfa', '8': 'infinity g36', '9': 'subie stinkeye', '10': 'Ferrari f12', '11': 'r34 skyline', '12': 'Evo 10', '13': 'ek9', '14': 'gtr r35', '15': 'audi rs4', '17': 'merc c63', '18': 'lambo huracan', '19': 'merc amg gtr', '20': 'audi tt', '21': 'jeep Wrangler', '22': 'BMW m6', '23': 'Hyundai Veloster', '24': 'Porsche panamera', '25': 'Bugatti Veyron', '28': 'Porsche Cayenne', '29': 'Honda Fn2', '30': "BMW M5 99's", '31': "BMW M5 05's", '32': 'Koenigsegg Agera', '35': 'Ford mustang shelby gt500', '37': 'Ford transit', '39': "Dodge Charger 70's", '40': 'Corvette c7', '41': 'McLaren P1', '42': 'Lambo Aventador', '43': 'Lexuc is300', '44': 'Lambo Veneno', '45': "BMW M5 97's", '47': 'S2000', '48': 'RX8', '49': 'Mk4 supra', '51': 'old Ferrari', '53': 'hakosuka gtr r31', '54': "BMW M5 80'S", '55': 'Hummer H1', '56': 'BMW M3 e93', '57': 'Cadillac CTS V', '58': 'Ferrari 458', '59': 'Smart fourtwo', '60': 'Cadillac Escalade', '61': 'Mercedes E series or idk', '62': 'Dodge Charger', '65': 'Lambo Gallardo', '66': 'Chrysler 300c', '70': 'Scania Truck', '74': 'Peugeot 308', '76': 'BMW Z4', '77': 'Mini Cooper', '81': 'Subaru Hawkeye', '82': 'Evo 8', '85': 'Ford Ranger', '86': 'BMW X5', '87': 'Mercedes C series or idk', '88': 'Iconic Bmw M3', '89': 'Hudson Hornet', '99': 'LADA', '100': 'idk car russian car', '101': 'Ford Trailer', '102': 'another russian car', '103': 'BMW M4 f82', '104': 'BMW M5 F90', '105': 'Dodge Challenger', '106': 'Old Mercedes e series or idk', '107': 'Audi R8 V10 old', '108': 'Audi quattro', '109': 'Porsche 911 991', '110': 'Range Rover SVR', '111': 'New nsx', '112': 'Mercedes e or c class idk', '113': 'Golf r mk7', '114': 'Mercedes e or s class idk', '115': 'Audi R8 V10 plus New', '116': 'Mustang 5.0', '117': 'Audi s7', '118': 'BMW X6', '119': 'Hummer Military', '120': 'Toyota Camry', '121': 'Toyota lc200', '123': 'Mercedes gle', '124': 'rolls Royce wraith', '125': 'Lambo Urus', '126': 'Gmc Sierra', '127': 'BMW M2', '128': 'Nissan S15', '129': 'Rx7', '130': 'Ford Gt', '131': 'Nissan 240sx', '132': 'another Russian car', '133': 'Myvi Perodua m600', '134': 'toyota chaser', '135': 'audi rs6', '136': 'Mercedes e or c or s class', '137': 'Honda fd2', '138': 'BMW i8', '139': 'Ford crown Victoria', '140': 'Toyota Ae86', '141': 'Dodge Viper', '142': 'Mercedes c63', '143': 'Mercedes g63 new', '145': 'Nissan 350z', '146': 'another Russian car', '147': 'Honda fk8', '148': 'Fastback mustang', '149': 'oldies car', '150': 'supra mk5', '151': 'toyota velfire', '152': 'another russian car', '153': 'BMW M4 G82', '154': 'Toyota Hilux', '155': 'old f1', '156': 'r32 gtr', '157': 'golf r mk5 or 4', '158': 'mazda mx5', '159': 'Lambo SVJ', '160': 'Old Dodge Challenger', '161': 'jeep Cherokee', '162': 'McLaren 720s', '163': 'Mercedes convertible', '164': 'Dune buggy', '165': 'new f1', '166': 'Corvette c8', '167': 'Dodge Ram', '168': 'Bentley Continental', '169': 'Ford Explorer', '170': 'Peterbilt truck', '171': 'Another Scania truck', '172': 'Rolls Royce Cullinan', '173': 'Mercedes e or c class idk', '175': 'Mercedes e or c class idk', '176': 'Chevy pickup', '177': 'Nissan s13', '178': 'Bugatti Chiron SS', '179': 'idk maybe chevy', '180': 'another chevy pickup', '181': 'ford mustang old', '182': 'Drift truck hoonicorn', '183': 'Drift mustang', '184': 'Mitsubishi Eclipse', '185': 'Chevy Impala', '186': 'Astro Van', '187': 'Mazda Miata', '188': 'Porsche Gt3rs', '189': 'Ford Raptor', '190': 'Peugeot', '191': 'Bus 1', '192': 'Ram Trx', '193': 'M3 Touring', '194': 'Mercedes Slr', '195': 'Bus 2', '196': 'dodge old charger', '197': 'VW microbus', '198': 'Koenigsegg Jesko', '199': 'Corvette C6', '200': 'Dodge Durango', '201': 'Mercedes Clk gtr', '202': 'Pagani Zonda', '204': 'Mercede Van', '205': 'Porsche rwb', '206': 'Alfa Romeo Giulia', '207': 'Porsche Le mans', '208': 'Ford Bronco', '209': 'Lexus is300 2009', '210': 'Corvette C5', '211': 'Audi Rs7', '212': '6x6 Mercedes g63', '213': 'Nissan R33', '214': 'Toyota Chaser mk2', '215': 'Chevy Tahoe', '216': 'McLaren Senna', '217': 'BMW X7', '218': 'Toyota Crown', '219': 'VW Passat', '220': 'Fairlady Z', '221': 'Old nsx', '222': 'Porsche 918', '223': 'DMC delorean', '224': 'Subaru Raptor eye', '225': 'Honda Delsol', '226': 'Fiat van', '227': 'Amg One', '228': 'Audi Rs2', '229': 'Ferrari F40', '230': 'Land Rover', '231': 'Toyota lc250 old', '232': 'Kia Stinger', '233': 'BMW i7', '234': 'Newer Austin Martin', '235': 'Newer Mustang', '236': 'RV', '237': 'Semi Truck', '238': 'Newer BMW M5', '239': 'New Escalade', '240': 'Ford focus', '241': 'La Ferrari', '242': 'Newer Camaro', '243': 'Jeep gladiator', '244': 'Newer Land Rover', '245': 'Toyota GR Yaris', '248': 'Newer Russian Car', '249': 'New Maybach', '250': 'Porsche Carrera GT', '252': 'newer bmw', '257': 'M2', '258': 'Mercedes', '261': 'new truck', '264': 'new Camry'}

def _orig_load_car_names():
    try:
        import pathlib as _pl
        for _p in (_pl.Path(__file__).with_name("cpm2_car_names.json"),):
            if _p.is_file():
                _d = json.loads(_p.read_text(encoding="utf-8"))
                if isinstance(_d, dict) and _d:
                    return _d
    except Exception:
        pass

# --- Original source lines 9151-9180 ---



CAR_NAMES = _load_car_names()

def _c12_transfer_sync(se, sp, te, tp, pick_indices):
    """CPM1 -> CPM2 vinyl transfer. Returns (ok, text)."""
    src = _c1_cloud_read_sync(se, sp)
    if src.get("error"): return False, "CPM1: " + str(src["error"])[:120]
    tgt = _c2_cloud_read_sync(te, tp)
    if tgt.get("error"): return False, "CPM2: " + str(tgt["error"])[:120]
    tmap = {}
    for c in (tgt.get("cars") or []):
        if c.get("transferable") and c.get("instance_raw"):
            tmap.setdefault(int(c["id"]), []).append(c)
    pairs, skipped = [], []
    for idx in pick_indices:
        donor = None
        for c in (src.get("cars") or []):
            if int(c.get("index")) == int(idx): donor = c; break
        if not donor: skipped.append("idx %s not found" % idx); continue
        if not isinstance(donor.get("vinyls_raw"), (bytes, bytearray)) or len(donor.get("vinyls_raw") or b"") == 0:
            skipped.append("%s: no vinyls" % donor.get("name")); continue
        tgts = tmap.get(int(donor["id"]), [])
        if not tgts: skipped.append("%s: not in CPM2 garage" % donor.get("name")); continue
        for t in tgts: pairs.append((t, donor))
    if not pairs: return False, "No matching cars. " + "; ".join(skipped)[:200]
    res = {"sent": 0, "verified": 0, "error": ""}
    _save_and_verify_pairs_sync(pairs, te, tp, res)
    ok = int(res.get("verified", 0)) > 0
    txt = "Pairs: %d | Sent: %s / Verified: %s" % (len(pairs), res.get("sent", 0), res.get("verified", 0))

# --- Original source lines 9466-9498 ---

        [InlineKeyboardButton(text="📦 Multi Clone", callback_data="menu_multi")],
        [InlineKeyboardButton(text="◂ Back", callback_data="back_home")],
    ])


def K_cpm2(uid):
    s = sess2.get(uid)
    rows = []
    if not s:
        rows.append([InlineKeyboardButton(text="🔐 CPM2 Login", callback_data="c2_login"),
                     InlineKeyboardButton(text="📝 CPM2 Register", callback_data="c2_reg")])
    else:
        rows.append([InlineKeyboardButton(text="ℹ️ Account Info", callback_data="c2_info"),
                     InlineKeyboardButton(text="🔄 Refresh Session", callback_data="c2_refresh")])
        rows.append([InlineKeyboardButton(text="👑 King Rank", callback_data="c2_king"),
                     InlineKeyboardButton(text="💰 Money 50M", callback_data="c2_money")])
        rows.append([InlineKeyboardButton(text="🔓 Full Unlock", callback_data="c2_unlock"),
                     InlineKeyboardButton(text="🎁 Daily Reward", callback_data="c2_daily")])
        rows.append([InlineKeyboardButton(text="✏️ Change Name", callback_data="c2_name"),
                     InlineKeyboardButton(text="📧 Change Email", callback_data="c2_email"),
                     InlineKeyboardButton(text="🔑 Change Pass", callback_data="c2_pass")])
        rows.append([InlineKeyboardButton(text="🚪 CPM2 Logout", callback_data="c2_logout")])
    rows.append([InlineKeyboardButton(text="🎨 Inspect Vinyls", callback_data="c2_vinspect"),
                 InlineKeyboardButton(text="🔁 Vinyl Transfer", callback_data="c2_vtr")])
    rows.append([InlineKeyboardButton(text="🚨 Police Unlock", callback_data="c2_police"),
                 InlineKeyboardButton(text="🪁 Air Suspension", callback_data="c2_air")])
    rows.append([InlineKeyboardButton(text="🚗 CPM1 → CPM2 Vinyl", callback_data="c2_c12")])
    rows.append([InlineKeyboardButton(text="◂ Games", callback_data="game_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _run_thread(fn, *a):
    return await asyncio.to_thread(fn, *a)

# --- Original source lines 9762-9821 ---

        await _bulk_runner(msg, action, pp[0], count, pp[2], pp[3])
    else:
        await _bulk_runner(msg, action, pp[0], count, pp[2])


# ── CPM2 ────────────────────────────────────

@rt.callback_query(F.data == "game_cpm2")
async def cb_game_cpm2_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    err = _gate(cb.from_user.id)
    if err: await cb.answer(err, show_alert=True); return
    uid = cb.from_user.id
    s = sess2.get(uid)
    sub = "\n  🔐 Not connected" if not s else "\n  📧 <code>%s</code>" % escape(s.get("email", ""))
    try: await cb.message.edit_text(hdr("🏎", "𝗖𝗣𝗠 𝟮  𝗧𝗢𝗢𝗟𝗦") + sub + "\n\n  King Rank · Coins · Vinyls · Police/Air",
                                    reply_markup=K_cpm2(uid))
    except Exception: pass
    await cb.answer()


@rt.callback_query(F.data == "c2_login")
async def cb_c2_login(cb: CallbackQuery, state: FSMContext):
    await state.set_state(SC2.login_email)
    try: await cb.message.edit_text(hdr("🔐", "𝗖𝗣𝗠𝟮 𝗟𝗢𝗚𝗜𝗡") + "\n\n  📧 CPM2 email:", reply_markup=K.cancel())
    except Exception: pass
    await cb.answer()


@rt.message(SC2.login_email)
async def p_c2_login_email(msg: Message, state: FSMContext):
    await state.update_data(c2e=(msg.text or "").strip()); await state.set_state(SC2.login_pass)
    await msg.answer("  🔑 CPM2 password:")


@rt.message(SC2.login_pass)
async def p_c2_login_pass(msg: Message, state: FSMContext):
    await _del_msg(msg)
    d = await state.get_data(); await state.clear()
    e, p = d.get("c2e", ""), (msg.text or "").strip()
    m = await msg.answer("  ⏳ Logging in to CPM2…")
    r = await _run_thread(c2_login_sync, e, p)
    if r.get("ok"):
        sess2[msg.from_user.id] = {"email": e, "pass": p, "token": r["token"], "uid": r["uid"]}
        await m.edit_text("  ✅ <b>CPM2 connected!</b>", reply_markup=K_cpm2(msg.from_user.id))
    else:
        await m.edit_text("  ❌ CPM2 login failed: " + escape(str(r.get("message", "?"))[:100]),
                          reply_markup=K_cpm2(msg.from_user.id))


@rt.callback_query(F.data == "c2_reg")
async def cb_c2_reg(cb: CallbackQuery, state: FSMContext):
    await state.set_state(SC2.reg_email)
    try: await cb.message.edit_text(hdr("📝", "𝗖𝗣𝗠𝟮 𝗥𝗘𝗚𝗜𝗦𝗧𝗘𝗥") + "\n\n  📧 New CPM2 email:", reply_markup=K.cancel())
    except Exception: pass
    await cb.answer()


@rt.message(SC2.reg_email)
async def p_c2_reg_email(msg: Message, state: FSMContext):

# --- Original source lines 9826-9863 ---

@rt.message(SC2.reg_pass)
async def p_c2_reg_pass(msg: Message, state: FSMContext):
    await _del_msg(msg)
    d = await state.get_data(); await state.clear()
    e, p = d.get("c2e", ""), (msg.text or "").strip()
    m = await msg.answer("  ⏳ Creating CPM2 account…")
    try:
        r = http_session.post("https://identitytoolkit.googleapis.com/v1/accounts:signUp",
                              json={"email": e, "password": p, "returnSecureToken": True},
                              params={"key": CPM2_API_KEY}, timeout=20)
        j = r.json()
        if j.get("idToken"):
            sess2[msg.from_user.id] = {"email": e, "pass": p, "token": j["idToken"], "uid": j.get("localId", "")}
            await m.edit_text("  ✅ <b>CPM2 account created!</b>", reply_markup=K_cpm2(msg.from_user.id))
        else:
            await m.edit_text("  ❌ " + escape(str(j.get("error", {}).get("message", "FAILED"))[:90]),
                              reply_markup=K_cpm2(msg.from_user.id))
    except Exception as ex:
        await m.edit_text("  ❌ " + escape(str(ex)[:100]), reply_markup=K_cpm2(msg.from_user.id))


@rt.callback_query(F.data == "c2_refresh")
async def cb_c2_refresh(cb: CallbackQuery):
    uid = cb.from_user.id
    s = sess2.get(uid)
    if not s: await cb.answer("✗ Login first.", show_alert=True); return
    await cb.answer("⏳ Refreshing…")
    r = await _run_thread(c2_login_sync, s["email"], s["pass"])
    if r.get("ok"):
        sess2[uid]["token"], sess2[uid]["uid"] = r["token"], r["uid"]
        await cb.message.edit_text(hdr("🏎", "𝗖𝗣𝗠 𝟮  𝗧𝗢𝗢𝗟𝗦") + "\n  📧 <code>%s</code>\n\n  ✅ Session refreshed" % escape(s["email"]),
                                   reply_markup=K_cpm2(uid))
    else:
        await cb.answer("❌ Refresh failed. Login again.", show_alert=True)


@rt.callback_query(F.data == "c2_info")
async def cb_c2_info(cb: CallbackQuery):

# --- Original source lines 9868-9879 ---

    coins = await _run_thread(c2_get_coins, s["token"], s["uid"])
    coins_txt = "{:,}".format(coins) if coins is not None else "unavailable"
    await cb.message.edit_text(hdr("ℹ", "𝗖𝗣𝗠𝟮 𝗔𝗖𝗖𝗢𝗨𝗡𝗧") +
                               "\n\n  📧 <code>%s</code>\n  🆔 <code>%s</code>\n  💰 Coins: <code>%s</code>" % (
                                   escape(s["email"]), escape(str(s["uid"])), coins_txt),
                               reply_markup=K_cpm2(uid))


@rt.callback_query(F.data.in_({"c2_king", "c2_money", "c2_unlock", "c2_daily"}))
async def cb_c2_actions(cb: CallbackQuery):
    uid = cb.from_user.id
    s = sess2.get(uid)

# --- Original source lines 9884-9895 ---

          "c2_daily": c2_daily_reward}[cb.data]
    await cb.answer("⏳ " + label + "…")
    m = await cb.message.edit_text("  ⏳ <b>%s</b>…" % label)
    r = await _run_thread(fn, s["email"], s["pass"])
    await result_msg(m, r.get("ok"), label + " ✔" if r.get("ok") else label + " ✗",
                     "" if r.get("ok") else r.get("message", ""), K_cpm2(uid))


_C2_CHG = {"c2_name": ("name", "new name"), "c2_email": ("email", "new email"),
           "c2_pass": ("pass", "new password (min 6 chars)")}



# --- Original source lines 9914-9983 ---

    r = await _run_thread(fn, s["email"], s["pass"], val)
    if r.get("ok"):
        if key == "email": sess2[msg.from_user.id]["email"] = val
        if key == "pass":  sess2[msg.from_user.id]["pass"] = val
    await result_msg(m, r.get("ok"), "Changed ✔" if r.get("ok") else "Failed",
                     "" if r.get("ok") else r.get("message", ""), K_cpm2(msg.from_user.id))


@rt.callback_query(F.data == "c2_logout")
async def cb_c2_logout(cb: CallbackQuery):
    sess2.pop(cb.from_user.id, None)
    await cb.answer("✅ CPM2 logged out")
    await cb_game_cpm2_menu(cb, None)


@rt.callback_query(F.data == "c2_vinspect")
async def cb_c2_vinspect(cb: CallbackQuery, state: FSMContext):
    await state.set_state(SC2.inspect)
    try: await cb.message.edit_text(hdr("🎨", "𝗜𝗡𝗦𝗣𝗘𝗖𝗧 𝗩𝗜𝗡𝗬𝗟𝗦") +
                                    "\n\n  Send <code>email password</code> of the CPM2 account:", reply_markup=K.cancel())
    except Exception: pass
    await cb.answer()


@rt.message(SC2.inspect)
async def p_c2_inspect(msg: Message, state: FSMContext):
    pp = (msg.text or "").split()
    if len(pp) < 2:
        await msg.answer("  ✗ Format: <code>email password</code>"); return
    await state.clear()
    m = await msg.answer("  ⏳ Reading garage…")
    r = await _run_thread(_vinspect, "cpm2", pp[0], " ".join(pp[1:]))
    detail = ("\n".join("  " + l for l in str(r.get("message", "")).splitlines()[:40])
              if r.get("ok") else r.get("message", ""))
    await result_msg(m, r.get("ok"), "Inspect ✔" if r.get("ok") else "Inspect ✗", detail, K_cpm2(msg.from_user.id))


@rt.callback_query(F.data == "c2_vtr")
async def cb_c2_vtr(cb: CallbackQuery, state: FSMContext):
    await state.set_state(SC2.tr_src)
    try: await cb.message.edit_text(hdr("🔁", "𝗩𝗜𝗡𝗬𝗟 𝗧𝗥𝗔𝗡𝗦𝗙𝗘𝗥") +
                                    "\n\n  1️⃣ Source (CPM2): send <code>email password</code>:", reply_markup=K.cancel())
    except Exception: pass
    await cb.answer()


@rt.message(SC2.tr_src)
async def p_c2_tr_src(msg: Message, state: FSMContext):
    pp = (msg.text or "").split()
    if len(pp) < 2: await msg.answer("  ✗ Format: <code>email password</code>"); return
    await state.update_data(vsrc=(msg.text or "").strip()); await state.set_state(SC2.tr_tgt)
    await msg.answer("  2️⃣ Target (CPM2): send <code>email password</code>:")


@rt.message(SC2.tr_tgt)
async def p_c2_tr_tgt(msg: Message, state: FSMContext):
    pp = (msg.text or "").split()
    if len(pp) < 2: await msg.answer("  ✗ Format: <code>email password</code>"); return
    d = await state.get_data(); await state.clear()
    m = await msg.answer("  ⏳ Transferring vinyls…")
    s1 = d["vsrc"].split(None, 1); s2 = (msg.text or "").strip().split(None, 1)
    r = await _run_thread(_vtransfer, s1[0], s1[1], s2[0], s2[1])
    await result_msg(m, r.get("ok"), "Vinyl Transfer ✔" if r.get("ok") else "Transfer ✗",
                     r.get("message", ""), K_cpm2(msg.from_user.id))


@rt.callback_query(F.data.in_({"c2_police", "c2_air"}))
async def cb_c2_unlocks(cb: CallbackQuery, state: FSMContext):
    mode = "police" if cb.data == "c2_police" else "air"
    await state.set_state(SC2.un_creds); await state.update_data(c2mode=mode)

# --- Original source lines 9997-10008 ---

    d = await state.get_data(); await state.clear()
    mode = d.get("c2mode", "police")
    m = await msg.answer("  ⏳ Applying %s unlock…" % mode)
    r = await _run_thread(_vunlock, pp[0], " ".join(pp[1:-1]), pp[-1], mode)
    await result_msg(m, r.get("ok"), ("%s ✔" % mode).title() if r.get("ok") else "Unlock ✗",
                     r.get("message", ""), K_cpm2(msg.from_user.id))


@rt.callback_query(F.data == "c2_c12")
async def cb_c2_c12(cb: CallbackQuery, state: FSMContext):
    await state.set_state(SC2.c12_src)
    try: await cb.message.edit_text(hdr("🚗", "𝗖𝗣𝗠𝟭 → 𝗖𝗣𝗠𝟮 𝗩𝗜𝗡𝗬𝗟") +

# --- Original source lines 10014-10038 ---

@rt.message(SC2.c12_src)
async def p_c12_src(msg: Message, state: FSMContext):
    pp = (msg.text or "").split()
    if len(pp) < 2: await msg.answer("  ✗ Format: <code>email password</code>"); return
    await state.update_data(c12s=(msg.text or "").strip()); await state.set_state(SC2.c12_tgt)
    await msg.answer("  2️⃣ Target (CPM2): send <code>email password</code>:")


@rt.message(SC2.c12_tgt)
async def p_c12_tgt(msg: Message, state: FSMContext):
    pp = (msg.text or "").split()
    if len(pp) < 2: await msg.answer("  ✗ Format: <code>email password</code>"); return
    d = await state.get_data()
    await state.update_data(c12t=(msg.text or "").strip())
    s = d["c12s"].split(None, 1)
    m = await msg.answer("  ⏳ Reading CPM1 garage…")
    snap = await _run_thread(_c1_cloud_read_sync, s[0], s[1])
    if snap.get("error"):
        await m.edit_text("  ❌ CPM1: " + escape(str(snap["error"])[:120]), reply_markup=K_cpm2(msg.from_user.id))
        await state.clear(); return
    lines = []
    for c in (snap.get("cars") or [])[:40]:
        lines.append("  [%s] %s · %s vinyls" % (c.get("index"), c.get("name"), c.get("vinyls", 0)))
    await state.set_state(SC2.c12_pick)
    await m.edit_text(hdr("🚗", "𝗖𝗣𝗠𝟭 𝗖𝗔𝗥𝗦") + "\n\n" + ("\n".join(lines) if lines else "  (no cars)") +

# --- Original source lines 10047-10064 ---

    try:
        for part in (msg.text or "").split(","):
            part = part.strip()
            if part: picks.append(int(part))
    except ValueError:
        await msg.answer("  ✗ Send indexes like <code>0,2,5</code>", reply_markup=K_cpm2(msg.from_user.id)); return
    if not picks:
        await msg.answer("  ✗ No indexes.", reply_markup=K_cpm2(msg.from_user.id)); return
    s = d["c12s"].split(None, 1); t = d["c12t"].split(None, 1)
    m = await msg.answer("  ⏳ Transferring CPM1 → CPM2…")
    ok, txt = await _run_thread(_c12_transfer_sync, s[0], s[1], t[0], t[1], picks)
    await result_msg(m, ok, "CPM1 → CPM2 ✔" if ok else "Transfer ✗", txt, K_cpm2(msg.from_user.id))


# ═══════════════════════════════════════════
#  🚀 MAIN
# ═══════════════════════════════════════════
