"""Nova Beauty uygulama fabrikası: tüm parçaları birleştirir (modüler monolit, ADR-001)."""
import hashlib
import base64
import os
import re

import mimetypes

from flask import Flask, Response, jsonify, request, send_from_directory

from . import ayarlar, db as dbmod, isler, seed
from .hatalar import IsKurali, hata_json

ON_YUZ = os.environ.get("NOVA_ON_YUZ", os.path.join(ayarlar.KOK, "frontend", "out"))
_INLINE = re.compile(rb"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.S)
_csp_onbellek = {}


# Windows'ta dosya türleri kayıt defterinden okunur ve bazen yanlıştır (örn. .js -> text/plain). nosniff başlığı olduğu için
# tarayıcı o zaman betiği/stili hiç çalıştırmaz. Türleri kendimiz sabitliyoruz.
for _uz, _tur in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".css", "text/css"), (".svg", "image/svg+xml"),
                  (".json", "application/json"), (".html", "text/html"), (".txt", "text/plain"), (".woff2", "font/woff2")):
    mimetypes.add_type(_tur, _uz)


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.update(MAX_CONTENT_LENGTH=6 * 1024 * 1024)
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    # ---- Veritabanı: ilk çalışmada tabloları kur ve örnek veriyi yükle
    con = dbmod.baglan()
    seed.tohum(con)
    con.close()
    app.teardown_appcontext(dbmod.kapat)

    from . import api_admin, api_auth, api_ic, api_katalog, api_randevu
    for modul in (api_katalog, api_auth, api_randevu, api_admin, api_ic):
        app.register_blueprint(modul.bp)

    # ---- CSRF savunması: durum değiştiren her API isteği özel bir başlık taşımalı (refresh çerezi için şart).
    # Başka bir sitedeki form bu başlığı ekleyemez; bizim JavaScript'imiz ekler.
    @app.before_request
    def csrf_basligi():
        if request.path.startswith("/api/") and not request.path.startswith("/api/internal/") \
                and request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("X-Nova") != "1":
            return jsonify(hata_json(403, "Geçersiz istek.", "CSRF_HEADER_MISSING")), 403

    def csp(yol_dosyasi=None):
        """Next.js'in satır içi hidrasyon betikleri yalnızca kendi SHA-256 özetleriyle çalışır: 'unsafe-inline' yok."""
        ozetler = ""
        if yol_dosyasi:
            if yol_dosyasi not in _csp_onbellek:
                with open(yol_dosyasi, "rb") as f:
                    _csp_onbellek[yol_dosyasi] = " ".join(
                        "'sha256-" + base64.b64encode(hashlib.sha256(m).digest()).decode() + "'" for m in _INLINE.findall(f.read()))
            ozetler = " " + _csp_onbellek[yol_dosyasi]
        return ("default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                f"font-src 'self' https://fonts.gstatic.com; script-src 'self'{ozetler}; connect-src 'self'; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")

    @app.after_request
    def guvenlik_basliklari(yanit):
        yanit.headers["X-Content-Type-Options"] = "nosniff"
        yanit.headers["X-Frame-Options"] = "DENY"
        yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if "Content-Security-Policy" not in yanit.headers:
            yanit.headers["Content-Security-Policy"] = csp()
        if not ayarlar.GELISTIRME:
            yanit.headers["Strict-Transport-Security"] = "max-age=31536000"    # TLS / HTTPS zorunlu
        if request.path.startswith("/api/"):
            yanit.headers["Cache-Control"] = "no-store"
        return yanit

    # ---- Hata yönetimi: API her zaman Bölüm 3.2'deki JSON biçimini döner
    @app.errorhandler(IsKurali)
    def is_kurali(e):
        return jsonify(e.json()), e.kod

    @app.errorhandler(405)
    def metod(_):
        return jsonify(hata_json(405, "Bu yöntem desteklenmiyor.", "METHOD_NOT_ALLOWED")), 405

    @app.errorhandler(413)
    def buyuk(_):
        return jsonify(hata_json(413, "Dosya çok büyük.")), 413

    @app.errorhandler(500)
    def sunucu(_):
        return jsonify(hata_json(500, "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.")), 500

    # ---- Ön yüz (Next.js statik çıktısı) ve yüklenen görseller
    def sayfa_gonder(dosya, durum=200):
        with open(dosya, "rb") as f:
            icerik = f.read()
        yanit = Response(icerik, status=durum, mimetype="text/html")
        yanit.headers["Content-Security-Policy"] = csp(dosya)
        yanit.headers["Cache-Control"] = "no-cache"
        return yanit

    @app.get("/uploads/<path:ad>")
    def yukleme(ad):
        return send_from_directory(os.path.join(ayarlar.VERI_DIZINI, "yuklemeler"), ad)

    @app.get("/robots.txt")
    def robots():
        return ("User-agent: *\nDisallow: /api/\nDisallow: /yonetim\nDisallow: /uzman-paneli\n"
                f"Sitemap: {request.host_url}sitemap.xml\n"), 200, {"Content-Type": "text/plain; charset=utf-8"}

    @app.get("/sitemap.xml")
    def sitemap():
        from .api_katalog import slug
        k = request.host_url.rstrip("/")
        yollar = ["/", "/hizmetler", "/kadromuz", "/kampanyalar", "/galeri", "/iletisim"]
        c = dbmod.baglan()
        try:
            yollar += [f"/hizmetler/{r['hizmet_id']}-{slug(r['hizmet_adi'])}"
                       for r in c.execute("SELECT hizmet_id, hizmet_adi FROM hizmetler WHERE aktif_mi = TRUE")]
        finally:
            c.close()
        govde = "".join(f"<url><loc>{k}{y}</loc></url>" for y in yollar)
        return (f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f"{govde}</urlset>"), 200, {"Content-Type": "application/xml; charset=utf-8"}

    @app.get("/", defaults={"yol": ""})
    @app.get("/<path:yol>")
    def on_yuz(yol):
        if yol.startswith("api/"):
            return jsonify(hata_json(404, "Bulunamadı.")), 404
        if not os.path.isdir(ON_YUZ):
            return ("Ön yüz derlenmemiş. 'frontend' klasöründe 'npm install' ve 'npm run build' çalıştırın "
                    "(ayrıntı: README.md).", 503)
        temiz = os.path.normpath(yol).replace("\\", "/").lstrip("/")      # Windows'ta ters bölüyü düzelt (send_from_directory reddeder)
        if temiz.startswith(".."):
            return jsonify(hata_json(404, "Bulunamadı.")), 404
        tam = os.path.join(ON_YUZ, temiz)
        if temiz and os.path.isfile(tam):                                   # _next/..., img/..., favicon
            yanit = send_from_directory(ON_YUZ, temiz)
            if temiz.startswith("_next/static/"):
                yanit.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return yanit
        if re.fullmatch(r"hizmetler/\d+(-[a-z0-9-]*)?", temiz):             # /hizmetler/6-hydrafacial -> tek şablon
            return sayfa_gonder(os.path.join(ON_YUZ, "hizmetler", "detay", "index.html"))
        for aday in (os.path.join(tam, "index.html"), tam + ".html"):
            if os.path.isfile(aday):
                return sayfa_gonder(aday)
        yok = os.path.join(ON_YUZ, "404.html")
        return sayfa_gonder(yok, 404) if os.path.isfile(yok) else ("Bulunamadı", 404)

    if os.environ.get("NOVA_ISLER", "1") == "1":
        isler.baslat()
    return app
