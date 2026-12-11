"""Örnek (demo) veri. Gerçek salon bilgileri yönetim panelinden girilince bu veriler silinebilir.

Çalıştırma:  python -m nova.seed --sifirla      (veritabanını sıfırlar ve yeniden doldurur)

Önemli: Buradaki metinler DEMO içeriktir; sonuç vaat eden ifade içermemesine özen gösterilmiştir
(Reklam Kurulu uyumu, FR-25). Galeri görselleri gerçek müşteri fotoğrafı değil, örnek çizimlerdir.
"""
import os
import random
import sys
from datetime import date, timedelta

from . import ayarlar, zaman
from .db import baglan, sema_kur
from .guvenlik import parola_hashle

DEMO_PAROLA = "Nova2026!"
K = ayarlar.KATEGORILER

# (kategori, ad, süre_dk, fiyat, açıklama, cihaz, önerilen_seans, öne_çıkan)
HIZMETLER = [
    (K[0], "Buz Başlıklı Tüm Vücut Lazer", 45, 2400, "Soğutma başlıklı cihazla tüm vücutta uygulanan lazer epilasyon seansı.", "Soğutma başlıklı diyot lazer sistemi", 6, 1),
    (K[0], "Yüz Bölgesi Lazer", 20, 650, "Yüz bölgesine özel, kısa süreli lazer epilasyon seansı.", "Diyot lazer sistemi", 6, 0),
    (K[0], "Bacak Lazer (Tam)", 40, 1400, "Bacağın tamamını kapsayan lazer epilasyon seansı.", "Diyot lazer sistemi", 6, 0),
    (K[0], "Koltuk Altı Lazer", 15, 450, "Koltuk altı bölgesi için hızlı lazer epilasyon seansı.", "Diyot lazer sistemi", 6, 0),
    (K[0], "Bikini Bölgesi Lazer", 25, 800, "Bikini bölgesi için hijyenik koşullarda lazer epilasyon seansı.", "Diyot lazer sistemi", 6, 0),
    (K[1], "HydraFacial MD Cilt Yenileme", 60, 1850, "Temizleme, peeling ve nemlendirme adımlarını içeren profesyonel cilt bakımı.", "HydraFacial MD cihazı", 1, 1),
    (K[1], "Medikal Cilt Bakımı", 50, 1500, "Cilt tipinize göre uzmanımızın planladığı derinlemesine bakım.", "Profesyonel cilt bakım ekipmanı", 4, 0),
    (K[1], "Akne Karşıtı Cilt Bakımı", 60, 1300, "Sivilceye yatkın ciltler için temizleme ve dengeleme odaklı bakım.", "Profesyonel cilt bakım ekipmanı", 4, 0),
    (K[1], "Leke Protokolü", 45, 1700, "Ton eşitsizliği görünümüne yönelik uzman değerlendirmesiyle planlanan bakım.", "Profesyonel cilt bakım ekipmanı", 4, 0),
    (K[1], "Kimyasal Peeling", 30, 1100, "Cilt yüzeyini yenilemeye yönelik uzman kontrolünde peeling uygulaması.", "Medikal peeling solüsyonları", 3, 0),
    (K[2], "G5 Masajı & Lenf Drenaj", 50, 1500, "Vücut masajı ve lenf drenaj tekniklerini birleştiren bakım seansı.", "G5 masaj cihazı", 8, 1),
    (K[2], "Kavitasyon & Radyofrekans", 45, 1400, "Bölgesel bakım için kavitasyon ve radyofrekans cihaz uygulaması.", "Kavitasyon ve radyofrekans cihazı", 8, 0),
    (K[2], "Bölgesel İncelme Protokolü", 60, 1600, "Uzmanımızın planladığı, birden fazla cihazı içeren bölgesel bakım protokolü.", "Çoklu cihaz protokolü", 10, 0),
    (K[2], "Selülit Bakım Seansı", 45, 1250, "Cilt görünümünü destekleyen masaj ve cihaz kombinasyonlu bakım.", "Vakum masaj cihazı", 8, 0),
    (K[2], "Vücut Şekillendirme Masajı", 60, 1350, "Rahatlatıcı ve şekillendirmeyi destekleyen manuel masaj seansı.", "Manuel uygulama", 8, 0),
    (K[3], "İpek Kirpik & Keratin Lifting", 60, 1350, "Doğal kirpik görünümünü destekleyen lifting ve keratin bakımı.", "Organik keratin kompleksi", 1, 1),
    (K[3], "Kaş Laminasyonu", 45, 750, "Kaşlara düzenli ve dolgun görünüm kazandıran laminasyon uygulaması.", "Laminasyon seti", 1, 0),
    (K[3], "Microblading Kaş Tasarımı", 120, 3500, "Yüz hatlarınıza göre planlanan yarı kalıcı kaş tasarımı.", "Steril tek kullanımlık uç", 2, 0),
    (K[3], "Pudra Kaş Tasarımı", 120, 3800, "Daha yumuşak, pudralı görünümlü yarı kalıcı kaş tasarımı.", "Steril tek kullanımlık uç", 2, 0),
    (K[3], "Dudak Renklendirme", 90, 3200, "Dudak rengini yarı kalıcı pigmentlerle destekleyen uygulama.", "Steril tek kullanımlık uç", 2, 0),
    (K[4], "Medikal Manikür & Kalıcı Oje", 45, 850, "Medikal teknikle el bakımı ve kalıcı oje uygulaması.", "UV/LED oje stüdyosu ekipmanı", 1, 0),
    (K[4], "Medikal Pedikür", 60, 950, "Ayak bakımı ve tırnak sağlığına yönelik medikal pedikür.", "Medikal pedikür seti", 1, 0),
    (K[4], "Protez Tırnak", 90, 1200, "Tırnak uzatma ve şekillendirme uygulaması.", "Protez tırnak ekipmanı", 1, 0),
    (K[4], "Nail Art & Bakım", 30, 400, "Kalıcı oje üzerine tasarım ve bakım uygulaması.", "Nail art ekipmanı", 1, 0),
    (K[5], "VIP Gelin Paketi", 180, 9500, "Gün öncesi hazırlığı kapsayan kapsamlı gelin bakım paketi.", "Paket içeriğine göre değişir", 1, 0),
    (K[5], "Gelin Cilt Hazırlık Protokolü", 90, 3900, "Düğün öncesi cilt bakımını planlı seanslarla destekleyen protokol.", "Profesyonel cilt bakım ekipmanı", 3, 0),
    (K[5], "Nişan & Kına Hazırlık Paketi", 120, 3200, "Nişan ve kına öncesi el, ayak ve cilt bakımı paketi.", "Paket içeriğine göre değişir", 1, 0),
    (K[5], "Özel Gün Işıltı Paketi", 90, 2400, "Özel günler öncesi hızlı bakım ve hazırlık paketi.", "Paket içeriğine göre değişir", 1, 0),
]

