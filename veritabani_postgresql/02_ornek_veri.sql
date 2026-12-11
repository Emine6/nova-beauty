-- Nova Beauty — demo veri (Ödev 3 şemasına göre). 01_sema.sql çalıştırıldıktan SONRA çalıştırın.
-- Demo kullanıcıların parolası: Nova2026!  (parolalar bcrypt özeti olarak saklanır)
-- Not: Randevu/kampanya tarihleri örnek verinin üretildiği güne göredir; güncel tarihli veri için sitenin 'python -m nova.seed --sifirla' komutunu kullanın.

-- PostgreSQL database dump

\restrict vYgBgYpSsvufHefojYYsup52EJNSjpz5wkwFgfIg5OzzJM6dYKUxXE74wksf7WL

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)


-- Data for Name: kampanyalar; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.kampanyalar (kampanya_id, kampanya_adi, indirim_orani, baslangic_tarihi, bitis_tarihi, aktif_mi, icerik_aciklamasi, paket_fiyati) VALUES (1, 'Hoş Geldin Fırsatı', 15.00, '2026-12-06', '2027-02-09', true, 'Kampanya süresince randevunuzda %15 indirim uygulanır.', NULL);
INSERT INTO public.kampanyalar (kampanya_id, kampanya_adi, indirim_orani, baslangic_tarihi, bitis_tarihi, aktif_mi, icerik_aciklamasi, paket_fiyati) VALUES (2, 'Gelin Paketi Fırsatı', NULL, '2026-12-06', '2027-03-11', true, 'VIP Gelin Paketi kampanya süresince paket fiyatıyla sunulur.', 8900.00);
INSERT INTO public.kampanyalar (kampanya_id, kampanya_adi, indirim_orani, baslangic_tarihi, bitis_tarihi, aktif_mi, icerik_aciklamasi, paket_fiyati) VALUES (3, 'Yaz Fırsatı (süresi doldu)', 10.00, '2026-10-12', '2026-11-11', true, 'Bu kampanyanın süresi dolmuştur.', NULL);


