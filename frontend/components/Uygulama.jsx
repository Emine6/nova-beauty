'use client';
import { Suspense, createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { api, oturumDustuDinle, oturumuYenile, tokenAyarla } from '@/lib/api';
import { Ikon, Yukleniyor, personel } from '@/lib/yardim';
import { rvOnAyarla } from '@/lib/rv';
import GirisModal from '@/components/GirisModal';
import ProfilModal from '@/components/ProfilModal';

const Baglam = createContext(null);
export const useUyg = () => useContext(Baglam);

export default function Uygulama({ children }) {
  const yonlendir = useRouter();
  const yol = usePathname();
  const [ayar, setAyar] = useState(null);
  const [kategoriler, setKategoriler] = useState([]);
  const [kullanici, setKullanici] = useState(null);
  const [hazir, setHazir] = useState(false);
  const [hata, setHata] = useState('');
  const [modal, setModal] = useState(null);
  const [toastlar, setToastlar] = useState([]);
  const [menuAcik, setMenuAcik] = useState(false);
  const onceki = useRef(null);

  const toast = useCallback((mesaj, tur = 'bilgi') => {
    const id = Math.random();
    setToastlar((l) => [...l, { id, mesaj, tur }]);
    setTimeout(() => setToastlar((l) => l.filter((t) => t.id !== id)), tur === 'hata' ? 7000 : 4500);
  }, []);

  const modalAc = useCallback((icerik, secenek = {}) => { onceki.current = document.activeElement; setModal({ icerik, ...secenek }); }, []);
  const modalKapat = useCallback((sessiz = false) => {
    setModal((m) => { if (m && m.onKapat && !sessiz) setTimeout(m.onKapat, 0); return null; });
    if (!sessiz && onceki.current?.focus) onceki.current.focus();
  }, []);

  const onayla = useCallback((baslik, metin, evet = 'Onayla', vazgec = 'Vazgeç') => new Promise((coz) => {
    let sonuc = false;
    const Icerik = () => (
      <>
        <p>{metin}</p>
        <div className="eylem-satiri">
          <button type="button" className="dugme ikincil" onClick={() => modalKapat()}>{vazgec}</button>
          <button type="button" className="dugme birincil" onClick={() => { sonuc = true; modalKapat(true); coz(true); }}>{evet}</button>
        </div>
      </>
    );
    modalAc(<Icerik />, { baslik, onKapat: () => { if (!sonuc) coz(false); } });
  }), [modalAc, modalKapat]);

  const girisModal = useCallback((sekme = 'giris', bilgi = '', donus = null) => {
    modalAc(<GirisModal sekme={sekme} bilgi={bilgi} donus={donus} />, { baslik: 'Hesabım' });
  }, [modalAc]);

  const randevuBaslat = useCallback((on = {}) => {
    if (kullanici && personel(kullanici)) { toast('Personel hesabıyla randevu alınamaz. Telefonla gelen randevuları Yönetim Paneli’nden ekleyebilirsiniz.'); return; }
    rvOnAyarla(on);
    if (!kullanici) return girisModal('giris', 'Randevu almak için lütfen giriş yapın veya hızlıca üye olun.', '/randevu/');
    yonlendir.push('/randevu/');
  }, [kullanici, toast, girisModal, yonlendir]);

  const cikis = useCallback(async () => {
    try { await api('/auth/logout', { metot: 'POST' }); } catch { /* oturum zaten bitmiş olabilir */ }
    tokenAyarla(null); setKullanici(null); toast('Çıkış yapıldı.');
    if (['/randevularim', '/randevu', '/yonetim', '/uzman-paneli', '/profil'].some((p) => yol.startsWith(p))) yonlendir.push('/');
  }, [toast, yol, yonlendir]);

  // Açılışta: ayarlar + kategoriler + (çerez varsa) oturumu sessizce yenile
  useEffect(() => {
    oturumDustuDinle(() => { setKullanici(null); toast('Oturum süreniz doldu. Lütfen tekrar giriş yapın.', 'hata'); });
    (async () => {
      try {
        const [a, k, ben] = await Promise.all([api('/settings'), api('/categories'), oturumuYenile()]);
        setAyar(a); setKategoriler(k); setKullanici(ben || null);
      } catch (e) { setHata(e.message); }
      setHazir(true);
    })();
  }, [toast]);

  useEffect(() => { setMenuAcik(false); window.scrollTo(0, 0); }, [yol]);
  useEffect(() => {          // Esc ile pencereyi kapat + odağı pencerede tut
    if (!modal) return undefined;
    document.body.classList.add('modal-acik');
    const tus = (e) => {
      if (e.key === 'Escape') { modalKapat(); return; }
      if (e.key !== 'Tab') return;
      const p = document.querySelector('#modal-kok .modal'); if (!p) return;
      const o = [...p.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select,textarea,summary,[tabindex]:not([tabindex="-1"])')];
      if (!o.length) return;
      if (e.shiftKey && document.activeElement === o[0]) { e.preventDefault(); o[o.length - 1].focus(); }
      else if (!e.shiftKey && document.activeElement === o[o.length - 1]) { e.preventDefault(); o[0].focus(); }
    };
    document.addEventListener('keydown', tus);
    setTimeout(() => document.querySelector('#modal-kok .modal')?.focus(), 0);
    return () => { document.removeEventListener('keydown', tus); document.body.classList.remove('modal-acik'); };
  }, [modal, modalKapat]);

  const deger = { ayar, kategoriler, kullanici, setKullanici, toast, modalAc, modalKapat, onayla, girisModal, randevuBaslat, cikis, hazir };
  const s = ayar?.salon;
  const wa = s ? `https://wa.me/${s.whatsapp}?text=${encodeURIComponent(ayar.whatsapp_mesaji)}` : '#';
  const menu = [['/', 'Ana Sayfa'], ['/hizmetler/', 'Hizmetler'], ['/kadromuz/', 'Kadromuz'], ['/kampanyalar/', 'Kampanyalar'], ['/galeri/', 'Galeri'], ['/iletisim/', 'İletişim']];
  const aktif = (y) => (y === '/' ? yol === '/' : yol.startsWith(y.replace(/\/$/, '')));
  const k = kullanici;

  return (
    <Baglam.Provider value={deger}>
      <a className="atla" href="#icerik">İçeriğe geç</a>
      <header className="ust">
        <div className="kap ust-ic">
          <Link className="logo" href="/" aria-label="Nova Beauty ana sayfa"><span className="logo-isaret">N</span><span className="logo-yazi">Nova <em>Beauty</em></span></Link>
          <button type="button" className="hamburger" aria-label={menuAcik ? 'Menüyü kapat' : 'Menüyü aç'} aria-expanded={menuAcik} aria-controls="ana-menu" onClick={() => setMenuAcik(!menuAcik)}><Ikon ad="menu" boyut={24} /></button>
          <nav className={`ana-menu${menuAcik ? ' acik' : ''}`} id="ana-menu" aria-label="Ana menü">
            <ul>
              {menu.map(([y, e]) => (
                <li key={y} className={y === '/hizmetler/' ? 'alt-menulu' : undefined}>
                  <Link href={y} aria-current={aktif(y) ? 'page' : undefined}>{e}</Link>
                  {y === '/hizmetler/' && kategoriler.length > 0 && (
                    <ul className="acilir" aria-label="Hizmet kategorileri">
                      {kategoriler.map((c) => <li key={c.kategori_id}><Link href={`/hizmetler/?kategori=${c.kategori_id}`}>{c.kategori_adi}</Link></li>)}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
            <div className="hesap">
              {!k ? (<>
                <button type="button" className="dugme ikincil kucuk" onClick={() => girisModal('giris')}>Giriş Yap</button>
                <button type="button" className="dugme birincil kucuk" onClick={() => girisModal('kayit')}>Üye Ol</button>
              </>) : (<>
                <span className="kullanici-ad"><Ikon ad="user" boyut={16} /> {k.ad_soyad}</span>
                {k.rol === 'uye' && <Link className="dugme ikincil kucuk" href="/randevularim/">Randevularım</Link>}
                {k.rol === 'uzman' && <Link className="dugme ikincil kucuk" href="/uzman-paneli/">Seans Programım</Link>}
                {k.rol === 'on_buro' && <Link className="dugme ikincil kucuk" href="/yonetim/">Ön Büro Paneli</Link>}
                {k.rol === 'yonetici' && <Link className="dugme ikincil kucuk" href="/yonetim/">Yönetim Paneli</Link>}
                <button type="button" className="dugme ikincil kucuk" onClick={() => modalAc(<ProfilModal />, { baslik: 'Profilim' })}>Profilim</button>
                <button type="button" className="dugme ikincil kucuk" onClick={cikis}>Çıkış</button>
              </>)}
            </div>
          </nav>
        </div>
      </header>

      <main id="icerik" tabIndex={-1}>
        {hata ? (
          <section className="bolum dar merkez"><h1>Site şu anda açılamıyor</h1><p>{hata}</p><button className="dugme birincil" onClick={() => location.reload()}>Yeniden Dene</button></section>
        ) : !hazir ? (
          <div className="yukleniyor" role="status"><span className="donen" /> Yükleniyor…</div>
        ) : <Suspense fallback={<Yukleniyor />}>{children}</Suspense>}
      </main>

      {s && (<>
        <footer className="alt">
          <div className="kap alt-ic">
            <div><strong className="alt-logo">{s.kisa_ad}</strong><p>{s.ad}</p><p className="yasal"><Ikon ad="info" boyut={16} /> {ayar.yasal_uyari}</p></div>
            <div><h2 className="alt-baslik">İletişim</h2><address>
              <p><Ikon ad="pin" boyut={16} /> {s.adres}</p><p><Ikon ad="phone" boyut={16} /> <a href={`tel:${s.telefon_link}`}>{s.telefon}</a></p><p><Ikon ad="clock" boyut={16} /> {s.calisma_saatleri}</p></address></div>
            <div><h2 className="alt-baslik">Hızlı Erişim</h2><ul className="alt-liste">
              <li><Link href="/hizmetler/">Hizmetlerimiz</Link></li><li><Link href="/kampanyalar/">Kampanyalar</Link></li><li><Link href="/galeri/">Öncesi / Sonrası</Link></li><li><Link href="/iletisim/">İletişim</Link></li></ul>
              <p className="yol-tarifi"><a href={`https://www.google.com/maps/dir/?api=1&destination=${s.enlem},${s.boylam}`} target="_blank" rel="noopener noreferrer">Yol Tarifi (Google Haritalar)</a> • <a href={`https://maps.apple.com/?daddr=${s.enlem},${s.boylam}`} target="_blank" rel="noopener noreferrer">Apple Haritalar</a></p>
              <p><a href={wa} target="_blank" rel="noopener noreferrer">WhatsApp ile yazın</a></p></div>
          </div>
          <p className="alt-telif kap">© {new Date().getFullYear()} {s.ad}. Tüm hakları saklıdır.</p>
        </footer>
        <div id="wa-yuzen"><a className="wa-yuzen" href={wa} target="_blank" rel="noopener noreferrer" aria-label="WhatsApp ile iletişime geç"><Ikon ad="chat" boyut={26} /></a></div>
        <nav className="hizli-cubuk" aria-label="Hızlı işlemler" hidden={personel(k)}>
          <button type="button" className="hc-randevu" onClick={() => randevuBaslat()}><Ikon ad="calendar" /> Randevu Al</button>
          <a href={wa} target="_blank" rel="noopener noreferrer"><Ikon ad="chat" /> WhatsApp</a><a href={`tel:${s.telefon_link}`}><Ikon ad="phone" /> Ara</a>
        </nav>
      </>)}

      <div id="modal-kok">
        {modal && (
          <div className="modal-ortu" onMouseDown={(e) => { if (e.target === e.currentTarget) modalKapat(); }}>
            <div className={`modal${modal.genis ? ' genis' : ''}`} role="dialog" aria-modal="true" aria-labelledby="modal-baslik" tabIndex={-1}>
              <button type="button" className="modal-kapat" aria-label="Kapat" onClick={() => modalKapat()}><Ikon ad="x" /></button>
              <h2 id="modal-baslik" className="modal-baslik">{modal.baslik}</h2>
              <div className="modal-ic">{modal.icerik}</div>
            </div>
          </div>
        )}
      </div>
      <div className="toast-kok" aria-live="polite">{toastlar.map((t) => <div key={t.id} className={`toast toast-${t.tur}`}>{t.mesaj}</div>)}</div>
    </Baglam.Provider>
  );
}
