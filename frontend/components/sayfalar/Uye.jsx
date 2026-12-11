'use client';
// Üye sayfaları: randevu sihirbazı (FR-10), randevularım (FR-14), uzman paneli (FR-16), parola sıfırlama
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Ikon, FormHata, Rozet, Yukleniyor, bas, gunEkle, personel, tarihTR, tarihUzun, tl } from '@/lib/yardim';
import { rvOnAl } from '@/lib/rv';
import { useUyg } from '@/components/Uygulama';
import Takvim from '@/components/Takvim';
import { KvkkOnay, YasalUyari, katKisa, useMesgul } from '@/components/ui';
import { Bekle, useVeri } from '@/components/sayfalar/Acik';

/** Giriş/yetki bekçisi: oturum yoksa giriş penceresini açar, yanlış rol ise bilgi gösterir. */
export function Bekci({ baslik, izin, children }) {
  const { kullanici, girisModal } = useUyg();
  const yol = typeof window !== 'undefined' ? window.location.pathname : '/';
  useEffect(() => { if (!kullanici) girisModal('giris', '', yol); }, []); // eslint-disable-line  (yalnızca sayfa ilk açıldığında; çıkış yapınca yeniden açılmasın)
  if (!kullanici) return <section className="bolum dar merkez"><h1>{baslik}</h1><p>Bu sayfayı görmek için oturum açmalısınız.</p><button type="button" className="dugme birincil" onClick={() => girisModal('giris', '', yol)}>Giriş Yap / Kayıt Ol</button></section>;
  if (!izin.includes(kullanici.rol)) return <section className="bolum dar merkez"><h1>{baslik}</h1><p>Bu bölüm hesabınız için uygun değil.</p>
    <Link className="dugme birincil" href={personel(kullanici) ? (kullanici.rol === 'uzman' ? '/uzman-paneli/' : '/yonetim/') : '/randevularim/'}>Panelime Git</Link></section>;
  return children;
}

/* ================================================================ RANDEVU SİHİRBAZI */
export function Randevu() { return <Bekci baslik="Randevu Oluştur" izin={['uye']}><Sihirbaz /></Bekci>; }

