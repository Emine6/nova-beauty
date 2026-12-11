"""Yönetim uçları (FR-16 – FR-21). Hepsi /api/admin/* altındadır.

Her istekte sıra: kimlik (401) -> rol (403) -> kaynak. Üye veya uzman belirteciyle bu uçlara erişilemez.
Ön büro (on_buro): takvim, randevu durumu, manuel randevu, vardiya/mola/izin, bildirim uyarıları.
Yönetici (yonetici): ön büronun her şeyi + hizmet/fiyat, kampanya, galeri, uzman profili, üye analizi, denetim kaydı.
"""
import os
import re
import secrets
from datetime import timedelta

from flask import Blueprint, g, jsonify, make_response, request

from . import ayarlar, bildirim, randevu_motoru as rm, zaman
from .api_ortak import bayrak, govde, para, sayfa_cevabi, sayfalama, tam
from .api_randevu import _cikti
from .db import db, islem
from .guvenlik import denetim, eposta_gecerli, mevcut_kullanici, telefon_normalle
from .hatalar import Bulunamadi, IsKurali, hata_json

bp = Blueprint("admin", __name__, url_prefix="/api/admin")

YALNIZ_YONETICI = ("/services", "/campaigns", "/gallery", "/analytics", "/members", "/audit-log")


@bp.before_request
def yetki_kontrolu():
    kul = mevcut_kullanici()
    if not kul:
        return jsonify(hata_json(401, "Bu işlem için oturum açmalısınız.")), 401
    if kul["rol"] not in ayarlar.PERSONEL:
        return jsonify(hata_json(403, "Bu işlem için yetkiniz yok.")), 403
    if kul["rol"] == ayarlar.ROL_ON_BURO and _yalniz_yonetici(request.path, request.method):
        return jsonify(hata_json(403, "Bu işlem yalnızca salon yöneticisine açıktır.")), 403


def _yalniz_yonetici(yol, metot):
    p = yol[len("/api/admin"):]
    if p.startswith(YALNIZ_YONETICI):
        return True
    # uzman profili (unvan, biyografi, hizmet atama) yönetici işidir; vardiya/izin ön bürodadır
    if re.fullmatch(r"/experts/\d+", p) and metot != "GET":
        return True
    return False


# ---------------------------------------------------------------- özet ve randevular
@bp.get("/summary")
def ozet():
    con = db()
    tarih = request.args.get("date") or zaman.bugun().isoformat()
    rm.tarih_al(tarih)
    sayac = {r["durum"]: r["n"] for r in con.execute(
        "SELECT durum, COUNT(*) AS n FROM randevular WHERE randevu_tarihi = ? GROUP BY durum", (tarih,))}
    son30 = (zaman.bugun() - timedelta(days=30)).isoformat()
    kaynak = {r["kaynak"]: r["n"] for r in con.execute(
        "SELECT kaynak, COUNT(*) AS n FROM randevular WHERE randevu_tarihi >= ? AND durum != 'IptalEdildi' GROUP BY kaynak",
        (son30,))}
    toplam_k = sum(kaynak.values())
    return jsonify(
        tarih=tarih, toplam=sum(sayac.values()),
        aktif=sayac.get("Onaylandi", 0) + sayac.get("HatirlatmaGonderildi", 0), islemde=sayac.get("Islemde", 0),
        tamamlanan=sayac.get("Tamamlandi", 0), gelmedi=sayac.get("Gelmedi", 0), iptal=sayac.get("IptalEdildi", 0),
        web_payi=round(100 * kaynak.get("web", 0) / toplam_k) if toplam_k else None,   # Bölüm 3.1 başarı ölçütü
        web=kaynak.get("web", 0), manuel=kaynak.get("manuel", 0),
        basarisiz_bildirim=con.execute("SELECT COUNT(*) FROM bildirim_kuyrugu WHERE durum='Basarisiz'").fetchone()[0])