ONCESI_SONRASI = {
    K[0]: "Seans öncesi bölgeyi tıraş edin; güneşlenmekten ve ciltte tahrişten kaçının. Seans sonrası birkaç gün sıcak ortam, sauna ve güneşten uzak durun.",
    K[1]: "Seans öncesi cildinizde tahriş veya yara varsa uzmanımıza bildirin. Seans sonrası güneş koruyucu kullanın.",
    K[2]: "Seans öncesi bol su için ve ağır yemekten kaçının. Seans sonrası bol su tüketin.",
    K[3]: "Alerji veya cilt hassasiyetinizi randevu notunda mutlaka belirtin. Seans sonrası bölgeyi uzmanımızın önerdiği şekilde koruyun.",
    K[4]: "Tırnaklarda enfeksiyon varsa uygulama yapılmaz; lütfen önceden bildirin.",
    K[5]: "Paket içeriği ve seans planı için randevu öncesi uzmanımızla görüşmeniz önerilir.",
}
SSS = {
    K[0]: [("Kaç seans gerekir?", "Önerilen seans sayısı kişiden kişiye değişir; uzmanımız ilk değerlendirmede sizin için planlama yapar."),
           ("Seans ağrılı mıdır?", "Hissedilen konfor kişiye ve bölgeye göre farklılık gösterir; cihazın soğutma sistemi konforu destekler.")],
    K[1]: [("Cildim hassas, uygulama yapılabilir mi?", "Hassasiyetinizi randevu notunda belirtin; uzmanımız uygun yöntemi seçer."),
           ("Seans sonrası makyaj yapabilir miyim?", "Bu konuda uzmanımızın seans sonrası önerilerine uymanız gerekir.")],
    K[2]: [("Sonuçlar herkes için aynı mıdır?", "Hayır; sonuçlar kişinin vücut yapısına ve yaşam tarzına göre farklılık gösterir."),
           ("Hamilelikte uygulanır mı?", "Hamilelik veya sağlık sorununuz varsa lütfen randevudan önce bizi arayın.")],
    K[3]: [("Alerjim varsa ne yapmalıyım?", "Randevu notu alanına yazın; ayrıca uygulama öncesi uzmanımızla konuşun."),
           ("Uygulama ne kadar sürer?", "Hizmet süresi bu sayfada belirtilmiştir; hazırlık süresi bunun üzerine eklenebilir.")],
    K[4]: [("Tırnaklara zarar verir mi?", "Doğru baz ve profesyonel çıkarma yöntemiyle tırnak sağlığı gözetilir."),
           ("Randevuya ne kadar önce gelmeliyim?", "Randevu saatinde hazır olmanız yeterlidir.")],
    K[5]: [("Paket içeriği değiştirilebilir mi?", "Evet, ihtiyacınıza göre uzmanımızla görüşerek düzenleyebiliriz."),
           ("Düğün günü hizmeti verilir mi?", "Detaylar için lütfen bizimle iletişime geçin.")],
}