function Sihirbaz() {
  const { ayar, kategoriler, kullanici, toast, girisModal } = useUyg();
  const [hizmetler, setHizmetler] = useState(null);
  const [rv, setRv] = useState(null);
  useEffect(() => {
    const on = rvOnAl();
    api('/services?pageSize=100').then((r) => { setHizmetler(r.items); });
    setRv({ adim: 1, hizmetler: on.hizmetler || [], uzman: on.uzman ?? null, uzmanAd: null, tarih: null, saat: null, kampanya: on.kampanya || null,
      kategori: on.kampanya?.paket_fiyati ? kategoriler.find((k) => k.kategori_adi === ayar.paket_kategorisi)?.kategori_id || 0 : 0, not: '', kvkk: false, sonuc: null, mesaj: '' });
  }, []); // eslint-disable-line
  if (!hizmetler || !rv) return <Yukleniyor />;
  const guncelle = (d) => setRv((o) => ({ ...o, ...d }));

  // EKRAN içi hesap — asıl tutarı sunucu hesaplar
  const secili = rv.hizmetler.map((id) => hizmetler.find((x) => x.hizmet_id === id)).filter(Boolean);
  const sure = secili.reduce((t, x) => t + x.sure_dk, 0), liste = secili.reduce((t, x) => t + x.fiyat, 0);
  let fiyat = liste, kampNotu = '';
  const k = rv.kampanya;
  if (k && secili.length) {
    if (k.indirim_orani) { fiyat = liste * (1 - k.indirim_orani / 100); kampNotu = `${k.kampanya_adi} (%${k.indirim_orani} indirim)`; }
    else if (k.paket_fiyati) {
      const paketId = kategoriler.find((c) => c.kategori_adi === ayar.paket_kategorisi)?.kategori_id;
      if (secili.some((x) => x.kategori_id === paketId)) { fiyat = k.paket_fiyati; kampNotu = `${k.kampanya_adi} (paket fiyatı)`; } else kampNotu = `${k.kampanya_adi}: yalnızca paket hizmetleriyle geçerli`;
    }
  }
  fiyat = Math.round(fiyat * 100) / 100;
  const uzmanAd = rv.uzman === null ? '—' : rv.uzman === 0 ? 'Fark Etmez (en uygun uzman)' : rv.uzmanAd || '—';
  const adimlar = ['Hizmet', 'Uzman', 'Tarih & Saat', 'Özet & Onay'];

  return (
    <section className="bolum"><div className="kap">
      <header className="sayfa-ust"><span className="ust-etiket">7/24 Online Takvim</span><h1>Randevu Oluştur</h1></header>
      <ol className="adimlar" aria-label="Randevu adımları">{adimlar.map((a, i) => { const n = i + 1, bitti = rv.adim > n && rv.adim < 5;
        return <li key={a} className={rv.adim === n ? 'aktif' : rv.adim > n ? 'bitti' : ''} aria-current={rv.adim === n ? 'step' : undefined}>{bitti ? <button type="button" onClick={() => guncelle({ adim: n })}>✓ {n}. {a}</button> : <span>{n}. {a}</span>}</li>; })}</ol>
      <div className="rv-yerlesim">
        <div className="kart kart-ic" aria-live="polite">
          {rv.adim === 1 && <Adim1 {...{ rv, guncelle, hizmetler, kategoriler }} />}
          {rv.adim === 2 && <Adim2 {...{ rv, guncelle, toast }} />}
          {rv.adim === 3 && <Adim3 {...{ rv, guncelle }} />}
          {rv.adim === 4 && <Adim4 {...{ rv, guncelle, kullanici, sure, toast, girisModal }} />}
          {rv.adim === 5 && <Basari rv={rv} />}
        </div>
        {rv.adim < 5 && <aside className="kart kart-ic rv-ozet" aria-label="Randevu özeti"><h2>Randevu Özeti</h2><dl className="ozet-liste">
          <div><dt>Hizmet</dt><dd>{secili.length ? secili.map((x) => <span key={x.hizmet_id}>{x.hizmet_adi}<br /></span>) : '—'}</dd></div>
          <div><dt>Uzman</dt><dd>{uzmanAd}</dd></div>
          <div><dt>Zaman</dt><dd>{rv.tarih ? `${tarihTR(rv.tarih)}${rv.saat ? ' • ' + rv.saat : ''}` : '—'}{sure ? ` (${sure} dk)` : ''}</dd></div>
          {kampNotu && <div><dt>Kampanya</dt><dd>{kampNotu}</dd></div>}</dl>
          <div className="toplam"><span>Toplam Tutar</span><strong>{secili.length ? tl(fiyat) : '—'}</strong></div>
          {fiyat !== liste && <p className="soluk"><s>{tl(liste)}</s> liste fiyatı</p>}<p className="soluk">Ödeme, işlem sonrası salonumuzda alınır.</p></aside>}
      </div>
    </div></section>
  );
}

function Adim1({ rv, guncelle, hizmetler, kategoriler }) {
  const liste = hizmetler.filter((x) => !rv.kategori || x.kategori_id === rv.kategori);
  const degis = (id, acik) => guncelle({ hizmetler: acik ? [...rv.hizmetler, id] : rv.hizmetler.filter((x) => x !== id), uzman: null, uzmanAd: null, tarih: null, saat: null });
  return (<>
    <h2>Hizmet Seçimi</h2><p className="soluk">Birden fazla hizmet seçebilirsiniz; toplam süre ve tutar otomatik hesaplanır.</p>
    {rv.kampanya && <div className="bilgi-kutu-basari"><Ikon ad="gift" boyut={18} /> <span><strong>{rv.kampanya.kampanya_adi}</strong> kampanyası uygulanacak.</span> <button type="button" className="baglanti-dugme" onClick={() => guncelle({ kampanya: null })}>Kaldır</button></div>}
    <div className="cipler" role="group" aria-label="Kategori filtresi"><button type="button" className={`cip${rv.kategori ? '' : ' secili'}`} onClick={() => guncelle({ kategori: 0 })}>Tümü</button>
      {kategoriler.map((c) => <button key={c.kategori_id} type="button" className={`cip${c.kategori_id === rv.kategori ? ' secili' : ''}`} title={c.kategori_adi} onClick={() => guncelle({ kategori: c.kategori_id })}>{c.kisa_ad}</button>)}</div>
    <div className="secim-izgara">{liste.map((x) => <label key={x.hizmet_id} className="secim-kart"><input type="checkbox" checked={rv.hizmetler.includes(x.hizmet_id)} onChange={(e) => degis(x.hizmet_id, e.target.checked)} />
      <span className="secim-ic"><strong>{x.hizmet_adi}</strong><small>{x.sure_dk} dk • {tl(x.fiyat)}</small></span></label>)}</div>
    <div className="eylem-satiri"><button type="button" className="dugme birincil" disabled={!rv.hizmetler.length} onClick={() => guncelle({ adim: 2 })}>Devam Et <Ikon ad="arrow" boyut={18} /></button></div>
  </>);
}