@bp.get("/appointments")
def randevular():
    """Yönetim takvimi. Süzgeçler: date, status, expertId. Sayfalama: page, pageSize."""
    kosul, par = [], []
    if request.args.get("date") or not request.args.get("status"):
        tarih = request.args.get("date") or zaman.bugun().isoformat()
        rm.tarih_al(tarih)
        kosul.append("r.randevu_tarihi = ?")
        par.append(tarih)
    if request.args.get("status"):
        kosul.append("r.durum = ?")
        par.append(request.args["status"])
    if request.args.get("expertId"):
        kosul.append("r.uzman_id = ?")
        par.append(int(request.args["expertId"]) if request.args["expertId"].isdigit() else 0)
    nerede = " WHERE " + " AND ".join(kosul) if kosul else ""
    sayfa, boyut, ofset = sayfalama(varsayilan=200)
    toplam = db().execute("SELECT COUNT(*) FROM randevular r" + nerede, par).fetchone()[0]
    satirlar = db().execute(rm.LISTE_SQL + nerede + " ORDER BY r.randevu_tarihi, r.baslangic_saati, r.uzman_id LIMIT ? OFFSET ?",
                            par + [boyut, ofset])
    return jsonify(sayfa_cevabi([_cikti(dict(r)) for r in satirlar], sayfa, boyut, toplam))


def _danisan(con, v):
    """Manuel randevuda danışanı bulur ya da oluşturur (telefonla gelen, üyeliği olmayan müşteri)."""
    if v.get("musteri_id"):
        k = con.execute("SELECT kullanici_id FROM kullanicilar WHERE kullanici_id=? AND rol_id=1", (v["musteri_id"],)).fetchone()
        if not k:
            raise Bulunamadi("Danışan bulunamadı.")
        return k["kullanici_id"]
    tel = telefon_normalle(v.get("telefon"))
    ad = (v.get("ad_soyad") or "").strip()
    if not tel:
        raise IsKurali("Geçerli bir telefon numarası girin.")
    k = con.execute("SELECT kullanici_id FROM kullanicilar WHERE telefon = ?", (tel,)).fetchone()
    if k:
        return k["kullanici_id"]
    if len(ad) < 2:
        raise IsKurali("Yeni danışan için ad soyad girin.")
    eposta = (v.get("eposta") or "").strip().lower()
    if not eposta_gecerli(eposta) or con.execute("SELECT 1 FROM kullanicilar WHERE eposta=?", (eposta,)).fetchone():
        eposta = f"misafir-{tel}@nova.local"
    # Parola özeti '!' = bu hesaba giriş yapılamaz. Danışan isterse "Kayıt Ol" ile kendi hesabını açar.
    return con.execute("INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, olusturma_tarihi) "
                       "VALUES (1,?,?,?,'!',?)", (ad[:80], eposta, tel, zaman.iso(zaman.simdi()))).lastrowid


@bp.post("/appointments")
def manuel_randevu():
    """FR-18: telefonla/yüzyüze alınan randevu. Aynı çakışma kontrolü uygulanır (dolu saate kayıt -> 409)."""
    v = govde()
    con = db()
    with islem(con):
        musteri = _danisan(con, v)
    ozet = rm.randevu_olustur(
        con, musteri_id=musteri, hizmet_idleri=v.get("serviceIds") or [],
        uzman_id=int(v.get("expertId") or 0) or None, tarih=v.get("date"), saat=v.get("time"),
        musteri_notu=v.get("note"), kampanya_id=None, kaynak="manuel")
    denetim("randevu.manuel_olustur", "randevu", ozet["randevu_id"])
    return jsonify(randevu=_cikti(ozet), mesaj="Randevu takvime eklendi."), 201


@bp.patch("/appointments/<int:rid>/status")
def durum(rid):
    yeni = govde().get("status")
    r = rm.durum_degistir(db(), rid, yeni)
    denetim("randevu.durum", "randevu", rid, f"-> {yeni}")
    return jsonify(randevu=_cikti(r))


@bp.patch("/appointments/<int:rid>/reschedule")
def ertele(rid):
    v = govde()
    r = rm.randevu_ertele(db(), rid, g.kullanici, v.get("date"), v.get("time"))
    denetim("randevu.ertele", "randevu", rid)
    return jsonify(randevu=_cikti(r))


