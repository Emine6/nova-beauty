"""Test betikleri için küçük HTTP istemcisi (ek paket gerekmez, yalnızca Python)."""
import json
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.cookiejar import CookieJar

PAROLA = "Nova2026!"


class Istemci:
    def __init__(self, taban):
        self.taban = taban.rstrip("/")
        self.cerez = CookieJar()
        self.acici = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cerez))
        self.token = None        # JWT erişim token'ı (Authorization: Bearer ...)

    def istek(self, metot, yol, govde=None, csrf=True, bearer=True, ek_baslik=None):
        """(durum_kodu, json_veya_metin, başlıklar) döner. Hata kodlarında istisna fırlatmaz."""
        veri = json.dumps(govde).encode() if govde is not None else None
        basliklar = {"Content-Type": "application/json"} if veri else {}
        if csrf:
            basliklar["X-Nova"] = "1"
        if self.token and bearer:
            basliklar["Authorization"] = f"Bearer {self.token}"
        basliklar.update(ek_baslik or {})
        r = urllib.request.Request(self.taban + yol, data=veri, headers=basliklar, method=metot)
        try:
            with self.acici.open(r, timeout=60) as y:
                ham, kod, baslik = y.read(), y.status, y.headers
        except urllib.error.HTTPError as e:
            ham, kod, baslik = e.read(), e.code, e.headers
        except Exception as e:                      # bağlantı hatası vb.
            return 0, str(e), {}
        try:
            return kod, json.loads(ham), baslik
        except ValueError:
            return kod, ham.decode("utf-8", "replace"), baslik

    def get(self, yol, **k):
        return self.istek("GET", yol, **k)

    def post(self, yol, govde=None, **k):
        return self.istek("POST", yol, govde if govde is not None else {}, **k)

    def patch(self, yol, govde=None, **k):
        return self.istek("PATCH", yol, govde if govde is not None else {}, **k)

    def giris(self, kimlik, parola=PAROLA):
        kod, j, _ = self.post("/api/auth/login", {"kimlik": kimlik, "parola": parola})
        if kod != 200:
            raise SystemExit(f"Giriş başarısız ({kimlik}): {kod} {j}")
        self.token = j["accessToken"]
        return j["kullanici"]


def bos_saat_bul(c, hizmet=6, uzman=1, gun_sayisi=60, baslangic=3):
    """Önümüzdeki günlerde ilk boş (tarih, saat) çiftini bulur."""
    for n in range(baslangic, baslangic + gun_sayisi):
        d = date.today() + timedelta(days=n)
        kod, j, _ = c.get(f"/api/availability?serviceIds={hizmet}&expertId={uzman}&date={d}")
        if kod == 200 and j.get("slotlar"):
            s = j["slotlar"][0]
            return str(d), (s if isinstance(s, str) else s.get("saat") or s.get("baslangic_saati"))
    raise SystemExit("Boş saat bulunamadı (veritabanı örnek verisi yüklü mü?).")