function Adim2({ rv, guncelle, toast }) {
  const [uzmanlar, setUzmanlar] = useState(null); const [hata, setHata] = useState('');
  useEffect(() => {
    api(`/experts?serviceIds=${rv.hizmetler.join(',')}&pageSize=100`).then((r) => {
      setUzmanlar(r.items);
      if (rv.uzman > 0) {   // kadro sayfasından seçilen uzman bu hizmetleri vermiyorsa
        const u = r.items.find((x) => x.uzman_id === rv.uzman);
        if (!u) { toast('Seçtiğiniz uzman bu hizmetleri sunmuyor; lütfen listeden seçin.'); guncelle({ uzman: null }); } else guncelle({ uzmanAd: u.ad_soyad });
      }
    }).catch((h) => setHata(h.message));
  }, []); // eslint-disable-line
  if (hata) return <><h2>Uzman Seçimi</h2><p className="form-hata">{hata}</p></>;
  if (!uzmanlar) return <><h2>Uzman Seçimi</h2><Yukleniyor /></>;
  const sec = (uzman, uzmanAd) => guncelle({ uzman, uzmanAd, tarih: null, saat: null });
  return (<>
    <h2>Uzman Seçimi</h2><p className="soluk">Seçtiğiniz hizmetlerin tümünü uygulayabilen uzmanlar listelenir.</p>
    {uzmanlar.length ? <div className="secim-liste" role="radiogroup" aria-label="Uzman">
      <label className="secim-kart"><input type="radio" name="uzman" checked={rv.uzman === 0} onChange={() => sec(0, null)} /><span className="secim-ic"><strong>★ Fark Etmez (En Uygun Uzman)</strong><small>Seçtiğiniz saatte müsait olan uzmanı sistem atar.</small></span></label>
      {uzmanlar.map((u) => <label key={u.uzman_id} className="secim-kart"><input type="radio" name="uzman" checked={rv.uzman === u.uzman_id} onChange={() => sec(u.uzman_id, u.ad_soyad)} />
        <span className="secim-ic"><strong>{u.ad_soyad} <small>({u.deneyim_yili} yıl deneyim)</small></strong><small>{u.unvan}</small><span className="etiketler">{u.uzmanlik.map((x) => <span key={x} className="etiket">{x}</span>)}</span></span></label>)}</div>
      : <p className="bos-mesaj">Seçtiğiniz hizmetlerin tümünü uygulayabilen bir uzman bulunamadı. Lütfen hizmet seçiminizi değiştirin.</p>}
    <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => guncelle({ adim: 1 })}>← Geri</button>
      <button type="button" className="dugme birincil" disabled={rv.uzman === null} onClick={() => guncelle({ adim: 3 })}>Devam Et <Ikon ad="arrow" boyut={18} /></button></div>
  </>);
}

function Adim3({ rv, guncelle }) {
  const ids = rv.hizmetler.join(','), u = rv.uzman || 0;
  return (<>
    <h2>Tarih & Müsait Saat Seçimi</h2><p className="soluk">Seçtiğiniz hizmetlerin toplam süresini kesintisiz karşılayan saatler gösterilir.</p>
    <Takvim tarih={rv.tarih} saat={rv.saat} onSec={({ tarih, saat }) => guncelle({ tarih, saat })}
      gunlerGetir={(ay) => api(`/availability/days?serviceIds=${ids}&expertId=${u}&month=${ay}`)}
      saatlerGetir={(t) => api(`/availability?serviceIds=${ids}&expertId=${u}&date=${t}`)} />
    <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => guncelle({ adim: 2 })}>← Geri</button>
      <button type="button" className="dugme birincil" disabled={!rv.saat} onClick={() => guncelle({ adim: 4 })}>Devam Et <Ikon ad="arrow" boyut={18} /></button></div>
  </>);
}