# ---------------------------------------------------------------- hizmetler (FR-20)
def _hizmet_alanlari(v):
    ad = (v.get("hizmet_adi") or "").strip()
    if len(ad) < 2:
        raise IsKurali("Hizmet adı zorunludur.")
    if not db().execute("SELECT 1 FROM kategoriler WHERE kategori_id = ?", (v.get("kategori_id"),)).fetchone():
        raise IsKurali("Geçerli bir kategori seçin.")
    return dict(kategori_id=int(v["kategori_id"]), hizmet_adi=ad[:120], aciklama=(v.get("aciklama") or "")[:1000],
                cihaz_bilgisi=(v.get("cihaz_bilgisi") or "")[:200], onerilen_seans=tam(v.get("onerilen_seans") or 1, "Seans sayısı"),
                fiyat=para(v.get("fiyat")), sure_dk=tam(v.get("sure_dk"), "Süre"),
                one_cikan_mi=bayrak(v.get("one_cikan_mi")), aktif_mi=bayrak(v.get("aktif_mi", 1)),
                islem_oncesi_sonrasi=(v.get("islem_oncesi_sonrasi") or "")[:1000])


def _sss_yaz(con, hid, liste):
    con.execute("DELETE FROM hizmet_sss WHERE hizmet_id=?", (hid,))
    for i, s in enumerate(liste or []):
        soru, cevap = (s.get("soru") or "").strip(), (s.get("cevap") or "").strip()
        if soru and cevap:
            con.execute("INSERT INTO hizmet_sss (hizmet_id, soru, cevap, sira) VALUES (?,?,?,?)", (hid, soru[:200], cevap[:1000], i))


@bp.get("/services")
def hizmetler():
    liste = []
    for h in db().execute("""SELECT h.*, k.kategori_adi FROM hizmetler h JOIN kategoriler k ON k.kategori_id = h.kategori_id
                             ORDER BY h.aktif_mi DESC, h.hizmet_id"""):
        d = dict(h)
        d["sss"] = [dict(s) for s in db().execute("SELECT soru, cevap FROM hizmet_sss WHERE hizmet_id=? ORDER BY sira", (h["hizmet_id"],))]
        liste.append(d)
    return jsonify(liste)


@bp.post("/services")
def hizmet_ekle():
    v = govde()
    a = _hizmet_alanlari(v)
    con = db()
    with islem(con):
        hid = con.execute(f"INSERT INTO hizmetler ({','.join(a)}) VALUES ({','.join('?' * len(a))})", list(a.values())).lastrowid
        _sss_yaz(con, hid, v.get("sss"))
    denetim("hizmet.olustur", "hizmet", hid)
    return jsonify(hizmet_id=hid, mesaj="Hizmet eklendi."), 201


@bp.patch("/services/<int:hid>")
def hizmet_guncelle(hid):
    """Fiyat/süre değişikliği YALNIZCA yeni randevulara yansır: eski randevular kendi `uygulanan_fiyat`
    ve `uygulanan_sure_dk` değerlerini taşıdığı için bu UPDATE onlara dokunmaz (FR-20, TC-07)."""
    v = govde()
    con = db()
    with islem(con):
        eski = con.execute("SELECT * FROM hizmetler WHERE hizmet_id=?", (hid,)).fetchone()
        if not eski:
            raise Bulunamadi("Hizmet bulunamadı.")
        a = _hizmet_alanlari({**dict(eski), **v})      # kısmi güncelleme: gönderilmeyen alan eski değerini korur
        con.execute(f"UPDATE hizmetler SET {','.join(k + '=?' for k in a)} WHERE hizmet_id=?", list(a.values()) + [hid])
        if "sss" in v:
            _sss_yaz(con, hid, v.get("sss"))
    denetim("hizmet.guncelle", "hizmet", hid, f"fiyat={a['fiyat']} sure={a['sure_dk']}")
    return jsonify(mesaj="Hizmet güncellendi.")


@bp.delete("/services/<int:hid>")
def hizmet_pasife_al(hid):
    """Fiziksel silme YOK: aktif_mi = false (mantıksal pasifleştirme). Geçmiş randevular bozulmaz."""
    if not db().execute("SELECT 1 FROM hizmetler WHERE hizmet_id=?", (hid,)).fetchone():
        raise Bulunamadi("Hizmet bulunamadı.")
    db().execute("UPDATE hizmetler SET aktif_mi=FALSE, one_cikan_mi=FALSE WHERE hizmet_id=?", (hid,))
    denetim("hizmet.pasife_al", "hizmet", hid)
    return make_response("", 204)