# uzman -> hizmet sırası (HIZMETLER listesindeki 1 tabanlı numaralar)
UZMANLAR = [
    # (ad, eposta, tel, unvan, deneyim, biyografi, gün_kümesi, başlangıç, bitiş, hizmet_no'ları)
    ("Selin Kaya", "selin.kaya@novabeauty.test", "05320000011", "Baş Estetisyen • Cilt & Lazer Uzmanı", 8,
     "Cilt bakımı ve lazer epilasyon alanlarında çalışır. (Demo biyografi)", {2, 3, 4, 5, 6, 7}, "09:30", "19:30",
     list(range(1, 11)) + [26]),
    ("Zeynep Demir", "zeynep.demir@novabeauty.test", "05320000012", "Kıdemli Estetisyen • Vücut & Kirpik", 6,
     "Bölgesel incelme ve kaş-kirpik tasarımı alanlarında çalışır. (Demo biyografi)", {2, 3, 4, 5, 6, 7}, "09:30", "19:30",
     list(range(11, 21))),
    ("Ece Arslan", "ece.arslan@novabeauty.test", "05320000013", "Tırnak Stüdyosu & Gelin Bakım Uzmanı", 5,
     "Tırnak stüdyosu ve gelin paketleri alanlarında çalışır. (Demo biyografi)", {3, 4, 5, 6, 7}, "10:00", "19:00",
     [21, 22, 23, 24, 25, 27, 28]),
]
UYELER = [
    ("Ayşe Yılmaz", "ayse.yilmaz@ornek.com", "05324102211"),
    ("Merve Öztürk", "merve.ozturk@ornek.com", "05320000021"),
    ("Bilge Çelik", "bilge.celik@ornek.com", "05320000022"),
    ("Elif Demir", "elif.demir@ornek.com", "05320000023"),
]
GALERI = [  # (kategori, hizmet_no)
    ("Cilt Bakımı", 6), ("Cilt Bakımı", 8), ("Bölgesel İncelme", 11),
    ("Bölgesel İncelme", 13), ("Kalıcı Makyaj", 16), ("Kalıcı Makyaj", 18),
    ("Tırnak Stüdyosu", 21), ("Tırnak Stüdyosu", 24),
]


def galeri_svg_uret():
    """Gerçek fotoğraf yerine kullanılan örnek görseller (frontend/public/img/galeri/)."""
    klasor = os.path.join(ayarlar.KOK, "frontend", "public", "img", "galeri")
    os.makedirs(klasor, exist_ok=True)
    for i in range(1, len(GALERI) + 1):
        for ad, renk1, renk2, etiket in (("once", "#cdbcc0", "#a99298", "ÖNCESİ"), ("sonra", "#f4cfd6", "#c97a8c", "SONRASI")):
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450">'
                   f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{renk1}"/>'
                   f'<stop offset="1" stop-color="{renk2}"/></linearGradient></defs>'
                   f'<rect width="600" height="450" fill="url(#g)"/>'
                   f'<text x="300" y="215" text-anchor="middle" font-family="Georgia,serif" font-size="44" fill="#fff" '
                   f'letter-spacing="4">{etiket}</text>'
                   f'<text x="300" y="255" text-anchor="middle" font-family="Arial,sans-serif" font-size="18" fill="#fff" '
                   f'opacity=".85">Örnek görsel #{i}</text></svg>')
            with open(os.path.join(klasor, f"{i}_{ad}.svg"), "w", encoding="utf-8") as f:
                f.write(svg)