function Adim4({ rv, guncelle, kullanici: k, sure, toast, girisModal }) {
  const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul();
  const gonder = (e) => {
    e.preventDefault();
    if (!rv.kvkk) return setHata('Randevu oluşturmak için KVKK Aydınlatma Metnini onaylamalısınız.');
    setHata('');
    calistir(async () => {
      try {
        const r = await api('/appointments', { metot: 'POST', govde: { serviceIds: rv.hizmetler, expertId: rv.uzman || 0, date: rv.tarih, time: rv.saat, note: rv.not, campaignId: rv.kampanya ? rv.kampanya.kampanya_id : null, kvkk_onay: true } });
        guncelle({ sonuc: r.randevu, mesaj: r.mesaj, adim: 5 });
      } catch (h) {
        if (h.kod === 409) { toast(h.message, 'hata'); guncelle({ saat: null, adim: 3 }); }   // saat az önce alındı -> saat seçimine dön
        else if (h.kod === 401) girisModal('giris', 'Oturum süreniz doldu. Lütfen tekrar giriş yapın.', '/randevu/');
        else setHata(h.message);
      }
    });
  };
  return (
    <form className="form" onSubmit={gonder} noValidate><h2>Özet & Onay</h2>
      <dl className="ozet-liste iki"><div><dt>Ad Soyad</dt><dd>{k.ad_soyad}</dd></div><div><dt>Telefon</dt><dd>{k.telefon}</dd></div><div><dt>E-posta</dt><dd>{k.eposta}</dd></div><div><dt>Süre</dt><dd>{sure} dk</dd></div></dl>
      <p className="soluk">İletişim bilgileriniz üyelik profilinizden otomatik getirildi.</p>
      <label>Özel Cilt / Alerji Notu (isteğe bağlı)<textarea rows={3} maxLength={1000} value={rv.not} onChange={(e) => guncelle({ not: e.target.value })} placeholder="Varsa alerji veya özel cilt durumunuzu yazın." /></label>
      <p className="uyari-kutu"><Ikon ad="shield" boyut={16} /> Bu alana yazdığınız cilt/sağlık bilgileri yalnızca hizmetin güvenli sunulması amacıyla ilgili uzmanla paylaşılır.</p>
      <KvkkOnay isaretli={rv.kvkk} degis={(v) => guncelle({ kvkk: v })} />
      <FormHata mesaj={hata} />
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => guncelle({ adim: 3 })}>← Geri</button>
        <button type="submit" className="dugme birincil" disabled={mesgul}>Randevuyu Onayla ✓</button></div>
    </form>
  );
}

function Basari({ rv }) {
  const r = rv.sonuc;
  return (
    <div className="basari"><span className="basari-ikon"><Ikon ad="check" boyut={34} /></span><h2>{rv.mesaj || 'Randevunuz Başarıyla Oluşturuldu ve Onaylandı'}</h2>
      <p className="referans">Referans Kodu: <strong>{r.referans_kodu}</strong></p>
      <dl className="ozet-liste iki"><div><dt>Hizmet</dt><dd>{r.hizmet_adlari}</dd></div><div><dt>Uzman</dt><dd>{r.uzman_ad}</dd></div><div><dt>Tarih</dt><dd>{tarihUzun(r.randevu_tarihi)}</dd></div>
        <div><dt>Saat</dt><dd>{r.baslangic_saati} – {r.bitis_saati}</dd></div><div><dt>Tutar</dt><dd>{tl(r.uygulanan_fiyat)}</dd></div><div><dt>Durum</dt><dd><Rozet durum={r.durum} /></dd></div></dl>
      <p className="soluk">Randevu bilgilerinizi içeren onay mesajı telefonunuza gönderilir.</p>
      <div className="eylem-satiri merkez"><Link className="dugme birincil" href="/randevularim/">Randevularım</Link><Link className="dugme ikincil" href="/">Ana Sayfa</Link></div></div>
  );
}