# ---------------------------------------------------------------- kampanyalar (FR-21)
def _kampanya_alanlari(v):
    ad = (v.get("kampanya_adi") or "").strip()
    if len(ad) < 2:
        raise IsKurali("Kampanya adı zorunludur.")
    rm.tarih_al(v.get("baslangic_tarihi")), rm.tarih_al(v.get("bitis_tarihi"))
    if v["bitis_tarihi"] < v["baslangic_tarihi"]:
        raise IsKurali("Bitiş tarihi başlangıçtan önce olamaz.")
    oran = para(v["indirim_orani"], "İndirim oranı") if v.get("indirim_orani") not in (None, "") else None
    paket = para(v["paket_fiyati"], "Paket tutarı") if v.get("paket_fiyati") not in (None, "") else None
    if oran is None and paket is None:
        raise IsKurali("İndirim oranı veya paket tutarından birini girin.")
    if oran is not None and oran > 100:
        raise IsKurali("İndirim oranı 100'den büyük olamaz.")
    return dict(kampanya_adi=ad[:120], icerik_aciklamasi=(v.get("icerik_aciklamasi") or "")[:600], indirim_orani=oran,
                paket_fiyati=paket, baslangic_tarihi=v["baslangic_tarihi"], bitis_tarihi=v["bitis_tarihi"],
                aktif_mi=bayrak(v.get("aktif_mi", 1)))


@bp.get("/campaigns")
def kampanyalar():
    return jsonify([dict(k) for k in db().execute("SELECT * FROM kampanyalar ORDER BY aktif_mi DESC, bitis_tarihi DESC")])


@bp.post("/campaigns")
def kampanya_ekle():
    a = _kampanya_alanlari(govde())
    kid = db().execute(f"INSERT INTO kampanyalar ({','.join(a)}) VALUES ({','.join('?' * len(a))})", list(a.values())).lastrowid
    denetim("kampanya.olustur", "kampanya", kid)
    return jsonify(kampanya_id=kid, mesaj="Kampanya yayınlandı."), 201


@bp.patch("/campaigns/<int:kid>")
def kampanya_guncelle(kid):
    eski = db().execute("SELECT * FROM kampanyalar WHERE kampanya_id=?", (kid,)).fetchone()
    if not eski:
        raise Bulunamadi("Kampanya bulunamadı.")
    a = _kampanya_alanlari({**dict(eski), **govde()})
    db().execute(f"UPDATE kampanyalar SET {','.join(k + '=?' for k in a)} WHERE kampanya_id=?", list(a.values()) + [kid])
    denetim("kampanya.guncelle", "kampanya", kid)
    return jsonify(mesaj="Kampanya güncellendi.")


@bp.delete("/campaigns/<int:kid>")
def kampanya_pasife_al(kid):
    db().execute("UPDATE kampanyalar SET aktif_mi=FALSE WHERE kampanya_id=?", (kid,))
    denetim("kampanya.pasife_al", "kampanya", kid)
    return make_response("", 204)


# ---------------------------------------------------------------- galeri (FR-21, KVKK kontrollü)
_URI = re.compile(r"^(https?://|/img/|/uploads/)\S+$")


@bp.get("/gallery")
def galeri():
    return jsonify([dict(r) for r in db().execute(
        """SELECT g.*, k.kategori_adi, k.kisa_ad FROM galeri_gorselleri g JOIN kategoriler k ON k.kategori_id = g.kategori_id
           ORDER BY g.aktif_mi DESC, g.gorsel_id DESC""")])


@bp.post("/gallery")
def galeri_ekle():
    v = govde()
    # FR-21: yazılı yayın onayı kutusu işaretlenmeden görsel KAYDEDİLMEZ (sunucu tarafı kontrol)
    if v.get("musteri_yayin_onayi") is not True:
        raise IsKurali("Müşteriden yazılı KVKK ve yayın onam formu alındığını onaylamadan görsel yayınlanamaz.")
    once, sonra = (v.get("once_resim") or "").strip(), (v.get("sonra_resim") or "").strip()
    if not (_URI.match(once) and _URI.match(sonra)):
        raise IsKurali("Öncesi ve sonrası görselleri zorunludur.")
    if not db().execute("SELECT 1 FROM kategoriler WHERE kategori_id = ?", (v.get("kategori_id"),)).fetchone():
        raise IsKurali("Geçerli bir kategori seçin.")
    gid = db().execute("INSERT INTO galeri_gorselleri (kategori_id, once_resim, sonra_resim, musteri_yayin_onayi) "
                       "VALUES (?,?,?,TRUE)", (int(v["kategori_id"]), once, sonra)).lastrowid
    denetim("galeri.olustur", "galeri", gid)
    return jsonify(gorsel_id=gid, mesaj="Görsel yayına alındı."), 201


