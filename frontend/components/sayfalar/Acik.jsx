'use client';
// Giriş gerektirmeyen sayfalar (FR-01 … FR-09): anasayfa, hizmet kataloğu, detay, kadro, kampanyalar, galeri, iletişim
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Ikon, FormHata, Yukleniyor, bas, tarihTR, tl } from '@/lib/yardim';
import { useUyg } from '@/components/Uygulama';
import { Cipler, HizmetKart, Karsilastir, KvkkOnay, Resim, YasalUyari, katKisa, useMesgul } from '@/components/ui';

/** Veri yükleme kancası: {veri, hata, yukleniyor} */
export function useVeri(yukle, bagimlilik = []) {
  const [durum, setDurum] = useState({ veri: null, hata: '' });
  useEffect(() => {
    let iptal = false; setDurum({ veri: null, hata: '' });
    yukle().then((v) => !iptal && setDurum({ veri: v, hata: '' })).catch((e) => !iptal && setDurum({ veri: null, hata: e.message }));
    return () => { iptal = true; };
  }, bagimlilik); // eslint-disable-line
  return durum;
}
export const Bekle = ({ d, children }) => (d.hata ? <section className="bolum dar merkez"><h1>Bir sorun oluştu</h1><p>{d.hata}</p><button className="dugme birincil" onClick={() => location.reload()}>Tekrar Dene</button></section> : !d.veri ? <Yukleniyor /> : children(d.veri));

/* ================================================================ ANASAYFA */
export function Anasayfa() {
  const { kategoriler, randevuBaslat, modalAc } = useUyg();
  const d = useVeri(async () => {
    const [h, kamp, galeri, sosyal] = await Promise.all([api('/services?pageSize=100'), api('/campaigns'), api('/gallery'), api('/social')]);
    return { hizmetler: h.items, kamp, galeri, sosyal };
  });
  return (
    <Bekle d={d}>{({ hizmetler, kamp, galeri, sosyal }) => {
      const one = hizmetler.filter((h) => h.one_cikan_mi).slice(0, 6);
      const y0 = sosyal.yorumlar[0];
      return (<>
        <section className="hero"><div className="kap hero-ic"><div className="hero-metin">
          <span className="rozet vurgulu"><Ikon ad="clock" boyut={15} /> 7/24 Çevrimiçi Randevu</span>
          <h1>Güzellikte <em>Yeni Bir</em> Dönem</h1>
          <p>Uzman kadromuzla cildinize ve vücudunuza özel bakım. Hizmeti, uzmanı ve saati kendiniz seçin; randevunuz anında onaylansın.</p>
          <div className="hero-dugme"><button type="button" className="dugme birincil buyuk" onClick={() => randevuBaslat()}>Çevrimiçi Randevu Al <Ikon ad="arrow" boyut={18} /></button>
            <Link className="dugme ikincil buyuk" href="/hizmetler/">Hizmetleri Keşfet</Link></div>
          <dl className="istatistik"><div><dd>{kategoriler.length}</dd><dt>Hizmet Kategorisi</dt></div><div><dd>{hizmetler.length}</dd><dt>Alt İşlem</dt></div><div><dd>4 adım</dd><dt>Online Randevu</dt></div></dl></div>
          <div className="hero-gorsel" aria-hidden="true"><div className="hero-kart"><Ikon ad="sparkle" boyut={64} /></div>
            <div className="hero-rozet"><strong>Anında Takvim Senkronizasyonu</strong><span>Randevunuz anında onaylanır</span></div></div></div></section>

        <section className="bolum"><div className="kap"><div className="bolum-ust"><div><span className="ust-etiket">Öne Çıkan Uygulamalar</span><h2 className="bolum-baslik">Popüler Hizmetlerimiz</h2></div>
          <Link className="baglanti" href="/hizmetler/">Tüm Hizmetleri Gör <Ikon ad="arrow" boyut={16} /></Link></div>
          <div className="izgara dort">{one.map((h) => <HizmetKart key={h.hizmet_id} h={h} detayMetni="Detayları İncele" />)}</div></div></section>

        {kamp.length > 0 && <section className="bolum firsat"><div className="kap"><div className="firsat-serit"><div><span className="ust-etiket">Fırsatlar</span><h2>{kamp[0].kampanya_adi}</h2>
          <p>{kamp[0].icerik_aciklamasi}</p></div><Link className="dugme birincil" href="/kampanyalar/">Fırsatları Keşfet</Link></div></div></section>}

        {galeri.length > 0 && <section className="bolum"><div className="kap"><div className="bolum-ust"><div><span className="ust-etiket">Öncesi / Sonrası</span><h2 className="bolum-baslik">Uygulama Galerisi</h2></div>
          <Link className="baglanti" href="/galeri/">Galeriyi Gör <Ikon ad="arrow" boyut={16} /></Link></div>
          <div className="izgara uc">{galeri.slice(0, 3).map((g) => <Karsilastir key={g.gorsel_id} g={g} />)}</div><YasalUyari /></div></section>}

        <section className="bolum"><div className="kap ekip-serit kart"><div><span className="ust-etiket">Uzman Kadro</span><h2>Sertifikalı Uzmanlarımızla Tanışın</h2>
          <p>Hizmetinize uygun uzmanı seçin veya sistem sizin için en uygun uzmanı atasın.</p></div><Link className="dugme ikincil" href="/kadromuz/">Ekibimizi Tanıyın</Link></div></section>

        {y0 && <section className="bolum"><div className="kap"><div className="sosyal-kanit kart">
          <div className="puan">{sosyal.puan && <><strong>{sosyal.puan}</strong> <span className="yildiz">★</span></>}<small>Google İşletme yorumları{sosyal.yorum_sayisi ? ` (${sosyal.yorum_sayisi})` : ''}</small></div>
          <blockquote><p>“{y0.metin}”</p><footer>— {y0.yazar}, <span className="yildiz">{'★'.repeat(Math.round(y0.puan))}</span></footer></blockquote>
          <button type="button" className="dugme ikincil" onClick={() => modalAc(<ul className="yorum-liste">{sosyal.yorumlar.map((y, i) => <li key={i}><div><strong>{y.yazar}</strong> <span className="yildiz">{'★'.repeat(Math.round(y.puan))}</span> <small>{y.tarih || ''}</small></div><p>{y.metin}</p></li>)}</ul>, { baslik: 'Tüm Yorumlar', genis: true })}>Tüm Yorumlar</button></div></div></section>}
        {sosyal.instagram.length > 0 && <section className="bolum"><div className="kap"><h2 className="bolum-baslik">Instagram&apos;da Biz</h2>
          <div className="ig-izgara">{sosyal.instagram.slice(0, 6).map((p, i) => <a key={i} href={p.baglanti || sosyal.instagram_profil || '#'} target="_blank" rel="noopener noreferrer"><Resim src={p.gorsel_url} alt={p.aciklama || 'Nova Beauty Instagram gönderisi'} /></a>)}</div></div></section>}
      </>);
    }}</Bekle>
  );
}

