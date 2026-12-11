# Yayına Alma, Yedekleme ve İzleme (Nova Beauty)

Rapor hedefleri (Ödev 2 NFR-06 / Ödev 3 Bölüm 8): **RPO ≤ 24 saat, RTO ≤ 1 saat, erişilebilirlik ≥ %99,5**.

## 1) Sunucuya kurulum (Linux / VPS örneği)
```bash
git clone https://github.com/Emine6/nova-beauty.git && cd nova-beauty
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt waitress           # waitress: canlı (production) sunucusu
cp .env.example .env && nano .env                  # DB_*, JWT_SECRET, INTERNAL_JOB_TOKEN; NOVA_DEV=0
python -m nova.seed                                # tabloları kurar (+ ilk demo veri). Gerçek veriyle başlayacaksanız demo hesapları silin
waitress-serve --listen=127.0.0.1:5000 --call nova:create_app
```
Önüne **Nginx + HTTPS (Let's Encrypt)** koyun; çerezler `NOVA_DEV=0` iken yalnızca HTTPS'te gönderilir (Secure). Örnek Nginx: `proxy_pass http://127.0.0.1:5000;` ve `proxy_set_header X-Forwarded-Proto $scheme;`.

**Ön yüzü değiştirirseniz** (isteğe bağlı; Node.js 20+ gerekir): `cd frontend && npm install && npm run build` → `frontend/out` yenilenir. Hazır derleme zaten depodadır, değişiklik yapmadıkça Node gerekmez.

## 2) Zamanlanmış işler
| İş | Ne yapar | Nasıl |
|---|---|---|
| Hatırlatma / bildirim kuyruğu | Randevudan 24 saat önce SMS, başarısız mesajı en çok 3 kez yeniden dener | Uygulama kendi içinde dakikada bir çalıştırır. Dışarıdan tetiklemek isterseniz: `curl -X POST -H "X-Internal-Token: $INTERNAL_JOB_TOKEN" https://siteniz/api/internal/jobs/reminders/run` |
| Gece işleri | Süresi dolan kampanyaları pasife alır, 12 ay hareketsiz hesapları anonimleştirir (KVKK) | Uygulama kendi içinde çalıştırır |
| **Yedek** | Veri tabanını yedekler | Aşağıda |

## 3) Yedekleme (RPO ≤ 24 saat)
```bash
python betikler/yedekle.py                  # yedekler/ klasörüne tarih damgalı dosya yazar, son 14 yedeği tutar
```
PostgreSQL için `pg_dump` kullanılır (PostgreSQL ile birlikte kurulur; Windows'ta `C:\Program Files\PostgreSQL\<sürüm>\bin` klasörünü PATH'e ekleyin).
**Günlük otomatik:**
- Linux cron (`crontab -e`): `15 3 * * * cd /srv/nova-beauty && .venv/bin/python betikler/yedekle.py >> yedekler/log.txt 2>&1`
- Windows: *Görev Zamanlayıcı > Temel Görev Oluştur > Günlük 03:15 > Program: `python`, Bağımsız değişken: `betikler\yedekle.py`, Başlangıç: proje klasörü*.
Yedek dosyalarını **başka bir diske / bulut depolamaya da kopyalayın** (aynı makinede tutulan yedek makine bozulunca işe yaramaz).

## 4) Geri yükleme (RTO ≤ 1 saat) — felaket kurtarma adımları
1. Siteyi durdurun. 2. Boş bir veri tabanı oluşturun (`nova_beauty_db`) ve `.env`'i ayarlayın.
3. `python betikler/geri_yukle.py yedekler/nova_YYYYMMDD_HHMMSS.dump` ("evet" yazın). 4. Siteyi başlatın, `/api/health` ve bir giriş denemesiyle doğrulayın.
Süre: tipik olarak birkaç dakika. **Yılda en az bir kez geri yükleme tatbikatı** yapın (yedek çalışmıyorsa yedek yoktur).

## 5) İzleme ve yayın öncesi kontrol listesi
- `GET /api/health` → `{"durum":"ok"}` (UptimeRobot vb. ile 5 dakikada bir izleyin; erişilebilirlik raporu çıkar).
- Denetim kaydı: Yönetim Paneli > Uyarılar sekmesi (son işlemler) ve `denetim_kayitlari` tablosu. Gönderilemeyen mesajlar aynı sekmede görünür.
- [ ] `NOVA_DEV=0`, güçlü `JWT_SECRET`, `INTERNAL_JOB_TOKEN` ayarlı, HTTPS açık.
- [ ] Demo hesapların parolaları değiştirildi / hesaplar silindi (`yonetici@novabeauty.test` vb.).
- [ ] SMS sağlayıcısı bağlandı (şimdilik `veri/sms_gonderilenler.log` dosyasına yazan simülasyon; `nova/bildirim.py` içinde tek fonksiyon değişir).
- [ ] KVKK Aydınlatma Metni salonun hukuk danışmanının metniyle değiştirildi (şu an taslak — rapor P11).
- [ ] `python -m unittest tests.test_senaryolari` ve `python betikler/guvenlik_testi.py` geçti; yük testi p95 < 2 sn.

## 6) Testler
```bash
python -m unittest tests.test_senaryolari -v     # 39 senaryo (TC-01…TC-08 dahil); PostgreSQL ile: NOVA_TEST_PG=nova_test_db ve DB_* değişkenlerini ayarlayın
python betikler/guvenlik_testi.py                # SQLi, XSS, IDOR, JWT sahteciliği, CSRF, çerez bayrakları, kilit/hız sınırı (sunucu çalışırken)
python betikler/yuk_testi.py --kullanici 50      # 50 eşzamanlı kullanıcı; p95 ≤ 2 sn, müsaitlik ≤ 400 ms hedefi
```
Hız sınırlı/yük testleri için sunucuyu `NOVA_HIZ_SINIRI=0` ile başlatın (betik başlığında adım adım yazılı).