-- Data for Name: kullanicilar; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (1, 4, 'Salon Yöneticisi', '05320000001', 'yonetici@novabeauty.test', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (2, 3, 'Ön Büro Sorumlusu', '05320000002', 'onburo@novabeauty.test', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (3, 2, 'Selin Kaya', '05320000011', 'selin.kaya@novabeauty.test', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (4, 2, 'Zeynep Demir', '05320000012', 'zeynep.demir@novabeauty.test', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (5, 2, 'Ece Arslan', '05320000013', 'ece.arslan@novabeauty.test', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (6, 1, 'Ayşe Yılmaz', '05324102211', 'ayse.yilmaz@ornek.com', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (7, 1, 'Merve Öztürk', '05320000021', 'merve.ozturk@ornek.com', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (8, 1, 'Bilge Çelik', '05320000022', 'bilge.celik@ornek.com', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');
INSERT INTO public.kullanicilar (kullanici_id, rol_id, ad_soyad, telefon, eposta, parola_hash, kvkk_onay_tarihi, aktif_mi, son_etkinlik_zamani, olusturma_tarihi) VALUES (9, 1, 'Elif Demir', '05320000023', 'elif.demir@ornek.com', 'scrypt:32768:8:1$vMzeubMlL6JEafz9$300fe94f2cd01ff2295c86f819bde56097da7a89dd6a1f95c85c2225d4f41336737f5d19f5d08402e2483b519b4387c3ec8f314bed3dd7dd55934353de4181ca', '2026-12-11 21:31:28', true, NULL, '2026-12-11 21:31:28');


-- Data for Name: uzmanlar; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.uzmanlar (uzman_id, kullanici_id, unvan, deneyim_yili, uzmanlik_alanlari, biyografi, fotograf_url, sertifikalar, aktif_mi) VALUES (1, 3, 'Baş Estetisyen • Cilt & Lazer Uzmanı', 8, 'Lazer Epilasyon, Cilt Bakımı, Gelin Paketleri', 'Cilt bakımı ve lazer epilasyon alanlarında çalışır. (Demo biyografi)', NULL, NULL, true);
INSERT INTO public.uzmanlar (uzman_id, kullanici_id, unvan, deneyim_yili, uzmanlik_alanlari, biyografi, fotograf_url, sertifikalar, aktif_mi) VALUES (2, 4, 'Kıdemli Estetisyen • Vücut & Kirpik', 6, 'Bölgesel İncelme, Kalıcı Makyaj', 'Bölgesel incelme ve kaş-kirpik tasarımı alanlarında çalışır. (Demo biyografi)', NULL, NULL, true);
INSERT INTO public.uzmanlar (uzman_id, kullanici_id, unvan, deneyim_yili, uzmanlik_alanlari, biyografi, fotograf_url, sertifikalar, aktif_mi) VALUES (3, 5, 'Tırnak Stüdyosu & Gelin Bakım Uzmanı', 5, 'Tırnak Stüdyosu, Gelin Paketleri', 'Tırnak stüdyosu ve gelin paketleri alanlarında çalışır. (Demo biyografi)', NULL, NULL, true);


-- Data for Name: randevular; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (1, 'NB-2026-5305', 6, 3, '2026-11-22', '15:00:00', '15:45:00', 'Tamamlandi', NULL, 850.00, 45, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (2, 'NB-2026-2471', 6, 1, '2026-11-01', '11:00:00', '12:00:00', 'Tamamlandi', 'Hafif hassasiyetim mevcut', 1850.00, 60, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (3, 'NB-2026-6468', 7, 1, '2026-11-29', '10:00:00', '10:45:00', 'Tamamlandi', NULL, 2400.00, 45, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (4, 'NB-2026-0791', 7, 2, '2026-12-02', '14:00:00', '14:50:00', 'Tamamlandi', NULL, 1500.00, 50, '2026-12-06 21:31:28', NULL, 'manuel');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (5, 'NB-2026-1186', 8, 2, '2026-12-05', '11:00:00', '12:35:00', 'Tamamlandi', NULL, 2900.00, 95, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (6, 'NB-2026-8779', 8, 3, '2026-12-06', '16:00:00', '16:30:00', 'Gelmedi', NULL, 400.00, 30, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (7, 'NB-2026-1542', 9, 1, '2026-12-08', '15:00:00', '16:00:00', 'IptalEdildi', NULL, 1300.00, 60, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (8, 'NB-2026-5991', 9, 2, '2026-11-26', '10:30:00', '11:30:00', 'Tamamlandi', NULL, 1350.00, 60, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (9, 'NB-2026-9548', 6, 1, '2026-12-13', '14:00:00', '15:00:00', 'Onaylandi', 'Tıbbi geçmişimde hafif hassasiyet mevcut', 1850.00, 60, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (10, 'NB-2026-0950', 6, 2, '2026-12-12', '11:00:00', '12:00:00', 'HatirlatmaGonderildi', 'Doğal görünüm tercih ediyorum', 1350.00, 60, '2026-12-06 21:31:28', NULL, 'web');
INSERT INTO public.randevular (randevu_id, referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, durum, musteri_notu, uygulanan_fiyat, uygulanan_sure_dk, olusturma_tarihi, kampanya_id, kaynak) VALUES (11, 'NB-2026-8313', 7, 1, '2026-12-15', '16:00:00', '16:45:00', 'Onaylandi', NULL, 2400.00, 45, '2026-12-06 21:31:28', NULL, 'web');


-- Data for Name: bildirim_kuyrugu; Type: TABLE DATA; Schema: public; Owner: -



-- Data for Name: kategoriler; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (1, 'Lazer Epilasyon ve Tüy Alma', 'Lazer Epilasyon', true);
INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (2, 'Medikal ve Profesyonel Cilt Bakımı', 'Cilt Bakımı', true);
INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (3, 'Bölgesel İncelme ve Vücut Şekillendirme', 'Bölgesel İncelme', true);
INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (4, 'Kalıcı Makyaj ve Kaş-Kirpik Tasarımı', 'Kalıcı Makyaj', true);
INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (5, 'El-Ayak ve Tırnak Stüdyosu', 'Tırnak Stüdyosu', true);
INSERT INTO public.kategoriler (kategori_id, kategori_adi, kisa_ad, aktif_mi) VALUES (6, 'Özel Konsept ve Gelin Paketleri', 'Gelin Paketleri', true);


-- Data for Name: galeri_gorselleri; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (1, 2, '/img/galeri/1_once.svg', '/img/galeri/1_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (2, 2, '/img/galeri/2_once.svg', '/img/galeri/2_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (3, 3, '/img/galeri/3_once.svg', '/img/galeri/3_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (4, 3, '/img/galeri/4_once.svg', '/img/galeri/4_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (5, 4, '/img/galeri/5_once.svg', '/img/galeri/5_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (6, 4, '/img/galeri/6_once.svg', '/img/galeri/6_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (7, 5, '/img/galeri/7_once.svg', '/img/galeri/7_sonra.svg', true, true);
INSERT INTO public.galeri_gorselleri (gorsel_id, kategori_id, once_resim, sonra_resim, musteri_yayin_onayi, aktif_mi) VALUES (8, 5, '/img/galeri/8_once.svg', '/img/galeri/8_sonra.svg', true, true);


-- Data for Name: hizmetler; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (1, 1, 'Buz Başlıklı Tüm Vücut Lazer', 'Soğutma başlıklı cihazla tüm vücutta uygulanan lazer epilasyon seansı.', 45, 2400.00, true, true, 'Soğutma başlıklı diyot lazer sistemi', 6, 'Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (2, 1, 'Yüz Bölgesi Lazer', 'Yüz bölgesine özel, kısa süreli lazer epilasyon seansı.', 20, 650.00, false, true, 'Diyot lazer sistemi', 6, 'Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (3, 1, 'Bacak Lazer (Tam)', 'Bacağın tamamını kapsayan lazer epilasyon seansı.', 40, 1400.00, false, true, 'Diyot lazer sistemi', 6, 'Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (4, 1, 'Koltuk Altı Lazer', 'Koltuk altı bölgesi için hızlı lazer epilasyon seansı.', 15, 450.00, false, true, 'Diyot lazer sistemi', 6, 'Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (5, 1, 'Bikini Bölgesi Lazer', 'Bikini bölgesi için hijyenik koşullarda lazer epilasyon seansı.', 25, 800.00, false, true, 'Diyot lazer sistemi', 6, 'Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (6, 2, 'HydraFacial MD Cilt Yenileme', 'Temizleme, peeling ve nemlendirme adımlarını içeren profesyonel cilt bakımı.', 60, 1850.00, true, true, 'HydraFacial MD cihazı', 1, 'Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (7, 2, 'Medikal Cilt Bakımı', 'Cilt tipinize göre uzmanımızın planladığı derinlemesine bakım.', 50, 1500.00, false, true, 'Profesyonel cilt bakım ekipmanı', 4, 'Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (8, 2, 'Akne Karşıtı Cilt Bakımı', 'Sivilceye yatkın ciltler için temizleme ve dengeleme odaklı bakım.', 60, 1300.00, false, true, 'Profesyonel cilt bakım ekipmanı', 4, 'Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (9, 2, 'Leke Protokolü', 'Ton eşitsizliği görünümüne yönelik uzman değerlendirmesiyle planlanan bakım.', 45, 1700.00, false, true, 'Profesyonel cilt bakım ekipmanı', 4, 'Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (10, 2, 'Kimyasal Peeling', 'Cilt yüzeyini yenilemeye yönelik uzman kontrolünde peeling uygulaması.', 30, 1100.00, false, true, 'Medikal peeling solüsyonları', 3, 'Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (11, 3, 'G5 Masajı & Lenf Drenaj', 'Vücut masajı ve lenf drenaj tekniklerini birleştiren bakım seansı.', 50, 1500.00, true, true, 'G5 masaj cihazı', 8, 'Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (12, 3, 'Kavitasyon & Radyofrekans', 'Bölgesel bakım için kavitasyon ve radyofrekans cihaz uygulaması.', 45, 1400.00, false, true, 'Kavitasyon ve radyofrekans cihazı', 8, 'Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (13, 3, 'Bölgesel İncelme Protokolü', 'Uzmanımızın planladığı, birden fazla cihazı içeren bölgesel bakım protokolü.', 60, 1600.00, false, true, 'Çoklu cihaz protokolü', 10, 'Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (14, 3, 'Selülit Bakım Seansı', 'Cilt görünümünü destekleyen masaj ve cihaz kombinasyonlu bakım.', 45, 1250.00, false, true, 'Vakum masaj cihazı', 8, 'Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (15, 3, 'Vücut Şekillendirme Masajı', 'Rahatlatıcı ve şekillendirmeyi destekleyen manuel masaj seansı.', 60, 1350.00, false, true, 'Manuel uygulama', 8, 'Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (16, 4, 'İpek Kirpik & Keratin Lifting', 'Doğal kirpik görünümünü destekleyen lifting ve keratin bakımı.', 60, 1350.00, true, true, 'Organik keratin kompleksi', 1, 'Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (17, 4, 'Kaş Laminasyonu', 'Kaşlara düzenli ve dolgun görünüm kazandıran laminasyon uygulaması.', 45, 750.00, false, true, 'Laminasyon seti', 1, 'Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (18, 4, 'Microblading Kaş Tasarımı', 'Yüz hatlarınıza göre planlanan yarı kalıcı kaş tasarımı.', 120, 3500.00, false, true, 'Steril tek kullanımlık uç', 2, 'Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (19, 4, 'Pudra Kaş Tasarımı', 'Daha yumuşak, pudralı görünümlü yarı kalıcı kaş tasarımı.', 120, 3800.00, false, true, 'Steril tek kullanımlık uç', 2, 'Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (20, 4, 'Dudak Renklendirme', 'Dudak rengini yarı kalıcı pigmentlerle destekleyen uygulama.', 90, 3200.00, false, true, 'Steril tek kullanımlık uç', 2, 'Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (21, 5, 'Medikal Manikür & Kalıcı Oje', 'Medikal teknikle el bakımı ve kalıcı oje uygulaması.', 45, 850.00, false, true, 'UV/LED oje stüdyosu ekipmanı', 1, 'Tırnaklarda enfeksiyon varsa uygulama yapılmaz; lütfen önceden bildirin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (22, 5, 'Medikal Pedikür', 'Ayak bakımı ve tırnak sağlığına yönelik medikal pedikür.', 60, 950.00, false, true, 'Medikal pedikür seti', 1, 'Tırnaklarda enfeksiyon varsa uygulama yapılmaz; lütfen önceden bildirin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (23, 5, 'Protez Tırnak', 'Tırnak uzatma ve şekillendirme uygulaması.', 90, 1200.00, false, true, 'Protez tırnak ekipmanı', 1, 'Tırnaklarda enfeksiyon varsa uygulama yapılmaz; lütfen önceden bildirin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (24, 5, 'Nail Art & Bakım', 'Kalıcı oje üzerine tasarım ve bakım uygulaması.', 30, 400.00, false, true, 'Nail art ekipmanı', 1, 'Tırnaklarda enfeksiyon varsa uygulama yapılmaz; lütfen önceden bildirin.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (25, 6, 'VIP Gelin Paketi', 'Gün öncesi hazırlığı kapsayan kapsamlı gelin bakım paketi.', 180, 9500.00, false, true, 'Paket içeriğine göre değişir', 1, 'Paket içeriği ve seans planı için randevu öncesi uzmanımızla görüşmeniz önerilir.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (26, 6, 'Gelin Cilt Hazırlık Protokolü', 'Düğün öncesi cilt bakımını planlı seanslarla destekleyen protokol.', 90, 3900.00, false, true, 'Profesyonel cilt bakım ekipmanı', 3, 'Paket içeriği ve seans planı için randevu öncesi uzmanımızla görüşmeniz önerilir.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (27, 6, 'Nişan & Kına Hazırlık Paketi', 'Nişan ve kına öncesi el, ayak ve cilt bakımı paketi.', 120, 3200.00, false, true, 'Paket içeriğine göre değişir', 1, 'Paket içeriği ve seans planı için randevu öncesi uzmanımızla görüşmeniz önerilir.');
INSERT INTO public.hizmetler (hizmet_id, kategori_id, hizmet_adi, aciklama, sure_dk, fiyat, one_cikan_mi, aktif_mi, cihaz_bilgisi, onerilen_seans, islem_oncesi_sonrasi) VALUES (28, 6, 'Özel Gün Işıltı Paketi', 'Özel günler öncesi hızlı bakım ve hazırlık paketi.', 90, 2400.00, false, true, 'Paket içeriğine göre değişir', 1, 'Paket içeriği ve seans planı için randevu öncesi uzmanımızla görüşmeniz önerilir.');


-- Data for Name: hizmet_sss; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (1, 1, 'Kaç seans gerekir?', 'Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (2, 1, 'Seans ağrılı mıdır?', 'Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (3, 2, 'Kaç seans gerekir?', 'Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (4, 2, 'Seans ağrılı mıdır?', 'Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (5, 3, 'Kaç seans gerekir?', 'Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (6, 3, 'Seans ağrılı mıdır?', 'Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (7, 4, 'Kaç seans gerekir?', 'Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (8, 4, 'Seans ağrılı mıdır?', 'Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (9, 5, 'Kaç seans gerekir?', 'Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (10, 5, 'Seans ağrılı mıdır?', 'Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (11, 6, 'Cildim hassas, uygulama yapılabilir mi?', 'Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (12, 6, 'Seans sonrası makyaj yapabilir miyim?', 'Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (13, 7, 'Cildim hassas, uygulama yapılabilir mi?', 'Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (14, 7, 'Seans sonrası makyaj yapabilir miyim?', 'Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (15, 8, 'Cildim hassas, uygulama yapılabilir mi?', 'Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (16, 8, 'Seans sonrası makyaj yapabilir miyim?', 'Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (17, 9, 'Cildim hassas, uygulama yapılabilir mi?', 'Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (18, 9, 'Seans sonrası makyaj yapabilir miyim?', 'Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (19, 10, 'Cildim hassas, uygulama yapılabilir mi?', 'Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (20, 10, 'Seans sonrası makyaj yapabilir miyim?', 'Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (21, 11, 'Sonuçlar herkes için aynı mıdır?', 'Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (22, 11, 'Hamilelikte uygulanır mı?', 'Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (23, 12, 'Sonuçlar herkes için aynı mıdır?', 'Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (24, 12, 'Hamilelikte uygulanır mı?', 'Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (25, 13, 'Sonuçlar herkes için aynı mıdır?', 'Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (26, 13, 'Hamilelikte uygulanır mı?', 'Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (27, 14, 'Sonuçlar herkes için aynı mıdır?', 'Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (28, 14, 'Hamilelikte uygulanır mı?', 'Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (29, 15, 'Sonuçlar herkes için aynı mıdır?', 'Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (30, 15, 'Hamilelikte uygulanır mı?', 'Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (31, 16, 'Alerjim varsa ne yapmalıyım?', 'Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (32, 16, 'Uygulama ne kadar sürer?', 'Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (33, 17, 'Alerjim varsa ne yapmalıyım?', 'Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (34, 17, 'Uygulama ne kadar sürer?', 'Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (35, 18, 'Alerjim varsa ne yapmalıyım?', 'Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (36, 18, 'Uygulama ne kadar sürer?', 'Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (37, 19, 'Alerjim varsa ne yapmalıyım?', 'Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (38, 19, 'Uygulama ne kadar sürer?', 'Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (39, 20, 'Alerjim varsa ne yapmalıyım?', 'Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (40, 20, 'Uygulama ne kadar sürer?', 'Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (41, 21, 'Tırnaklara zarar verir mi?', 'Doğru baz ve profesyonel çıkarma yöntemiyle tırnak sağlığı gözetilir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (42, 21, 'Randevuya ne kadar önce gelmeliyim?', 'Randevu saatinde hazır olmanız yeterlidir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (43, 22, 'Tırnaklara zarar verir mi?', 'Doğru baz ve profesyonel çıkarma yöntemiyle tırnak sağlığı gözetilir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (44, 22, 'Randevuya ne kadar önce gelmeliyim?', 'Randevu saatinde hazır olmanız yeterlidir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (45, 23, 'Tırnaklara zarar verir mi?', 'Doğru baz ve profesyonel çıkarma yöntemiyle tırnak sağlığı gözetilir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (46, 23, 'Randevuya ne kadar önce gelmeliyim?', 'Randevu saatinde hazır olmanız yeterlidir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (47, 24, 'Tırnaklara zarar verir mi?', 'Doğru baz ve profesyonel çıkarma yöntemiyle tırnak sağlığı gözetilir.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (48, 24, 'Randevuya ne kadar önce gelmeliyim?', 'Randevu saatinde hazır olmanız yeterlidir.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (49, 25, 'Paket içeriği değiştirilebilir mi?', 'Evet, ihtiyacınıza göre uzmanımızla görüşerek düzenleyebiliriz.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (50, 25, 'Düğün günü hizmeti verilir mi?', 'Detaylar için lütfen bizimle iletişime geçin.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (51, 26, 'Paket içeriği değiştirilebilir mi?', 'Evet, ihtiyacınıza göre uzmanımızla görüşerek düzenleyebiliriz.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (52, 26, 'Düğün günü hizmeti verilir mi?', 'Detaylar için lütfen bizimle iletişime geçin.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (53, 27, 'Paket içeriği değiştirilebilir mi?', 'Evet, ihtiyacınıza göre uzmanımızla görüşerek düzenleyebiliriz.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (54, 27, 'Düğün günü hizmeti verilir mi?', 'Detaylar için lütfen bizimle iletişime geçin.', 1);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (55, 28, 'Paket içeriği değiştirilebilir mi?', 'Evet, ihtiyacınıza göre uzmanımızla görüşerek düzenleyebiliriz.', 0);
INSERT INTO public.hizmet_sss (sss_id, hizmet_id, soru, cevap, sira) VALUES (56, 28, 'Düğün günü hizmeti verilir mi?', 'Detaylar için lütfen bizimle iletişime geçin.', 1);


-- Data for Name: iletisim_mesajlari; Type: TABLE DATA; Schema: public; Owner: -



-- Data for Name: randevu_hizmetleri; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (1, 21, 850.00, 45);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (2, 6, 1850.00, 60);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (3, 1, 2400.00, 45);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (4, 11, 1500.00, 50);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (5, 11, 1500.00, 50);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (5, 12, 1400.00, 45);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (6, 24, 400.00, 30);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (7, 8, 1300.00, 60);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (8, 16, 1350.00, 60);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (9, 6, 1850.00, 60);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (10, 16, 1350.00, 60);
INSERT INTO public.randevu_hizmetleri (randevu_id, hizmet_id, uygulanan_fiyat, uygulanan_sure_dk) VALUES (11, 1, 2400.00, 45);


-- Data for Name: uzman_hizmetleri; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 1);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 2);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 3);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 4);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 5);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 6);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 7);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 8);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 9);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 10);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (1, 26);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 11);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 12);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 13);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 14);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 15);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 16);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 17);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 18);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 19);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (2, 20);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 21);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 22);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 23);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 24);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 25);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 27);
INSERT INTO public.uzman_hizmetleri (uzman_id, hizmet_id) VALUES (3, 28);


-- Data for Name: uzman_izinleri; Type: TABLE DATA; Schema: public; Owner: -



-- Data for Name: uzman_molalari; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (1, 1, 2, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (2, 1, 3, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (3, 1, 4, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (4, 1, 5, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (5, 1, 6, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (6, 1, 7, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (7, 2, 2, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (8, 2, 3, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (9, 2, 4, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (10, 2, 5, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (11, 2, 6, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (12, 2, 7, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (13, 3, 3, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (14, 3, 4, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (15, 3, 5, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (16, 3, 6, '13:00:00', '14:00:00');
INSERT INTO public.uzman_molalari (mola_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (17, 3, 7, '13:00:00', '14:00:00');


-- Data for Name: uzman_vardiyalari; Type: TABLE DATA; Schema: public; Owner: -

INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (1, 1, 2, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (2, 1, 3, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (3, 1, 4, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (4, 1, 5, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (5, 1, 6, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (6, 1, 7, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (7, 2, 2, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (8, 2, 3, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (9, 2, 4, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (10, 2, 5, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (11, 2, 6, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (12, 2, 7, '09:30:00', '19:30:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (13, 3, 3, '10:00:00', '19:00:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (14, 3, 4, '10:00:00', '19:00:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (15, 3, 5, '10:00:00', '19:00:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (16, 3, 6, '10:00:00', '19:00:00');
INSERT INTO public.uzman_vardiyalari (vardiya_id, uzman_id, gun, baslangic_saati, bitis_saati) VALUES (17, 3, 7, '10:00:00', '19:00:00');


-- Name: bildirim_kuyrugu_bildirim_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.bildirim_kuyrugu_bildirim_id_seq', 1, false);


-- Name: denetim_kayitlari_denetim_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.denetim_kayitlari_denetim_id_seq', 1, false);


-- Name: galeri_gorselleri_gorsel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.galeri_gorselleri_gorsel_id_seq', 8, true);


-- Name: hizmet_sss_sss_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.hizmet_sss_sss_id_seq', 56, true);


-- Name: hizmetler_hizmet_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.hizmetler_hizmet_id_seq', 28, true);


-- Name: iletisim_mesajlari_mesaj_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.iletisim_mesajlari_mesaj_id_seq', 1, false);


-- Name: kampanyalar_kampanya_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.kampanyalar_kampanya_id_seq', 3, true);


-- Name: kategoriler_kategori_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.kategoriler_kategori_id_seq', 6, true);


-- Name: kullanicilar_kullanici_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.kullanicilar_kullanici_id_seq', 9, true);


-- Name: oturumlar_oturum_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.oturumlar_oturum_id_seq', 1, false);


-- Name: randevular_randevu_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.randevular_randevu_id_seq', 11, true);


-- Name: uzman_izinleri_izin_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.uzman_izinleri_izin_id_seq', 1, false);


-- Name: uzman_molalari_mola_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.uzman_molalari_mola_id_seq', 17, true);


-- Name: uzman_vardiyalari_vardiya_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.uzman_vardiyalari_vardiya_id_seq', 17, true);


-- Name: uzmanlar_uzman_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -

SELECT pg_catalog.setval('public.uzmanlar_uzman_id_seq', 3, true);


-- PostgreSQL database dump complete

\unrestrict vYgBgYpSsvufHefojYYsup52EJNSjpz5wkwFgfIg5OzzJM6dYKUxXE74wksf7WL