def _gecerli_gun(baslangic, gunler, yon):
    d = baslangic
    while d.isoweekday() not in gunler:
        d += timedelta(days=yon)
    return d


def tohum(con, simdi=None):
    simdi = simdi or zaman.simdi()
    bugun = simdi.date()
    sema_kur(con)
    if con.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0]:
        return False
    parola = parola_hashle(DEMO_PAROLA)
    rol = {"uye": 1, "uzman": 2, "on_buro": 3, "yonetici": 4}
    random.seed(7)

    def kullanici(ad, eposta, tel, r, kvkk=True):
        return con.execute(
            "INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, kvkk_onay_tarihi, olusturma_tarihi) "
            "VALUES (?,?,?,?,?,?,?)",
            (rol[r], ad, eposta, tel, parola, zaman.iso(simdi) if kvkk else None, zaman.iso(simdi))).lastrowid

    con.execute("BEGIN")
    kullanici("Salon Yöneticisi", "yonetici@novabeauty.test", "05320000001", "yonetici")
    kullanici("Ön Büro Sorumlusu", "onburo@novabeauty.test", "05320000002", "on_buro")

    kat_id = {}
    for kat in K:
        kat_id[kat] = con.execute("INSERT INTO kategoriler (kategori_adi, kisa_ad) VALUES (?,?)",
                                  (kat, ayarlar.KISA_AD[kat])).lastrowid
    hizmet_idleri, hizmet_kat = [], []
    for kat, ad, sure, fiyat, acik, cihaz, seans, one in HIZMETLER:
        hid = con.execute(
            "INSERT INTO hizmetler (kategori_id, hizmet_adi, aciklama, cihaz_bilgisi, onerilen_seans, fiyat, "
            "sure_dk, one_cikan_mi, islem_oncesi_sonrasi) VALUES (?,?,?,?,?,?,?,?,?)",
            (kat_id[kat], ad, acik, cihaz, seans, fiyat, sure, bool(one), ONCESI_SONRASI[kat])).lastrowid
        hizmet_idleri.append(hid)
        hizmet_kat.append(kat_id[kat])
        for sira, (s_, c_) in enumerate(SSS[kat]):
            con.execute("INSERT INTO hizmet_sss (hizmet_id, soru, cevap, sira) VALUES (?,?,?,?)", (hid, s_, c_, sira))

    uzman_ids = []
    for ad, ep, tel, unvan, deneyim, bio, gunler, bas, bit, hizmet_nolari in UZMANLAR:
        kid = kullanici(ad, ep, tel, "uzman")
        alanlar = ", ".join(dict.fromkeys(ayarlar.KISA_AD[HIZMETLER[n - 1][0]] for n in hizmet_nolari))
        uid = con.execute("INSERT INTO uzmanlar (kullanici_id, unvan, deneyim_yili, uzmanlik_alanlari, biyografi) VALUES (?,?,?,?,?)",
                          (kid, unvan, deneyim, alanlar, bio)).lastrowid
        uzman_ids.append(uid)
        for no in hizmet_nolari:
            con.execute("INSERT INTO uzman_hizmetleri VALUES (?,?)", (uid, hizmet_idleri[no - 1]))
        for gun in sorted(gunler):
            con.execute("INSERT INTO uzman_vardiyalari (uzman_id, gun, baslangic_saati, bitis_saati) VALUES (?,?,?,?)",
                        (uid, gun, bas, bit))
            # Her çalışma gününde 13:00-14:00 öğle molası (haftalık tekrar eden blok)
            con.execute("INSERT INTO uzman_molalari (uzman_id, gun, baslangic_saati, bitis_saati) VALUES (?,?,?,?)",
                        (uid, gun, "13:00", "14:00"))

    uye_ids = [kullanici(ad, ep, tel, "uye") for ad, ep, tel in UYELER]

    # Kampanyalar (biri bilerek süresi dolmuş: tarih filtresini ve gece işini göstermek için)
    kamp = [("Hoş Geldin Fırsatı", "Kampanya süresince randevunuzda %15 indirim uygulanır.", 15, None, -5, 60),
            ("Gelin Paketi Fırsatı", "VIP Gelin Paketi kampanya süresince paket fiyatıyla sunulur.", None, 8900, -5, 90),
            ("Yaz Fırsatı (süresi doldu)", "Bu kampanyanın süresi dolmuştur.", 10, None, -60, -30)]
    for baslik, icerik, oran, paket, b, s_ in kamp:
        con.execute("INSERT INTO kampanyalar (kampanya_adi, icerik_aciklamasi, indirim_orani, paket_fiyati, baslangic_tarihi, "
                    "bitis_tarihi) VALUES (?,?,?,?,?,?)",
                    (baslik, icerik, oran, paket, str(bugun + timedelta(days=b)), str(bugun + timedelta(days=s_))))

    for i, (kat, no) in enumerate(GALERI, 1):
        con.execute("INSERT INTO galeri_gorselleri (kategori_id, once_resim, sonra_resim, musteri_yayin_onayi) "
                    "VALUES (?,?,?,TRUE)", (hizmet_kat[no - 1], f"/img/galeri/{i}_once.svg", f"/img/galeri/{i}_sonra.svg"))

    # ---- Örnek randevular ----
    hbil = {i + 1: hid for i, hid in enumerate(hizmet_idleri)}
    selin, zeynep, ece = uzman_ids
    gun_kume = {selin: {2, 3, 4, 5, 6, 7}, zeynep: {2, 3, 4, 5, 6, 7}, ece: {3, 4, 5, 6, 7}}

    def randevu(uye, uzman, nolar, gun_farki, saat, durum, notu=None, kaynak="web"):
        d = _gecerli_gun(bugun + timedelta(days=gun_farki), gun_kume[uzman], 1 if gun_farki > 0 else -1)
        satir = [HIZMETLER[n - 1] for n in nolar]
        sure = sum(s[2] for s in satir)
        fiyat = sum(s[3] for s in satir)
        h, m = map(int, saat.split(":"))
        bitis = f"{(h * 60 + m + sure) // 60:02d}:{(h * 60 + m + sure) % 60:02d}"
        ref = f"NB-{d.year}-{random.randint(0, 9999):04d}"
        rid = con.execute(
            """INSERT INTO randevular (referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati,
               bitis_saati, uygulanan_fiyat, uygulanan_sure_dk, musteri_notu, durum, olusturma_tarihi, kaynak)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (ref, uye, uzman, str(d), saat, bitis, fiyat, sure, notu, durum,
             zaman.iso(simdi - timedelta(days=5)), kaynak)).lastrowid
        for n, s in zip(nolar, satir):
            con.execute("INSERT INTO randevu_hizmetleri VALUES (?,?,?,?)", (rid, hbil[n], s[3], s[2]))

    a, m_, b, e = uye_ids
    randevu(a, ece, [21], -19, "15:00", "Tamamlandi")
    randevu(a, selin, [6], -40, "11:00", "Tamamlandi", "Hafif hassasiyetim mevcut")
    randevu(m_, selin, [1], -12, "10:00", "Tamamlandi")
    randevu(m_, zeynep, [11], -9, "14:00", "Tamamlandi", None, "manuel")
    randevu(b, zeynep, [11, 12], -6, "11:00", "Tamamlandi")
    randevu(b, ece, [24], -4, "16:00", "Gelmedi")
    randevu(e, selin, [8], -3, "15:00", "IptalEdildi")
    randevu(e, zeynep, [16], -15, "10:30", "Tamamlandi")
    randevu(a, selin, [6], 2, "14:00", "Onaylandi", "Tıbbi geçmişimde hafif hassasiyet mevcut")
    randevu(a, zeynep, [16], 1, "11:00", "HatirlatmaGonderildi", "Doğal görünüm tercih ediyorum")
    randevu(m_, selin, [1], 3, "16:00", "Onaylandi")
    con.execute("COMMIT")
    galeri_svg_uret()
    return True


if __name__ == "__main__":
    if "--sifirla" in sys.argv:
        from .db import PG_MODU
        if PG_MODU:
            _c = baglan()
            _c.execute("DROP SCHEMA public CASCADE")
            _c.execute("CREATE SCHEMA public")
            _c.close()
        else:
            for ek in ("", "-wal", "-shm"):
                if os.path.exists(ayarlar.DB_YOLU + ek):
                    os.remove(ayarlar.DB_YOLU + ek)
    con = baglan()
    print("Örnek veri yüklendi." if tohum(con) else "Veritabanı dolu; --sifirla ile sıfırlayabilirsin.")