@bp.delete("/gallery/<int:gid>")
def galeri_pasife_al(gid):
    db().execute("UPDATE galeri_gorselleri SET aktif_mi=FALSE WHERE gorsel_id=?", (gid,))
    denetim("galeri.kaldir", "galeri", gid)
    return make_response("", 204)


_IMZA = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png"}


@bp.post("/gallery/upload")
def galeri_yukle():
    """Görsel yükleme. Dosya uzantısına değil İÇERİĞİNE (ilk baytlar) bakılır; yalnızca JPG/PNG/WebP kabul edilir."""
    f = request.files.get("dosya")
    if not f:
        raise IsKurali("Dosya seçilmedi.")
    ham = f.read(5 * 1024 * 1024 + 1)
    if len(ham) > 5 * 1024 * 1024:
        raise IsKurali("Dosya 5 MB'dan büyük olamaz.", 413)
    uz = next((e for imza, e in _IMZA.items() if ham.startswith(imza)), None)
    if not uz and ham[:4] == b"RIFF" and ham[8:12] == b"WEBP":
        uz = "webp"
    if not uz:
        raise IsKurali("Yalnızca JPG, PNG veya WebP görsel yükleyebilirsiniz.")
    klasor = os.path.join(ayarlar.VERI_DIZINI, "yuklemeler")
    os.makedirs(klasor, exist_ok=True)
    ad = f"{secrets.token_hex(8)}.{uz}"
    with open(os.path.join(klasor, ad), "wb") as dosya:
        dosya.write(ham)
    return jsonify(url=f"/uploads/{ad}"), 201


# ---------------------------------------------------------------- uzmanlar, vardiya, mola, izin (FR-19)
def _vardiya_bilgisi(con, uid):
    return {
        "shifts": [dict(r) for r in con.execute("SELECT gun, baslangic_saati, bitis_saati FROM uzman_vardiyalari "
                                                "WHERE uzman_id=? ORDER BY gun", (uid,))],
        "breaks": [dict(r) for r in con.execute("SELECT mola_id, gun, baslangic_saati, bitis_saati FROM uzman_molalari "
                                                "WHERE uzman_id=? ORDER BY gun, baslangic_saati", (uid,))],
        "leaves": [dict(r) for r in con.execute("SELECT * FROM uzman_izinleri WHERE uzman_id=? AND bitis_tarihi >= ? "
                                                "ORDER BY baslangic_tarihi LIMIT 60", (uid, zaman.bugun().isoformat()))]}


@bp.get("/experts")
def uzmanlar():
    con = db()
    cikti = []
    for u in con.execute("SELECT u.*, k.ad_soyad FROM uzmanlar u JOIN kullanicilar k ON k.kullanici_id=u.kullanici_id ORDER BY u.uzman_id"):
        d = dict(u)
        d["hizmet_idleri"] = [r[0] for r in con.execute("SELECT hizmet_id FROM uzman_hizmetleri WHERE uzman_id=?", (u["uzman_id"],))]
        d.update(_vardiya_bilgisi(con, u["uzman_id"]))
        cikti.append(d)
    return jsonify(cikti)


