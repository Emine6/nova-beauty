"""Nova Beauty uygulama fabrikası: tüm parçaları birleştirir."""
import os

from flask import Flask, jsonify, request, send_from_directory

from . import ayarlar, db as dbmod, isler, seed, zaman
from .hatalar import IsKurali

STATIK = os.path.join(ayarlar.KOK, "static")


def create_app():
    app = Flask(__name__, static_folder=STATIK, static_url_path="/static")
    app.config.update(
        SECRET_KEY=ayarlar.gizli_anahtar(),
        SESSION_COOKIE_HTTPONLY=True,          # JavaScript çerezi okuyamaz (XSS'e karşı)
        SESSION_COOKIE_SAMESITE="Lax",         # başka sitelerden gelen istekte çerez gitmez (CSRF'e karşı)
        SESSION_COOKIE_SECURE=not ayarlar.GELISTIRME,   # canlıda yalnızca HTTPS (TLS)
        MAX_CONTENT_LENGTH=6 * 1024 * 1024,
    )
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    # ---- Veritabanı: ilk çalışmada tabloları kur ve örnek veriyi yükle
    con = dbmod.baglan()
    seed.tohum(con)
    con.close()
    app.teardown_appcontext(dbmod.kapat)

    from . import yollar_acik, yollar_admin, yollar_auth, yollar_randevu
    for modul in (yollar_acik, yollar_auth, yollar_randevu, yollar_admin):
        app.register_blueprint(modul.bp)

    # ---- CSRF savunması: durum değiştiren her API isteği özel bir başlık taşımalı.
    # Başka bir sitedeki form bu başlığı ekleyemez; bizim JavaScript'imiz ekler.
    @app.before_request
    def csrf_basligi():
        if request.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS") \
                and request.headers.get("X-Nova") != "1":
            return jsonify(hata="Geçersiz istek."), 403

    @app.after_request
    def guvenlik_basliklari(yanit):
        yanit.headers["X-Content-Type-Options"] = "nosniff"
        yanit.headers["X-Frame-Options"] = "DENY"
        yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        yanit.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; script-src 'self'; frame-ancestors 'none'; base-uri 'self'")
        if not ayarlar.GELISTIRME:
            yanit.headers["Strict-Transport-Security"] = "max-age=31536000"    # TLS 1.3 / HTTPS zorunlu
        if request.path.startswith("/api/"):
            yanit.headers["Cache-Control"] = "no-store"
        return yanit

    # ---- Hata yönetimi: API her zaman JSON döner
    @app.errorhandler(IsKurali)
    def is_kurali(e):
        return jsonify(hata=e.mesaj, **e.ekstra), e.kod

    @app.errorhandler(404)
    def yok(_):
        return jsonify(hata="Bulunamadı."), 404

    @app.errorhandler(405)
    def metod(_):
        return jsonify(hata="Bu yöntem desteklenmiyor."), 405

    @app.errorhandler(413)
    def buyuk(_):
        return jsonify(hata="Dosya çok büyük."), 413

    @app.errorhandler(500)
    def sunucu(_):
        return jsonify(hata="Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."), 500

    # ---- Sayfalar: temiz URL'ler (/hizmetler, /kadromuz ...) hepsi aynı index.html'i açar,
    # hangi sayfanın çizileceğine tarayıcıdaki JavaScript karar verir.
    def sayfa():
        yanit = send_from_directory(STATIK, "index.html")
        yanit.headers["Cache-Control"] = "no-cache"
        return yanit

    @app.get("/robots.txt")
    def robots():
        return ("User-agent: *\nDisallow: /api/\nDisallow: /yonetim\nDisallow: /uzman-paneli\n"
                f"Sitemap: {request.host_url}sitemap.xml\n"), 200, {"Content-Type": "text/plain; charset=utf-8"}

    @app.get("/sitemap.xml")
    def sitemap():
        from .yollar_acik import slug
        k = request.host_url.rstrip("/")
        yollar = ["/", "/hizmetler", "/kadromuz", "/kampanyalar", "/galeri", "/iletisim"]
        c = dbmod.baglan()
        try:
            yollar += [f"/hizmetler/{r['hizmet_id']}-{slug(r['hizmet_adi'])}"
                       for r in c.execute("SELECT hizmet_id, hizmet_adi FROM hizmetler WHERE aktif_mi=1")]
        finally:
            c.close()
        govde = "".join(f"<url><loc>{k}{y}</loc></url>" for y in yollar)
        return (f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f"{govde}</urlset>"), 200, {"Content-Type": "application/xml; charset=utf-8"}

    @app.get("/", defaults={"yol": ""})
    @app.get("/<path:yol>")
    def spa(yol):
        if yol.startswith(("api/", "static/")):
            return jsonify(hata="Bulunamadı."), 404
        return sayfa()

    if os.environ.get("NOVA_ISLER", "1") == "1":
        isler.baslat()
    return app