/* ================================================================ HİZMET KATALOĞU */
export function Hizmetler() {
  const { kategoriler } = useUyg();
  const sec = Number(useSearchParams().get('kategori')) || 0;
  const d = useVeri(() => api('/services?pageSize=100' + (sec ? `&categoryId=${sec}` : '')), [sec]);
  return (
    <section className="bolum"><div className="kap">
      <header className="sayfa-ust"><span className="ust-etiket">{kategoriler.length} kategori</span><h1>Hizmet Kataloğumuz</h1></header>
      <Cipler etiket="Hizmet kategorileri" secili={sec} tumuHref="/hizmetler/" ogeler={kategoriler.map((k) => ({ href: `/hizmetler/?kategori=${k.kategori_id}`, metin: k.kisa_ad, baslik: k.kategori_adi, secili: k.kategori_id === sec }))} />
      <Bekle d={d}>{(v) => (v.items.length ? <div className="izgara uc">{v.items.map((h) => <HizmetKart key={h.hizmet_id} h={h} />)}</div> : <p className="bos-mesaj">Bu kategoride henüz aktif işlem bulunmamaktadır.</p>)}</Bekle>
      <YasalUyari />
    </div></section>
  );
}

/* ================================================================ HİZMET DETAYI (FR-02 + FR-25 yasal uyarı)
   Adres /hizmetler/12-hizmet-adi biçimindedir; sunucu bu adresi bu sayfaya yönlendirir, numara adresten okunur. */