@bp.put("/experts/<int:uid>")
def uzman_guncelle(uid):
    v = govde()
    con = db()
    with islem(con):
        if not con.execute("SELECT 1 FROM uzmanlar WHERE uzman_id=?", (uid,)).fetchone():
            raise Bulunamadi("Uzman bulunamadı.")
        con.execute("UPDATE uzmanlar SET unvan=?, deneyim_yili=?, biyografi=?, sertifikalar=?, uzmanlik_alanlari=?, aktif_mi=? WHERE uzman_id=?",
                    ((v.get("unvan") or "").strip()[:120] or "Uzman", tam(v.get("deneyim_yili") or 0, "Deneyim", 0),
                     (v.get("biyografi") or "")[:800], (v.get("sertifikalar") or "")[:400],
                     (v.get("uzmanlik_alanlari") or "")[:300], bayrak(v.get("aktif_mi", 1)), uid))
        if "hizmet_idleri" in v:
            con.execute("DELETE FROM uzman_hizmetleri WHERE uzman_id=?", (uid,))
            for hid in {int(x) for x in v["hizmet_idleri"]}:
                con.execute("INSERT INTO uzman_hizmetleri VALUES (?,?)", (uid, hid))
    denetim("uzman.guncelle", "uzman", uid)
    return jsonify(mesaj="Uzman bilgileri güncellendi.")


def _saat(v, alan):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(v or "")):
        raise IsKurali(f"{alan} biçimi SS:DD olmalıdır.")
    return v


def _uzman_var_mi(con, uid):
    if not con.execute("SELECT 1 FROM uzmanlar WHERE uzman_id=?", (uid,)).fetchone():
        raise Bulunamadi("Uzman bulunamadı.")


@bp.get("/experts/<int:uid>/shifts")
def vardiya_getir(uid):
    _uzman_var_mi(db(), uid)
    return jsonify(_vardiya_bilgisi(db(), uid))


@bp.put("/experts/<int:uid>/shifts")
def vardiya_guncelle(uid):
    """Haftalık çalışma aralıkları (shifts) ve vardiya içi mola blokları (breaks) TAMAMEN değiştirilir.
    shifts'te olmayan gün = çalışmıyor; sihirbazda o gün otomatik pasif olur."""
    v = govde()
    con = db()
    with islem(con):
        _uzman_var_mi(con, uid)
        vard = {}
        for s in v.get("shifts") or []:
            gun = tam(s.get("gun"), "Gün", 1)
            if gun > 7:
                raise IsKurali("Gün 1-7 arasında olmalıdır.")
            b, e = _saat(s.get("baslangic_saati"), "Başlangıç"), _saat(s.get("bitis_saati"), "Bitiş")
            if b >= e:
                raise IsKurali("Bitiş saati başlangıçtan sonra olmalıdır.")
            vard[gun] = (b, e)
        mola = []
        for m in v.get("breaks") or []:
            gun = tam(m.get("gun"), "Mola günü", 1)
            b, e = _saat(m.get("baslangic_saati"), "Mola başlangıcı"), _saat(m.get("bitis_saati"), "Mola bitişi")
            if gun not in vard or not (b >= vard[gun][0] and e <= vard[gun][1] and b < e):
                raise IsKurali("Mola, o günün çalışma saatleri içinde olmalıdır.", 422)
            mola.append((gun, b, e))
        con.execute("DELETE FROM uzman_vardiyalari WHERE uzman_id=?", (uid,))
        con.execute("DELETE FROM uzman_molalari WHERE uzman_id=?", (uid,))
        for gun, (b, e) in vard.items():
            con.execute("INSERT INTO uzman_vardiyalari (uzman_id, gun, baslangic_saati, bitis_saati) VALUES (?,?,?,?)", (uid, gun, b, e))
        for gun, b, e in mola:
            con.execute("INSERT INTO uzman_molalari (uzman_id, gun, baslangic_saati, bitis_saati) VALUES (?,?,?,?)", (uid, gun, b, e))
    denetim("uzman.vardiya", "uzman", uid)
    return jsonify(mesaj="Çalışma saatleri ve molalar kaydedildi.")


