# Nova Beauty — Online Randevu Sistemi (BZ313-2026 Grup 1)

**Ödev 2 (Gereksinim ve Risk Raporu)** ve **Ödev 3 (Tasarım Raporu)** ile uyumlu, çalışan web sitesi:
**ön yüz (React / Next.js) + arka yüz (Flask REST API) + veri tabanı (PostgreSQL)**. Rapor PDF'leri değiştirilmemiştir.

## Hızlı başlangıç (Windows / VS Code)
```bash
pip install -r requirements.txt
copy .env.example .env          # sonra .env'i açıp DB_PASSWORD'e PostgreSQL parolanızı yazın
python -m nova.seed --sifirla   # tabloları kurar ve demo veriyi yükler
python calistir.py              # → http://127.0.0.1:5000
```
- **PostgreSQL:** pgAdmin'de `nova_beauty_db` adında boş bir veri tabanı oluşturun (adımlar: `veritabani_postgresql/README.md`).
- **PostgreSQL kurmak istemezseniz:** `.env` içinde `DB_CONNECTION=sqlite` yazın; hiçbir kurulum gerekmez.
- Ön yüz **hazır derlenmiş** olarak `frontend/out/` içindedir; Node.js gerekmez. Ön yüzü değiştirmek isterseniz: `cd frontend && npm install && npm run build`.

**Demo hesaplar** (parola `Nova2026!`; giriş penceresinde tek tıkla da girilir): `ayse.yilmaz@ornek.com` (üye) · `onburo@novabeauty.test` (ön büro) · `yonetici@novabeauty.test` (yönetici) · `selin.kaya@novabeauty.test` (uzman).

## Mimari (Ödev 3 → kod)
| Katman | Rapor | Bu projede |
|---|---|---|
| Mimari | ADR-001 modüler monolit | `nova/` tek Flask uygulaması, modüller: `api_auth`, `api_katalog`, `api_randevu`, `api_admin`, `api_ic`, `randevu_motoru`, `bildirim`, `isler` |
| Veri tabanı | ADR-002 PostgreSQL, Bölüm 4 şema | `nova/sema.py` (tek kaynak) → `veritabani_postgresql/01_sema.sql` |
| Kimlik doğrulama | ADR-003 JWT + `oturumlar` tablosu | Kısa ömürlü JWT (15 dk, bellekte) + HttpOnly/SameSite=Strict yenileme çerezi (özeti DB'de), 30 dk hareketsizlikte oturum biter, çıkışta iptal |
| Ön yüz | React / Next.js | `frontend/` (Next.js 15, statik dışa aktarım → `frontend/out`, Flask tarafından sunulur) |
| Yetki | Bölüm 7.2 RBAC | `uye`, `uzman`, `on_buro`, `yonetici` (sunucuda zorunlu; ön yüz yalnızca doğru ekranı gösterir) |

### REST uçları (Bölüm 3) — hata biçimi her yerde `{"error":{"code","message","details"}}`
| Grup | Uçlar |
|---|---|
| Kimlik | `POST /api/auth/register` (201) · `/auth/login` · `/auth/refresh` · `/auth/logout` (204) · `/auth/password-reset` (202) · `/auth/password-reset/confirm` · `GET/PATCH /api/users/me` |
| Katalog | `GET /api/categories` · `/services` (`categoryId`, `page`, `pageSize`) · `/services/{id}` · `/experts` (`serviceIds`) · `/experts/{id}` · `/campaigns` · `/gallery` · `/settings` · `/health` · `POST /contact` |
| Randevu | `GET /api/availability?date&serviceIds&expertId` · `/availability/days?month` · `POST /api/appointments` (201) · `GET /appointments/mine` · `/appointments/{id}` · `POST /appointments/{id}/cancel` (204; 12 saat kuralı → 409) · `PATCH /appointments/{id}/reschedule` · `GET /api/expert/appointments` (uzman) |
| Yönetim (`/api/admin/…`) | `summary`, `appointments` (+ manuel ekleme, `PATCH …/status`, `…/reschedule`), `services`, `campaigns`, `gallery` (+ `upload`), `experts` (+ `shifts`, `leaves`), `analytics/services`, `members`, `notifications` (+ `retry`), `messages`, `audit-log` |
| Dahili | `POST /api/internal/jobs/reminders/run` (yalnız `X-Internal-Token`) |

## Klasörler
```
nova/                 Arka yüz (Flask): API, iş kuralları, güvenlik, veri tabanı katmanı
frontend/             Ön yüz (Next.js kaynak kodu) ve frontend/out (derlenmiş site)
veritabani_postgresql/ PostgreSQL şeması, demo veri, örnek sorgular (pgAdmin için)
tests/                39 otomatik test (TC-01…TC-08 dahil)
betikler/             güvenlik testi, yük testi, yedekleme / geri yükleme
DEPLOY.md             yayına alma, yedekleme, izleme
docs/RAPOR_UYUMU.md   Rapor gereksinimi → kod eşleştirmesi ve rapor tutarsızlıkları
```

## Eski sürümden geçiyorsanız
Önceki sürümün veri tabanı yapısı farklıdır. Eski `veri/` klasörünü silin ve `python -m nova.seed --sifirla` çalıştırın (PostgreSQL'de bu komut tabloları silip yeniden kurar — **gerçek veri varsa önce yedek alın**).