/* ================================================================ RANDEVULARIM (FR-14) */
export function Randevularim() { return <Bekci baslik="Randevularım" izin={['uye']}><RandevularimIc /></Bekci>; }

/** Erteleme penceresi içeriği (üye ve personel ortak kullanır) */
export function ErtelemePenceresi({ r, bitti, yonetim = false }) {
  const { modalKapat, toast } = useUyg();
  const [secim, setSecim] = useState({ tarih: null, saat: null });
  const on = `/appointments/${r.randevu_id}`;
  const onayla = async () => {
    try { await api(yonetim ? `/admin${on}/reschedule` : `${on}/reschedule`, { metot: 'PATCH', govde: { date: secim.tarih, time: secim.saat } }); modalKapat(true); toast('Randevu ertelendi.', 'basari'); bitti(); }
    catch (h) { toast(h.message, 'hata'); }
  };
  return (<>
    <p>Mevcut randevu: <strong>{tarihTR(r.randevu_tarihi)} {r.baslangic_saati}</strong> • {r.uzman_ad} ({r.uygulanan_sure_dk} dk)</p>
    <Takvim tarih={secim.tarih} saat={secim.saat} onSec={({ tarih, saat }) => setSecim({ tarih, saat })} gunlerGetir={(ay) => api(`${on}/availability/days?month=${ay}`)} saatlerGetir={(t) => api(`${on}/availability?date=${t}`)} />
    <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="button" className="dugme birincil" disabled={!secim.saat} onClick={onayla}>Ertelemeyi Onayla</button></div>
  </>);
}

function RandevularimIc() {
  const { kullanici: k, ayar, modalAc, onayla, toast, randevuBaslat } = useUyg();
  const [yenile, setYenile] = useState(0);
  const d = useVeri(() => api('/appointments/mine?pageSize=100'), [yenile]);
  const tazele = () => setYenile((n) => n + 1);
  const iptal = async (id) => {
    if (!(await onayla('Randevuyu iptal et', 'Bu randevuyu iptal etmek istediğinize emin misiniz? Saat başkalarının kullanımına açılır.', 'Evet, İptal Et'))) return;
    try { await api(`/appointments/${id}/cancel`, { metot: 'POST' }); toast('Randevunuz iptal edildi.', 'basari'); } catch (h) { toast(h.message, 'hata'); }
    tazele();
  };
  return (
    <Bekle d={d}>{({ items: liste }) => {
      const aktif = liste.filter((r) => !r.gecmis_mi).length;
      return (
        <section className="bolum"><div className="kap dar-orta">
          <div className="profil kart kart-ic"><span className="avatar buyuk" aria-hidden="true">{bas(k.ad_soyad)}</span>
            <div><span className="ust-etiket">Hoş geldiniz • Kayıtlı Üye Hesabı</span><h1>{k.ad_soyad}</h1><p className="soluk">{k.telefon} • {aktif} aktif randevu • {liste.length - aktif} geçmiş kayıt</p></div>
            <button type="button" className="dugme birincil" onClick={() => randevuBaslat()}>+ Yeni Randevu Oluştur</button></div>
          <div className="liste-dikey">{liste.length ? liste.map((r) => (
            <article key={r.randevu_id} className="kart kart-ic randevu-kart"><div className="randevu-ust"><span className="referans-kodu">{r.referans_kodu}</span><Rozet durum={r.durum} /></div>
              <h3>{r.hizmet_adlari}</h3>
              <p className="meta"><Ikon ad="calendar" boyut={15} /> {tarihTR(r.randevu_tarihi)} • {r.baslangic_saati} ({r.uygulanan_sure_dk} dk) &nbsp; <Ikon ad="user" boyut={15} /> {r.uzman_ad} &nbsp; <strong>{tl(r.uygulanan_fiyat)}</strong></p>
              {r.musteri_notu && <p className="soluk">Notunuz: {r.musteri_notu}</p>}
              {r.degistirilebilir ? <div className="eylem-satiri sag"><button type="button" className="dugme ikincil kucuk" onClick={() => modalAc(<ErtelemePenceresi r={r} bitti={tazele} />, { baslik: 'Randevuyu Ertele', genis: true })}>Ertele</button>
                  <button type="button" className="dugme tehlike kucuk" onClick={() => iptal(r.randevu_id)}>İptal Et</button></div>
                : !r.gecmis_mi && <p className="uyari-kutu">{ayar.iptal_esigi_saat} saatten az kaldığı için online iptal/erteleme yapılamaz. Lütfen salonumuzu arayın: <a href={`tel:${ayar.salon.telefon_link}`}>{r.salon_telefonu}</a></p>}</article>))
            : <p className="bos-mesaj">Henüz oluşturulmuş bir randevunuz bulunmamaktadır.</p>}</div>
        </div></section>);
    }}</Bekle>
  );
}

