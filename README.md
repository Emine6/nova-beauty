# Nova Beauty — Online Randevu Sistemi

Gereksinim Raporu (Grup 1) ile uyumlu, çalışan web sitesi: **ön yüz + arka yüz (API) + veri tabanı**.
Rapor dosyası hiçbir şekilde değiştirilmemiştir.

## Çalıştırma

```bash
pip install -r requirements.txt     # Flask (+ isteğe bağlı bcrypt)
python calistir.py                  # → http://127.0.0.1:5000
```
İlk çalıştırmada veri tabanı (`veri/nova.db`) ve demo veriler otomatik oluşur. Sıfırlamak için: `python -m nova.seed --sifirla`.
Testler: `python -m unittest tests.test_senaryolari -v` (28 senaryo).

**Demo hesaplar** (parola: `Nova2026!`) — giriş penceresinde tek tıkla da girilebilir (yalnızca geliştirme modunda):
`ayse.yilmaz@ornek.com` (üye) · `yonetici@novabeauty.test` (yönetici) · `selin.kaya@novabeauty.test` (uzman).

## Üç parça, ne işe yarar?

| Parça | Ne? | Bu projede |
|---|---|---|
| **Ön yüz (frontend)** | Tarayıcıda görünen sayfa | `static/` — HTML + CSS + sade JavaScript |
| **Arka yüz (backend / API)** | Kuralları uygulayan, veriyi okuyup yazan sunucu | `nova/` — Python **Flask** |
| **Veri tabanı** | Verinin kalıcı durduğu yer | **SQLite** (`veri/nova.db`, tek dosya) |

Akış: tarayıcı → `/api/...` isteği (JSON) → Flask kuralı kontrol eder → SQLite'a yazar/okur → JSON cevap → ekran güncellenir.
**API**, ön yüzün arka yüzle konuştuğu adreslerin listesidir (örn. `GET /api/hizmetler`, `POST /api/randevular`).

## Hangi dosya ne yapar?

```
calistir.py              sunucuyu başlatır
nova/__init__.py         uygulamayı kurar, güvenlik başlıkları, hata yanıtları, sayfa yönlendirme
nova/schema.sql          veri tabanı tabloları (Rapor ER diyagramı + "EK:" alanlar)
nova/db.py               veri tabanı bağlantısı ve işlem (transaction) yardımcıları
nova/ayarlar.py          sabitler: 12 saat iptal, 20 dk gelmedi, 30 dk oturum, salon bilgileri…
nova/guvenlik.py         parola özeti, oturum, rol kontrolü (müşteri/uzman/admin), hız sınırı
nova/randevu_motoru.py   ÇEKİRDEK: müsait saat hesabı, çift rezervasyon engeli, fiyat, iptal/erteleme, durum geçişleri
nova/bildirim.py         SMS/e-posta kuyruğu (5 dk arayla 3 deneme, sonra yöneticiye uyarı)
nova/isler.py            arka plan: 24 saat önce hatırlatma, süresi biten kampanyayı kapatma, 12 ay sonra anonimleştirme
nova/yollar_acik.py      herkese açık API (hizmet, uzman, kampanya, galeri, iletişim formu)
nova/yollar_auth.py      kayıt / giriş / çıkış / şifre sıfırlama
nova/yollar_randevu.py   müsaitlik, randevu al/iptal/ertele, uzman takvimi
nova/yollar_admin.py     yönetim paneli API'si (yalnızca admin)
nova/seed.py             demo veri (28 hizmet, 3 uzman, kampanyalar, galeri…)
static/index.html        tek sayfalık uygulamanın iskeleti
static/css/style.css     tüm görünüm (mobil uyumlu, erişilebilir)
static/js/yardimci.js    ortak araçlar: güvenli HTML, API çağrısı, modal, yönlendirici, takvim bileşeni
static/js/acik.js        ana sayfa, hizmetler, kadro, kampanyalar, galeri, iletişim
static/js/uyelik.js      giriş/kayıt, 4 adımlı randevu sihirbazı, Randevularım
static/js/paneller.js    uzman paneli ve yönetim paneli
static/js/ana.js         başlangıç, üst menü, alt bilgi, WhatsApp/Ara düğmeleri
tests/                   otomatik testler
```

## Rapor → kod eşleşmesi (özet)

- **FR-01…05** hizmet/uzman/kampanya/galeri/iletişim → `yollar_acik.py`, `acik.js`
- **FR-10…12** 4 adımlı randevu, müsaitlik, çift rezervasyon engeli → `randevu_motoru.py` (kilitli işlem + benzersiz indeks `ux_randevu_slot`), `uyelik.js`
- **FR-13/14** üyelik, KVKK onayı, Randevularım → `yollar_auth.py`, `uyelik.js`
- **FR-16…21** panel, durum yönetimi, manuel randevu, vardiya/izin, hizmet-fiyat, kampanya/galeri → `yollar_admin.py`, `paneller.js`
- **FR-22…25** bildirim, hatırlatma, anonimleştirme → `bildirim.py`, `isler.py`
- **Kurallar:** 12 saat iptal/erteleme eşiği, 20 dk sonra "Gelmedi", 30 dk oturum zaman aşımı, fiyat anlık kaydı (`uygulanan_fiyat`), pasife alma (silme yok).
- **Durum makinesi:** Onaylandı → HatırlatmaGönderildi / İşlemde / Tamamlandı / İptalEdildi / Gelmedi.

## Raporda olmayıp eklenen alanlar ("EK:")
Şemada `EK:` ile işaretlidir: ör. şifre sıfırlama, iletişim mesajları, bildirim deneme sayacı, randevu `kaynak` (web/manuel), hizmet SSS tablosu. Rapordaki alanlar değiştirilmedi.

## Gerçek olmayan (taklit) kısımlar
- **SMS / e-posta:** gerçek servis bağlı değil; mesajlar günlüğe yazılır (`NOVA_SMS_FAIL=1` ile kesinti simülasyonu). Canlıda `nova/bildirim.py → sms_gonder` içine sağlayıcı bağlanmalı.
- **Google yorumları / Instagram:** gerçek hesap bağlı değil; boş/önbellek verisi gösterilir, uydurma yorum üretilmez.
- **KVKK metni** taslaktır; hukukçu onayı gerekir. **Telefon/adres** örnektir (`nova/ayarlar.py`).
- **Parola özeti:** bcrypt yüklüyse bcrypt, değilse Argon2, o da yoksa scrypt (Python yerleşik) kullanılır.

## Ortam değişkenleri
`NOVA_DEV` (varsayılan 1; canlıda **0**) · `NOVA_SECRET` (oturum anahtarı) · `NOVA_DB` (veri tabanı yolu) · `NOVA_ISLER=0` (arka plan işleri kapalı) · `NOVA_HIZ_SINIRI=0` · `NOVA_SMS_FAIL=1`.

## Canlıya alma kontrol listesi
1. `NOVA_DEV=0`, güçlü `NOVA_SECRET`, HTTPS (çerez `Secure` olur).
2. `gunicorn` gibi bir üretim sunucusu (Flask'ın geliştirme sunucusu değil).
3. Gerçek SMS/e-posta sağlayıcısı, KVKK/aydınlatma metni, gerçek salon bilgileri.
4. `veri/nova.db` için düzenli yedek.