export function HizmetDetay() {
  const { kategoriler, randevuBaslat } = useUyg();
  const id = (() => { const m = typeof window !== 'undefined' && window.location.pathname.match(/\/hizmetler\/(\d+)/); return m ? Number(m[1]) : Number(new URLSearchParams(window.location.search).get('id')) || 0; })();
  const d = useVeri(() => api(`/services/${id}`), [id]);
  useEffect(() => { if (d.veri) document.title = `${d.veri.hizmet_adi} | Nova Beauty`; }, [d.veri]);
  return (
    <section className="bolum dar-orta"><div className="kap">
      <Link className="baglanti" href="/hizmetler/">← Tüm hizmetler</Link>
      <Bekle d={d}>{(h) => (<article className="kart kart-ic detay">
        <div className="detay-ust"><span className="rozet">{katKisa(kategoriler, h.kategori_id)}</span>
          <div className="detay-fiyat">{tl(h.fiyat)}<small>{h.sure_dk} dk • önerilen seans: {h.onerilen_seans}</small></div></div>
        <h1>{h.hizmet_adi}</h1><p>{h.aciklama}</p>
        <div className="bilgi-ikili"><div className="bilgi-kutu"><strong>Kullanılan Teknoloji</strong><span>{h.cihaz_bilgisi || 'Belirtilmemiş'}</span></div>
          <div className="bilgi-kutu"><strong>İşlem Öncesi / Sonrası</strong><span>{h.islem_oncesi_sonrasi || 'Randevu sırasında uzmanımız bilgilendirecektir.'}</span></div></div>
        {h.sss?.length > 0 && <><h2 className="mini-baslik">Sıkça Sorulan Sorular</h2>{h.sss.map((s, i) => <details key={i} className="sss"><summary>{s.soru}</summary><p>{s.cevap}</p></details>)}</>}
        <p className="yasal"><Ikon ad="info" boyut={16} /> {h.yasal_uyari}</p>
        <button type="button" className="dugme birincil tam" onClick={() => randevuBaslat({ hizmetler: [h.hizmet_id] })}>Bu Hizmet İçin Hemen Randevu Al →</button>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify({ '@context': 'https://schema.org', '@type': 'Service', name: h.hizmet_adi, description: h.aciklama, offers: { '@type': 'Offer', price: h.fiyat, priceCurrency: 'TRY' } }) }} />
      </article>)}</Bekle>
    </div></section>
  );
}

/* ================================================================ KADRO (FR-06) */
export function Kadro() {
  const { randevuBaslat } = useUyg();
  const d = useVeri(() => api('/experts?pageSize=100'));
  return (
    <section className="bolum"><div className="kap"><header className="sayfa-ust"><span className="ust-etiket">Uzman Kadro</span><h1>Kadromuz</h1></header>
      <Bekle d={d}>{(v) => (v.items.length ? <div className="izgara uc">{v.items.map((u, i) => (
        <article key={u.uzman_id} className="kart uzman-kart">
          <div className={`kart-gorsel kat-${i % 6}`}>{u.fotograf_url ? <Resim src={u.fotograf_url} alt={`${u.ad_soyad} fotoğrafı`} /> : <span className="avatar" aria-hidden="true">{bas(u.ad_soyad)}</span>}
            <span className="kat-etiket">{u.deneyim_yili} Yıl Deneyim</span></div>
          <div className="kart-ic"><h3>{u.ad_soyad}</h3><p className="unvan">{u.unvan}</p>
            <p className="meta"><Ikon ad="clock" boyut={15} /> {u.vardiya_ozeti}</p>
            {u.biyografi && <p className="aciklama">{u.biyografi}</p>}
            <div className="etiketler">{u.uzmanlik.map((x) => <span key={x} className="etiket">{x}</span>)}{u.hizmet_sayisi > 3 && <span className="etiket soluk">+{u.hizmet_sayisi - 3}</span>}</div>
            {u.sertifikalar && <p className="teknoloji"><strong>Sertifikalar:</strong> {u.sertifikalar}</p>}
            <button type="button" className="dugme birincil tam" onClick={() => randevuBaslat({ uzman: u.uzman_id })}>Bu Uzmandan Randevu Al <Ikon ad="arrow" boyut={16} /></button></div></article>))}</div>
        : <p className="bos-mesaj">Şu anda listelenecek aktif uzman bulunmamaktadır.</p>)}</Bekle>
      <YasalUyari /></div></section>
  );
}

/* ================================================================ KAMPANYALAR (FR-04) */
export function Kampanyalar() {
  const { randevuBaslat } = useUyg();
  const d = useVeri(() => api('/campaigns'));
  return (
    <section className="bolum"><div className="kap"><header className="sayfa-ust"><span className="ust-etiket">Fırsatlar</span><h1>Kampanyalar ve Paketler</h1></header>
      <Bekle d={d}>{(liste) => (liste.length ? <div className="izgara uc">{liste.map((k) => (
        <article key={k.kampanya_id} className="kart kampanya-kart"><div className="kart-ic">
          <span className="rozet vurgulu">{k.indirim_orani ? `%${k.indirim_orani} İndirim` : `Paket: ${tl(k.paket_fiyati)}`}</span>
          <h3>{k.kampanya_adi}</h3><p className="aciklama">{k.icerik_aciklamasi || ''}</p>
          <p className="meta"><Ikon ad="calendar" boyut={15} /> Son geçerlilik: {tarihTR(k.bitis_tarihi)}</p>
          <button type="button" className="dugme birincil tam" onClick={() => randevuBaslat({ kampanya: k })}>Kampanyadan Yararlan</button></div></article>))}</div>
        : <p className="bos-mesaj">Şu anda aktif kampanya bulunmamaktadır. Yeni fırsatlar için bizi takip edin.</p>)}</Bekle></div></section>
  );
}

