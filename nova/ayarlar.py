"""Tüm sabitler ve iş kuralı değerleri tek yerde.

Rapordaki sayılar (12 saat iptal kuralı, 20 dk gelmedi süresi, 30 dk oturum vb.)
burada durur; kural değişirse sadece bu dosyayı değiştirmen yeter.
"""
import os
import secrets
from datetime import timedelta, timezone

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _env_yukle():
    """Proje klasöründeki .env dosyasını okur (ek paket gerekmez). Ortamda zaten tanımlı olan değer ezilmez."""
    yol = os.path.join(KOK, ".env")
    if not os.path.exists(yol):
        return
    with open(yol, encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir or satir.startswith("#") or "=" not in satir:
                continue
            ad, _, deger = satir.partition("=")
            deger = deger.strip()
            if len(deger) >= 2 and deger[0] == deger[-1] and deger[0] in "\"'":
                deger = deger[1:-1]
            os.environ.setdefault(ad.strip(), deger)


_env_yukle()

VERI_DIZINI = os.environ.get("NOVA_VERI_DIR", os.path.join(KOK, "veri"))
DB_YOLU = os.environ.get("NOVA_DB", os.path.join(VERI_DIZINI, "nova.db"))   # yalnızca SQLite modunda

# Veri tabanı türü: DB_CONNECTION=pgsql  -> PostgreSQL (ADR-002, önerilen)
#                   DB_CONNECTION=sqlite -> tek dosyalık yedek mod (varsayılan; kurulum gerektirmez)
DB_TUR = "pgsql" if os.environ.get("DB_CONNECTION", "sqlite").lower() in ("pgsql", "postgres", "postgresql") else "sqlite"
PG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_DATABASE", "nova_beauty_db"),
    "user": os.environ.get("DB_USERNAME", "postgres"),
    "password": os.environ.get("DB_PASSWORD", ""),
}

# NOVA_DEV=1  -> geliştirme modu (demo giriş butonları açık, çerez "secure" değil)
# Canlıya alırken NOVA_DEV=0 yapılmalı.
GELISTIRME = os.environ.get("NOVA_DEV", "1") == "1"

# Türkiye 2016'dan beri yaz saati uygulamıyor: sabit UTC+3
TZ = timezone(timedelta(hours=3))

# ---- Rapordaki iş kuralları ----
SLOT_DK = 30                 # randevu başlangıçları 30 dk'lık ızgarada
IPTAL_ESIGI_SAAT = 12        # FR-14: en az 12 saat kala online iptal/erteleme
GELMEDI_BEKLEME_DK = 20      # FR-17: 20 dk geçtiyse "Gelmedi" işaretlenebilir
OTURUM_SURESI_DK = 30        # NFR-02: 30 dk işlem yapılmazsa oturum biter
ERISIM_OMRU_DK = 15          # ADR-003: kısa ömürlü JWT access token
YENILEME_OMRU_GUN = 7        # refresh token / oturum mutlak ömrü
GIRIS_DENEME_SINIRI = 5      # Bölüm 7.1: ardışık başarısız girişte geçici kilit
GIRIS_KILIT_DK = 15
HATIRLATMA_SAAT = 24         # FR-23
BILDIRIM_ARALIK_DK = 5       # FR-24: 5 dk arayla
BILDIRIM_MAKS_DENEME = 3     # FR-24: en fazla 3 deneme
SAKLAMA_AY = 12              # NFR-09: 12 ay hareketsiz hesap anonimleştirilir
MAKS_ILERI_GUN = 90          # en fazla 90 gün sonrasına randevu
PAKET_KATEGORISI = "Özel Konsept ve Gelin Paketleri"

KATEGORILER = [
    "Lazer Epilasyon ve Tüy Alma",
    "Medikal ve Profesyonel Cilt Bakımı",
    "Bölgesel İncelme ve Vücut Şekillendirme",
    "Kalıcı Makyaj ve Kaş-Kirpik Tasarımı",
    "El-Ayak ve Tırnak Stüdyosu",
    PAKET_KATEGORISI,
]

# kategori adı -> galeri süzgecinde görünen kısa ad
KISA_AD = {KATEGORILER[0]: "Lazer Epilasyon", KATEGORILER[1]: "Cilt Bakımı", KATEGORILER[2]: "Bölgesel İncelme",
           KATEGORILER[3]: "Kalıcı Makyaj", KATEGORILER[4]: "Tırnak Stüdyosu", KATEGORILER[5]: "Gelin Paketleri"}

# Roller (tablo: roller)
ROL_UYE, ROL_UZMAN, ROL_ON_BURO, ROL_YONETICI = "uye", "uzman", "on_buro", "yonetici"
PERSONEL = (ROL_ON_BURO, ROL_YONETICI)

# ---- Salon bilgileri (gerçek bilgilerle değiştir) ----
SALON = {
    "ad": "Nova Beauty Güzellik & Estetik Merkezi",
    "kisa_ad": "Nova Beauty",
    "adres": "Mevlana Mah. Papatya Cad. No: 24, Talas / Kayseri",
    "telefon": "+90 (352) 000 00 00",
    "telefon_link": "+903520000000",
    "whatsapp": "903520000000",   # ülke kodu ile, + işareti olmadan
    "calisma_saatleri": "Salı – Pazar 09:30 – 19:30 (Pazartesi kapalı)",
    "enlem": 38.6910,
    "boylam": 35.5530,
    "eposta": "iletisim@novabeauty.example",
}
WHATSAPP_MESAJI = "Merhaba Nova Beauty, hizmetleriniz hakkında bilgi almak istiyorum."
YASAL_UYARI = ("Bu sayfada yer alan bilgiler tanıtım amaçlıdır; uygulama sonuçları "
               "kişinin cilt ve vücut yapısına göre farklılık gösterebilir.")

# Hız sınırı (R-07). Testlerde NOVA_HIZ_SINIRI=0 ile kapatılır.
HIZ_SINIRI_ACIK = os.environ.get("NOVA_HIZ_SINIRI", "1") == "1"


def ic_is_anahtari():
    """/api/internal/jobs/* uçlarını çağıran zamanlayıcının kimliği (X-Internal-Token). Tanımlı değilse uç kapalıdır."""
    return os.environ.get("INTERNAL_JOB_TOKEN", "")


def gizli_anahtar():
    """JWT imzalama anahtarı (HS256). Canlıda NOVA_SECRET / JWT_SECRET ortam değişkeninden gelir; yoksa ilk çalışmada üretilir."""
    for ad in ("JWT_SECRET", "NOVA_SECRET"):
        if os.environ.get(ad):
            return os.environ[ad]
    os.makedirs(VERI_DIZINI, exist_ok=True)
    yol = os.path.join(VERI_DIZINI, "gizli_anahtar.txt")
    if not os.path.exists(yol):
        with open(yol, "w") as f:
            f.write(secrets.token_hex(32))
        try:
            os.chmod(yol, 0o600)
        except OSError:
            pass
    with open(yol) as f:
        return f.read().strip()
