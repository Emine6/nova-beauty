'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useUyg } from '@/components/Uygulama';
import { Ikon, KAT_IKON, tl } from '@/lib/yardim';

export const YasalUyari = () => { const { ayar } = useUyg(); return <p className="yasal"><Ikon ad="info" boyut={16} /> {ayar.yasal_uyari}</p>; };
export const katIndeks = (kategoriler, id) => { const i = kategoriler.findIndex((k) => k.kategori_id === id); return i >= 0 ? i : 5; };
export const katKisa = (kategoriler, id) => kategoriler.find((k) => k.kategori_id === id)?.kisa_ad || '';

export function KvkkMetni() {
  const { ayar } = useUyg(); const s = ayar.salon;
  return (
    <div className="metin-kutu">
      <p className="uyari-kutu"><strong>Taslak metin.</strong> Bu metin örnektir; yayına almadan önce işletmenin hukuk danışmanınca hazırlanan resmi KVKK Aydınlatma Metni ile değiştirilmelidir.</p>
      <h3>Veri Sorumlusu</h3><p>{s.ad}, {s.adres}.</p>
      <h3>İşlenen Kişisel Veriler ve Amaç</h3><p>Ad soyad, telefon, e-posta ve parola özeti; üyelik oluşturmak ve randevu hizmetini yürütmek, randevu onay/hatırlatma/iptal mesajlarını iletmek amacıyla işlenir. Randevu sırasında isteğe bağlı olarak yazdığınız cilt/alerji notları yalnızca hizmetin güvenli sunulması için ilgili uzmanla paylaşılır.</p>
      <h3>Saklama Süresi</h3><p>Hesabınızda 12 ay işlem yapılmazsa kişisel verileriniz otomatik olarak anonimleştirilir.</p>
      <h3>Haklarınız</h3><p>KVKK madde 11 kapsamındaki haklarınız için {s.eposta} adresine veya salonumuza başvurabilirsiniz.</p>
    </div>
  );
}
/** "KVKK Aydınlatma Metni'ni okudum" onay kutusu */
export function KvkkOnay({ isaretli, degis, ad = 'kvkk_onay' }) {
  const { modalAc } = useUyg();
  return (
    <label className="onay"><input type="checkbox" name={ad} checked={isaretli} onChange={(e) => degis(e.target.checked)} />
      <span><a href="#" onClick={(e) => { e.preventDefault(); modalAc(<KvkkMetni />, { baslik: 'KVKK Aydınlatma Metni' }); }}>KVKK Aydınlatma Metni</a>&apos;ni okudum ve açık rıza veriyorum.</span></label>
  );
}

export function HizmetKart({ h, detayMetni = 'Detay & SSS' }) {
  const { kategoriler, randevuBaslat } = useUyg();
  const i = katIndeks(kategoriler, h.kategori_id), kisa = katKisa(kategoriler, h.kategori_id);
  return (
    <article className="kart hizmet-kart">
      <div className={`kart-gorsel kat-${i}`} role="img" aria-label={`${kisa} kategorisi`}><Ikon ad={KAT_IKON[i]} boyut={46} />
        <span className="kat-etiket">{kisa}</span><span className="fiyat-etiket">{tl(h.fiyat)}</span></div>
      <div className="kart-ic"><p className="meta"><Ikon ad="clock" boyut={15} /> {h.sure_dk} Dakika</p>
        <h3>{h.hizmet_adi}</h3><p className="aciklama">{h.aciklama}</p>
        {h.cihaz_bilgisi && <p className="teknoloji"><strong>Teknoloji:</strong> {h.cihaz_bilgisi}</p>}
        <div className="kart-eylem"><a className="dugme ikincil" href={`/hizmetler/${h.hizmet_id}-${h.slug}`}>{detayMetni}</a>
          <button type="button" className="dugme birincil" onClick={() => randevuBaslat({ hizmetler: [h.hizmet_id] })}>Randevu Al</button></div></div>
    </article>
  );
}

const YER_TUTUCU = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450"><rect width="600" height="450" fill="#f3dde1"/><text x="300" y="230" text-anchor="middle" font-family="Arial" font-size="22" fill="#8a3b4e">Görsel yüklenemedi</text></svg>');
/** Yüklenemeyen görselde bozuk simge yerine yer tutucu gösterir */
export const Resim = ({ src, alt, ...r }) => <img src={src} alt={alt} loading="lazy" onError={(e) => { if (e.currentTarget.src !== YER_TUTUCU) e.currentTarget.src = YER_TUTUCU; }} {...r} />;

/** Öncesi/sonrası karşılaştırma çubuğu (FR-05) — native <input type=range>: klavyeyle de kullanılır */
export function Karsilastir({ g }) {
  const [p, setP] = useState(50);
  return (
    <figure className="karsilastir" style={{ '--p': `${p}%` }}>
      <Resim className="k-once" src={g.once_resim} alt={`Öncesi: ${g.kategori_adi} uygulaması`} />
      <Resim className="k-sonra" src={g.sonra_resim} alt={`Sonrası: ${g.kategori_adi} uygulaması`} />
      <span className="k-etiket o">Öncesi</span><span className="k-etiket s">Sonrası</span><span className="k-cizgi" aria-hidden="true" />
      <input className="k-kaydirici" type="range" min="0" max="100" value={p} onChange={(e) => setP(e.target.value)} aria-label="Öncesi ve sonrası görselini karşılaştırmak için kaydırın" />
      <figcaption>{g.kategori_adi}</figcaption>
    </figure>
  );
}

export const Cipler = ({ etiket, secili, ogeler, tumuHref }) => (
  <nav className="cipler" aria-label={etiket}>
    <Link className={`cip${secili ? '' : ' secili'}`} href={tumuHref}>Tümü</Link>
    {ogeler.map((o) => <Link key={o.href} className={`cip${o.secili ? ' secili' : ''}`} href={o.href} title={o.baslik} aria-current={o.secili ? 'true' : undefined}>{o.metin}</Link>)}
  </nav>
);

/** Hata kutusu + sunucu hatası dönüştürücü için ortak "mesgul" kancası */
export function useMesgul() {
  const [mesgul, setMesgul] = useState(false);
  const calistir = async (is) => { setMesgul(true); try { return await is(); } finally { setMesgul(false); } };
  return [mesgul, calistir];
}