@bp.post("/experts/<int:uid>/leaves")
def izin_ekle(uid):
    """İzin/rapor dönemi: başlangıç-bitiş TARİHİ arasındaki tüm günler müsaitlikten çıkar (TC-05)."""
    v = govde()
    b, e = rm.tarih_al(v.get("baslangic_tarihi")), rm.tarih_al(v.get("bitis_tarihi"))
    if e < b:
        raise IsKurali("Bitiş tarihi başlangıçtan önce olamaz.")
    con = db()
    with islem(con):
        _uzman_var_mi(con, uid)
        iid = con.execute("INSERT INTO uzman_izinleri (uzman_id, baslangic_tarihi, bitis_tarihi, aciklama) VALUES (?,?,?,?)",
                          (uid, b.isoformat(), e.isoformat(), (v.get("aciklama") or "İzin").strip()[:200])).lastrowid
        # Bu döneme denk gelen MEVCUT randevu varsa yöneticiyi uyarmak için say (otomatik iptal edilmez)
        cakisan = con.execute(f"SELECT COUNT(*) FROM randevular WHERE uzman_id=? AND durum IN ({rm.ENGEL_SQL}) "
                              f"AND randevu_tarihi BETWEEN ? AND ?", (uid, b.isoformat(), e.isoformat())).fetchone()[0]
    denetim("uzman.izin_ekle", "uzman", uid, f"{b}..{e}")
    return jsonify(izin_id=iid, mesaj="İzin dönemi eklendi.", cakisan_randevu=cakisan), 201


@bp.delete("/leaves/<int:iid>")
def izin_sil(iid):
    db().execute("DELETE FROM uzman_izinleri WHERE izin_id=?", (iid,))
    denetim("uzman.izin_sil", "izin", iid)
    return make_response("", 204)


# ---------------------------------------------------------------- analiz, üyeler (FR-21, US-15) — yalnızca yönetici
@bp.get("/analytics/services")
def analiz():
    bas = request.args.get("from") or (zaman.bugun() - timedelta(days=90)).isoformat()
    bit = request.args.get("to") or (zaman.bugun() + timedelta(days=90)).isoformat()
    rm.tarih_al(bas), rm.tarih_al(bit)
    con = db()
    kosul = "r.durum IN ('Tamamlandi','Onaylandi','HatirlatmaGonderildi','Islemde') AND r.randevu_tarihi BETWEEN ? AND ?"
    en_cok = [dict(r) for r in con.execute(
        f"""SELECT h.hizmet_adi, kt.kategori_adi, COUNT(*) AS adet, COUNT(DISTINCT r.musteri_id) AS uye_sayisi
            FROM randevu_hizmetleri rh JOIN randevular r ON r.randevu_id = rh.randevu_id
            JOIN hizmetler h ON h.hizmet_id = rh.hizmet_id JOIN kategoriler kt ON kt.kategori_id = h.kategori_id
            WHERE {kosul} GROUP BY h.hizmet_id, h.hizmet_adi, kt.kategori_adi ORDER BY adet DESC, h.hizmet_adi LIMIT 15""", (bas, bit))]
    uye_islem = [dict(r) for r in con.execute(
        f"""SELECT k.kullanici_id, k.ad_soyad, k.telefon, h.hizmet_adi, COUNT(*) AS adet, MAX(r.randevu_tarihi) AS son_tarih
            FROM randevu_hizmetleri rh JOIN randevular r ON r.randevu_id = rh.randevu_id
            JOIN kullanicilar k ON k.kullanici_id = r.musteri_id JOIN hizmetler h ON h.hizmet_id = rh.hizmet_id
            WHERE {kosul} GROUP BY k.kullanici_id, k.ad_soyad, k.telefon, h.hizmet_id, h.hizmet_adi
            ORDER BY k.ad_soyad, adet DESC""", (bas, bit))]
    return jsonify(bas=bas, bit=bit, en_cok=en_cok, uye_islem=uye_islem, veri_var=bool(en_cok))


@bp.get("/members")
def uyeler():
    return jsonify([dict(r) for r in db().execute(
        """SELECT k.kullanici_id, k.ad_soyad, k.telefon, k.eposta, k.aktif_mi, k.kvkk_onay_tarihi,
                  COUNT(r.randevu_id) AS randevu_sayisi,
                  SUM(CASE WHEN r.durum='Gelmedi' THEN 1 ELSE 0 END) AS gelmedi_sayisi
           FROM kullanicilar k LEFT JOIN randevular r ON r.musteri_id = k.kullanici_id
           WHERE k.rol_id = 1 AND k.eposta NOT LIKE 'anonim-%'
           GROUP BY k.kullanici_id, k.ad_soyad, k.telefon, k.eposta, k.aktif_mi, k.kvkk_onay_tarihi
           ORDER BY gelmedi_sayisi DESC, k.ad_soyad""")])


