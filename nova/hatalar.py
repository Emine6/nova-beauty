"""İş kuralı hataları. Route'lar bunları yakalayıp JSON hata mesajına çevirir."""


class IsKurali(Exception):
    """Kullanıcıya gösterilecek Türkçe mesajı olan hata (varsayılan HTTP 422)."""
    kod = 422

    def __init__(self, mesaj, kod=None, **ekstra):
        super().__init__(mesaj)
        self.mesaj = mesaj
        if kod:
            self.kod = kod
        self.ekstra = ekstra


class Cakisma(IsKurali):
    kod = 409


class Yasak(IsKurali):
    kod = 403


class Bulunamadi(IsKurali):
    kod = 404
