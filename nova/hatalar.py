"""İş kuralı hataları. Route'lar bunları yakalayıp Ödev 3 Bölüm 3.2'deki JSON hata biçimine çevirir:
{"error": {"code": "APPOINTMENT_SLOT_UNAVAILABLE", "message": "...", "details": []}}"""

_KOD_ADLARI = {400: "BAD_REQUEST", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 409: "CONFLICT",
               413: "PAYLOAD_TOO_LARGE", 422: "VALIDATION_ERROR", 429: "RATE_LIMITED", 500: "INTERNAL_ERROR"}


class IsKurali(Exception):
    """Kullanıcıya gösterilecek Türkçe mesajı olan hata (varsayılan HTTP 422)."""
    kod = 422

    def __init__(self, mesaj, kod=None, kod_adi=None, ayrinti=None, **ekstra):
        super().__init__(mesaj)
        self.mesaj = mesaj
        if kod:
            self.kod = kod
        self.kod_adi = kod_adi or _KOD_ADLARI.get(self.kod, "ERROR")
        self.ayrinti = ayrinti or []
        self.ekstra = ekstra

    def json(self):
        return {"error": {"code": self.kod_adi, "message": self.mesaj, "details": self.ayrinti, **self.ekstra}}


class Cakisma(IsKurali):
    kod = 409


class Yasak(IsKurali):
    kod = 403


class Bulunamadi(IsKurali):
    kod = 404


class Yetkisiz(IsKurali):
    kod = 401


def hata_json(kod, mesaj, kod_adi=None, **ekstra):
    return {"error": {"code": kod_adi or _KOD_ADLARI.get(kod, "ERROR"), "message": mesaj, "details": [], **ekstra}}