/* ================================================================ UZMAN PANELİ (salt okunur, FR-16) */
export function UzmanPaneli() { return <Bekci baslik="Seans Programım" izin={['uzman']}><UzmanIc /></Bekci>; }
function UzmanIc() {
  const { ayar } = useUyg();
  const gunSayisi = Number(useSearchParams().get('gun')) || 14;
  const bas_ = ayar.bugun, bit = gunEkle(bas_, gunSayisi - 1);
  const d = useVeri(() => api(`/expert/appointments?from=${bas_}&to=${bit}`), [gunSayisi]);
  return (
    <Bekle d={d}>{(r) => {
      const gruplar = {}; r.randevular.forEach((x) => (gruplar[x.randevu_tarihi] ||= []).push(x));
      return (<section className="bolum"><div className="kap dar-orta">
        <div className="profil kart kart-ic"><div><span className="ust-etiket">Uzman Estetisyen Paneli • Salt Okunur</span><h1>Seans Programım • {r.uzman}</h1><p className="soluk">{r.randevular.filter((x) => !x.gecmis_mi).length} aktif seans</p></div></div>
        <nav className="cipler" aria-label="Aralık">{[[1, 'Bugün'], [7, '7 Gün'], [14, '14 Gün']].map(([g, e]) => <Link key={g} className={`cip${g === gunSayisi ? ' secili' : ''}`} href={`/uzman-paneli/?gun=${g}`}>{e}</Link>)}</nav>
        {Object.keys(gruplar).length ? Object.entries(gruplar).map(([t, l]) => (<div key={t}><h2 className="mini-baslik">{tarihUzun(t)}</h2><div className="liste-dikey">{l.map((x) => (
          <article key={x.randevu_id} className="kart kart-ic randevu-kart"><div className="randevu-ust"><span className="referans-kodu">{x.referans_kodu}</span><Rozet durum={x.durum} /></div><h3>{x.hizmet_adlari}</h3>
            <p className="meta"><Ikon ad="user" boyut={15} /> Danışan: <strong>{x.musteri_ad}</strong> &nbsp; <Ikon ad="clock" boyut={15} /> {x.baslangic_saati} – {x.bitis_saati} ({x.uygulanan_sure_dk} dk)</p>
            {x.musteri_notu && <p className="not-kutu"><strong>Danışan Cilt/Alerji Notu:</strong> {x.musteri_notu}</p>}</article>))}</div></div>))
          : <p className="bos-mesaj">Seçilen aralıkta size atanmış seans bulunmamaktadır.</p>}</div></section>);
    }}</Bekle>
  );
}

/* ================================================================ PAROLA SIFIRLAMA */
export function SifreSifirla() {
  const token = useSearchParams().get('token') || '';
  const { toast, girisModal } = useUyg(); const yonlendir = useRouter();
  const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul();
  const gonder = (e) => {
    e.preventDefault(); const yeni = e.currentTarget.yeni_parola.value;
    calistir(async () => { try { await api('/auth/password-reset/confirm', { metot: 'POST', govde: { token, yeni_parola: yeni } }); yonlendir.push('/'); girisModal('giris', 'Parolanız güncellendi. Yeni parolanızla giriş yapabilirsiniz.'); toast('Parola güncellendi.', 'basari'); } catch (x) { setHata(x.message); } });
  };
  return (
    <section className="bolum dar"><form className="kart kart-ic form" onSubmit={gonder}><h1>Yeni Parola Belirleyin</h1><FormHata mesaj={hata} />
      <label>Yeni Parola<input name="yeni_parola" type="password" minLength={8} autoComplete="new-password" required /></label>
      <button className="dugme birincil" type="submit" disabled={mesgul}>Parolayı Güncelle</button></form></section>
  );
}