@bp.patch("/members/<int:kid>")
def uye_durumu(kid):
    """R-07: kötü niyetli / ardışık 'Gelmedi' olan hesabı pasife al; yaklaşan randevuları iptal olur, saatler takvime döner."""
    con = db()
    aktif = bayrak(govde().get("aktif_mi"))
    with islem(con):
        if not con.execute("SELECT 1 FROM kullanicilar WHERE kullanici_id=? AND rol_id=1", (kid,)).fetchone():
            raise Bulunamadi("Üye bulunamadı.")
        con.execute("UPDATE kullanicilar SET aktif_mi=? WHERE kullanici_id=?", (aktif, kid))
        if not aktif:
            con.execute("UPDATE oturumlar SET iptal_tarihi=? WHERE kullanici_id=? AND iptal_tarihi IS NULL",
                        (zaman.iso(zaman.simdi()), kid))
            for r in con.execute("SELECT randevu_id FROM randevular WHERE musteri_id=? AND durum IN ('Onaylandi','HatirlatmaGonderildi') "
                                 "AND randevu_tarihi >= ?", (kid, zaman.bugun().isoformat())).fetchall():
                con.execute("UPDATE randevular SET durum='IptalEdildi' WHERE randevu_id=?", (r[0],))
                bildirim.ekle(con, r[0], "Iptal")
    denetim("uye.durum", "kullanici", kid, "aktif" if aktif else "pasif")
    bildirim.arka_planda_tetikle()
    return jsonify(mesaj="Hesap yeniden aktif." if aktif else "Hesap pasife alındı.")


# ---------------------------------------------------------------- bildirim uyarıları, iletişim mesajları, denetim
@bp.get("/notifications/failed")
def basarisiz_bildirimler():
    """FR-24: 3 denemede de gönderilemeyen mesajlar. Ön büro müşteriyi arar."""
    sayfa, boyut, ofset = sayfalama(varsayilan=100)
    toplam = db().execute("SELECT COUNT(*) FROM bildirim_kuyrugu WHERE durum='Basarisiz'").fetchone()[0]
    satirlar = db().execute(
        """SELECT b.*, r.referans_kodu FROM bildirim_kuyrugu b JOIN randevular r ON r.randevu_id = b.randevu_id
           WHERE b.durum = 'Basarisiz' ORDER BY b.bildirim_id DESC LIMIT ? OFFSET ?""", (boyut, ofset))
    return jsonify(sayfa_cevabi([dict(r) for r in satirlar], sayfa, boyut, toplam))


@bp.get("/notifications")
def bildirimler():
    """Bekleyen + başarısız mesajların tümü (panel uyarı sekmesi)."""
    return jsonify([dict(r) for r in db().execute(
        """SELECT b.*, r.referans_kodu FROM bildirim_kuyrugu b JOIN randevular r ON r.randevu_id = b.randevu_id
           WHERE b.durum IN ('Basarisiz','Bekliyor') ORDER BY b.bildirim_id DESC LIMIT 100""")])


@bp.post("/notifications/<int:bid>/retry")
def bildirim_tekrar(bid):
    db().execute("UPDATE bildirim_kuyrugu SET durum='Bekliyor', deneme_sayisi=0, sonraki_deneme_zamani=NULL WHERE bildirim_id=?", (bid,))
    denetim("bildirim.tekrar", "bildirim", bid)
    bildirim.arka_planda_tetikle()
    return jsonify(mesaj="Mesaj yeniden kuyruğa alındı.")


@bp.get("/messages")
def mesajlar():
    return jsonify([dict(r) for r in db().execute("SELECT * FROM iletisim_mesajlari ORDER BY mesaj_id DESC LIMIT 100")])


@bp.get("/audit-log")
def denetim_kaydi():
    sayfa, boyut, ofset = sayfalama(varsayilan=50)
    toplam = db().execute("SELECT COUNT(*) FROM denetim_kayitlari").fetchone()[0]
    satirlar = db().execute(
        """SELECT d.*, k.ad_soyad FROM denetim_kayitlari d LEFT JOIN kullanicilar k ON k.kullanici_id = d.kullanici_id
           ORDER BY d.denetim_id DESC LIMIT ? OFFSET ?""", (boyut, ofset))
    return jsonify(sayfa_cevabi([dict(r) for r in satirlar], sayfa, boyut, toplam))
