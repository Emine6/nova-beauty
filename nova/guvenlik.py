"""Parola özetleme, doğrulama, oturum ve rol kontrolü, hız sınırı."""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import timedelta
from collections import defaultdict, deque
from functools import wraps
from threading import Lock

from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from . import ayarlar, zaman
from .db import db
from .hatalar import hata_json

# ---------------------------------------------------------------- parola
# NFR-02: Argon2id veya bcrypt (cost >= 12). Hangisi kuruluysa o kullanılır.
# İkisi de yoksa (örn. paket kurulamayan ortam) scrypt'e düşer: scrypt de
# bellek-yoğun, güvenli bir algoritmadır ama raporda adı geçmez. Canlıya almadan
# önce `pip install bcrypt` yap; sonraki her yeni parola otomatik bcrypt olur.


def parola_hashle(parola):
    try:
        import bcrypt
        return bcrypt.hashpw(parola.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()
    except ImportError:
        pass
    try:
        from argon2 import PasswordHasher
        return PasswordHasher().hash(parola)
    except ImportError:
        pass
    return generate_password_hash(parola, method="scrypt")


def parola_dogrula(parola, hash_):
    try:
        if hash_.startswith("$2"):
            import bcrypt
            return bcrypt.checkpw(parola.encode("utf-8"), hash_.encode())
        if hash_.startswith("$argon2"):
            from argon2 import PasswordHasher
            return PasswordHasher().verify(hash_, parola)
        return check_password_hash(hash_, parola)
    except Exception:
        return False


def hash_algoritmasi():
    h = parola_hashle("x")
    return "bcrypt" if h.startswith("$2") else "argon2id" if h.startswith("$argon2") else "scrypt"


_SAHTE_HASH = generate_password_hash("sahte-parola", method="scrypt")

# ---------------------------------------------------------------- doğrulayıcılar
_EPOSTA = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def eposta_gecerli(e):
    return bool(e) and len(e) <= 120 and bool(_EPOSTA.match(e))


def telefon_normalle(t):
    """'0532 410 22 11', '+90 532 410 22 11', '5324102211' -> '05324102211'. Geçersizse None."""
    if not t:
        return None
    rakam = re.sub(r"\D", "", str(t))
    if rakam.startswith("90") and len(rakam) == 12:
        rakam = "0" + rakam[2:]
    elif len(rakam) == 10 and rakam.startswith("5"):
        rakam = "0" + rakam
    return rakam if re.fullmatch(r"05\d{9}", rakam) else None


# ---------------------------------------------------------------- hız sınırı (Bölüm 7.3)
_istekler = defaultdict(deque)
_kilit = Lock()


def hiz_siniri(anahtar, limit, pencere_sn=60):
    """Aynı anahtar (IP + uç nokta) pencere içinde limiti aşarsa True döner."""
    if not ayarlar.HIZ_SINIRI_ACIK:
        return False
    simdi = time.time()
    with _kilit:
        kuyruk = _istekler[anahtar]
        while kuyruk and simdi - kuyruk[0] > pencere_sn:
            kuyruk.popleft()
        if len(kuyruk) >= limit:
            return True
        kuyruk.append(simdi)
        return False


def sinirli(limit, pencere_sn=60):
    def dekor(f):
        @wraps(f)
        def sarmal(*a, **k):
            if hiz_siniri(f"{request.remote_addr}:{request.endpoint}", limit, pencere_sn):
                return jsonify(hata_json(429, "Çok fazla deneme yaptınız. Lütfen biraz sonra tekrar deneyin.")), 429
            return f(*a, **k)
        return sarmal
    return dekor


# ---------------------------------------------------------------- başarısız giriş kilidi (Bölüm 7.1)
_basarisiz = defaultdict(list)


def giris_kilitli_mi(kimlik):
    if not ayarlar.HIZ_SINIRI_ACIK:
        return False
    simdi = time.time()
    with _kilit:
        _basarisiz[kimlik] = [t for t in _basarisiz[kimlik] if simdi - t < ayarlar.GIRIS_KILIT_DK * 60]
        return len(_basarisiz[kimlik]) >= ayarlar.GIRIS_DENEME_SINIRI


def giris_hatasi_kaydet(kimlik):
    with _kilit:
        _basarisiz[kimlik].append(time.time())


def giris_hatalarini_sil(kimlik):
    with _kilit:
        _basarisiz.pop(kimlik, None)


# ---------------------------------------------------------------- JWT (ADR-003) — HS256, ek paket gerektirmez
def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64coz(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jwt_uret(kullanici_id, rol, oturum_id, omur_dk=None):
    simdi = int(time.time())
    yuk = {"sub": kullanici_id, "rol": rol, "sid": oturum_id, "iat": simdi,
           "exp": simdi + (omur_dk or ayarlar.ERISIM_OMRU_DK) * 60}
    baslik = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    govde = _b64(json.dumps(yuk, separators=(",", ":")).encode())
    imza = hmac.new(ayarlar.gizli_anahtar().encode(), f"{baslik}.{govde}".encode(), hashlib.sha256).digest()
    return f"{baslik}.{govde}.{_b64(imza)}"


def jwt_coz(token):
    """Geçerliyse yük sözlüğünü, imza bozuk/süresi dolmuşsa None döner."""
    try:
        baslik, govde, imza = token.split(".")
        beklenen = hmac.new(ayarlar.gizli_anahtar().encode(), f"{baslik}.{govde}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(beklenen, _b64coz(imza)):
            return None
        if json.loads(_b64coz(baslik)).get("alg") != "HS256":      # "alg: none" saldırısına karşı
            return None
        yuk = json.loads(_b64coz(govde))
        return yuk if yuk["exp"] > time.time() else None
    except Exception:
        return None


def token_ozeti(token):
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- oturum (sunucu tarafı kayıt) ve rol
def oturum_olustur(con, kullanici_id):
    """Yeni oturum satırı + refresh token üretir. (oturum_id, refresh_token) döner."""
    simdi = zaman.simdi()
    refresh = secrets.token_urlsafe(48)
    oid = con.execute(
        "INSERT INTO oturumlar (kullanici_id, refresh_token_hash, son_etkinlik_zamani, sona_erme_zamani, olusturma_tarihi) "
        "VALUES (?,?,?,?,?)",
        (kullanici_id, token_ozeti(refresh), zaman.iso(simdi),
         zaman.iso(simdi + timedelta(days=ayarlar.YENILEME_OMRU_GUN)), zaman.iso(simdi))).lastrowid
    con.execute("UPDATE kullanicilar SET son_etkinlik_zamani=? WHERE kullanici_id=?", (zaman.iso(simdi), kullanici_id))
    return oid, refresh


def _kullanici_satiri(con, kid):
    s = con.execute("""SELECT k.kullanici_id, k.ad_soyad, k.eposta, k.telefon, k.aktif_mi, r.rol_adi AS rol
                       FROM kullanicilar k JOIN roller r ON r.rol_id = k.rol_id WHERE k.kullanici_id = ?""", (kid,)).fetchone()
    return dict(s) if s else None


def oturum_gecerli_mi(o, simdi):
    """Oturum satırı iptal edilmemiş, mutlak ömrü ve 30 dk hareketsizlik süresi dolmamış olmalı."""
    return (o is not None and o["iptal_tarihi"] is None
            and zaman.ayristir_iso(o["sona_erme_zamani"]) > simdi
            and simdi - zaman.ayristir_iso(o["son_etkinlik_zamani"]) <= timedelta(minutes=ayarlar.OTURUM_SURESI_DK))


def mevcut_kullanici():
    """Authorization: Bearer <JWT> başlığından kullanıcıyı çözer. JWT tek başına yetmez (Bölüm 7.1):
    sunucudaki oturum kaydı iptal edilmemiş ve son 30 dk içinde etkin olmalıdır."""
    if "kullanici" in g:
        return g.kullanici
    baslik = request.headers.get("Authorization", "")
    if not baslik.startswith("Bearer "):
        return None
    yuk = jwt_coz(baslik[7:].strip())
    if not yuk:
        return None
    con, simdi = db(), zaman.simdi()
    o = con.execute("SELECT * FROM oturumlar WHERE oturum_id = ?", (yuk.get("sid"),)).fetchone()
    if not oturum_gecerli_mi(o, simdi) or o["kullanici_id"] != yuk.get("sub"):
        return None
    kul = _kullanici_satiri(con, o["kullanici_id"])
    if not kul or not kul["aktif_mi"]:
        return None
    # hareketsizlik sayacını yenile (her istekte yazmamak için 30 sn'de bir)
    if simdi - zaman.ayristir_iso(o["son_etkinlik_zamani"]) >= timedelta(seconds=30):
        con.execute("UPDATE oturumlar SET son_etkinlik_zamani=? WHERE oturum_id=?", (zaman.iso(simdi), o["oturum_id"]))
    kul["oturum_id"] = o["oturum_id"]
    g.kullanici = kul
    return kul


def giris_gerekli(f):
    @wraps(f)
    def sarmal(*a, **k):
        if not mevcut_kullanici():
            return jsonify(hata_json(401, "Bu işlem için oturum açmalısınız.")), 401
        return f(*a, **k)
    return sarmal


def rol_gerekli(*roller):
    """Önce kimlik (401), sonra rol (403). Kaynak sahipliği ayrıca iş katmanında denetlenir (NFR-10)."""
    def dekor(f):
        @wraps(f)
        @giris_gerekli
        def sarmal(*a, **k):
            if g.kullanici["rol"] not in roller:
                return jsonify(hata_json(403, "Bu işlem için yetkiniz yok.")), 403
            return f(*a, **k)
        return sarmal
    return dekor


def denetim(islem, kaynak_turu=None, kaynak_id=None, ayrinti=None, kullanici_id=None):
    """Bölüm 7.3: kritik işlemler için denetim kaydı. Parola/token/sağlık notu yazılmaz."""
    kul = g.get("kullanici")
    try:
        db().execute(
            "INSERT INTO denetim_kayitlari (kullanici_id, islem, kaynak_turu, kaynak_id, ayrinti, ip, olusturma_tarihi) "
            "VALUES (?,?,?,?,?,?,?)",
            (kullanici_id or (kul["kullanici_id"] if kul else None), islem, kaynak_turu, kaynak_id,
             (ayrinti or "")[:500] or None, request.remote_addr, zaman.iso(zaman.simdi())))
    except Exception:
        pass         # denetim hatası asıl işlemi bozmamalı