/* ================================================================ GALERİ (FR-05, FR-25) */
export function Galeri() {
  const { kategoriler } = useUyg();
  const sec = Number(useSearchParams().get('kategori')) || 0;
  const d = useVeri(() => api('/gallery'), []);
  return (
    <section className="bolum"><div className="kap"><header className="sayfa-ust"><span className="ust-etiket">Öncesi / Sonrası</span><h1>Uygulama Galerisi</h1></header>
      <Cipler etiket="Galeri kategorileri" secili={sec} tumuHref="/galeri/" ogeler={kategoriler.map((k) => ({ href: `/galeri/?kategori=${k.kategori_id}`, metin: k.kisa_ad, baslik: k.kategori_adi, secili: k.kategori_id === sec }))} />
      <Bekle d={d}>{(liste) => { const l = sec ? liste.filter((g) => g.kategori_id === sec) : liste;
        return l.length ? <div className="izgara uc">{l.map((g) => <Karsilastir key={g.gorsel_id} g={g} />)}</div> : <p className="bos-mesaj">Bu kategoride henüz yayınlanmış görsel bulunmamaktadır.</p>; }}</Bekle>
      <YasalUyari /></div></section>
  );
}

/* ================================================================ İLETİŞİM (FR-09, FR-15) */
export function Iletisim() {
  const { ayar, toast } = useUyg(); const s = ayar.salon;
  const [kvkk, setKvkk] = useState(false); const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul();
  const wa = `https://wa.me/${s.whatsapp}?text=${encodeURIComponent(ayar.whatsapp_mesaji)}`;
  const gonder = (e) => {
    e.preventDefault(); const f = e.currentTarget; const v = Object.fromEntries(new FormData(f).entries());
    if (!kvkk) return setHata('Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.');     // sunucu da kontrol eder
    setHata('');
    calistir(async () => { try { const r = await api('/contact', { metot: 'POST', govde: { ad_soyad: v.ad_soyad, telefon: v.telefon, mesaj: v.mesaj, kvkk_onay: true } }); toast(r.mesaj || 'Mesajınız alındı.', 'basari'); f.reset(); setKvkk(false); } catch (x) { setHata(x.message); } });
  };
  return (
    <section className="bolum"><div className="kap"><header className="sayfa-ust"><span className="ust-etiket">Bize Ulaşın</span><h1>İletişim</h1></header>
      <div className="iki-sutun"><div className="kart kart-ic iletisim-bilgi">
        <p><Ikon ad="pin" /> <span>{s.adres}</span></p><p><Ikon ad="phone" /> <a href={`tel:${s.telefon_link}`}>{s.telefon}</a></p><p><Ikon ad="clock" /> <span>{s.calisma_saatleri}</span></p>
        <div className="hero-dugme"><a className="dugme birincil" href={`https://www.google.com/maps/dir/?api=1&destination=${s.enlem},${s.boylam}`} target="_blank" rel="noopener noreferrer"><Ikon ad="pin" boyut={18} /> Yol Tarifi Al (Google Haritalar)</a>
          <a className="dugme ikincil" href={`https://maps.apple.com/?daddr=${s.enlem},${s.boylam}`} target="_blank" rel="noopener noreferrer">Apple Haritalar</a>
          <a className="dugme ikincil" href={wa} target="_blank" rel="noopener noreferrer"><Ikon ad="chat" boyut={18} /> WhatsApp&apos;tan Yazın</a></div></div>
        <form className="kart kart-ic form" onSubmit={gonder} noValidate><h2>Bize Yazın</h2><FormHata mesaj={hata} />
          <label>Ad Soyad<input name="ad_soyad" required autoComplete="name" maxLength={80} /></label>
          <label>Telefon<input name="telefon" type="tel" required autoComplete="tel" placeholder="05XX XXX XX XX" /></label>
          <label>Mesajınız<textarea name="mesaj" rows={4} required maxLength={1000} /></label>
          <KvkkOnay isaretli={kvkk} degis={setKvkk} />
          <button className="dugme birincil" type="submit" disabled={mesgul}>Gönder</button></form></div></div></section>
  );
}
