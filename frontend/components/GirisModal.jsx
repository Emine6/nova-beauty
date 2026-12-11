'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { api, tokenAyarla } from '@/lib/api';
import { Ikon, FormHata } from '@/lib/yardim';
import { useUyg } from '@/components/Uygulama';
import { KvkkOnay, useMesgul } from '@/components/ui';

export default function GirisModal({ sekme: ilkSekme = 'giris', bilgi: ilkBilgi = '', donus = null }) {
  const { ayar, setKullanici, modalKapat, toast } = useUyg();
  const yonlendir = useRouter();
  const [sekme, setSekme] = useState(ilkSekme);
  const [bilgi, setBilgi] = useState(ilkBilgi);
  const [kimlik, setKimlik] = useState('');
  const [hata, setHata] = useState('');
  const [mesgul, calistir] = useMesgul();
  const [kvkk, setKvkk] = useState(false);
  const git = (s, b = '', k = '') => { setSekme(s); setBilgi(b); setKimlik(k); setHata(''); };

  const girisYap = (kid, par) => calistir(async () => {
    try {
      const r = await api('/auth/login', { metot: 'POST', govde: { kimlik: kid, parola: par } });
      tokenAyarla(r.accessToken); setKullanici(r.kullanici); modalKapat(true);
      toast(`Hoş geldiniz, ${r.kullanici.ad_soyad.split(' ')[0]}.`, 'basari');
      const rol = r.kullanici.rol;
      if (donus && rol === 'uye') yonlendir.push(donus);
      else if (rol === 'uzman') yonlendir.push('/uzman-paneli/');
      else if (rol === 'on_buro' || rol === 'yonetici') yonlendir.push('/yonetim/');
      else if (rol === 'uye' && location.pathname === '/') yonlendir.push('/randevularim/');
    } catch (h) { setHata(h.message); }
  });

  const form = (e) => Object.fromEntries(new FormData(e.currentTarget).entries());
  const gonderGiris = (e) => { e.preventDefault(); const v = form(e); if (!v.kimlik.trim() || !v.parola) return setHata('E-posta/telefon ve parola girin.'); setHata(''); girisYap(v.kimlik, v.parola); };
  const gonderKayit = (e) => {
    e.preventDefault(); const v = form(e); setHata('');
    if (!v.ad_soyad.trim() || !v.telefon.trim() || !v.eposta.trim() || !v.parola) return setHata('Lütfen yıldızlı alanların tümünü doldurun.');
    if (v.parola.length < 8) return setHata('Parola en az 8 karakter olmalıdır.');
    if (!kvkk) return setHata('Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.');   // sunucu da kontrol eder
    calistir(async () => {
      try { await api('/auth/register', { metot: 'POST', govde: { ad_soyad: v.ad_soyad, telefon: v.telefon, eposta: v.eposta, parola: v.parola, kvkk_onay: true } });
        git('giris', 'Üyeliğiniz oluşturuldu. Şimdi giriş yapabilirsiniz.', v.eposta); }   // US-01
      catch (h) { setHata(h.message); }
    });
  };
  const gonderSifre = (e) => {
    e.preventDefault(); const v = form(e); setHata('');
    calistir(async () => { try { await api('/auth/password-reset', { metot: 'POST', govde: { eposta: v.eposta } }); git('giris', 'Bu e-posta kayıtlıysa parola sıfırlama bağlantısı gönderildi.'); } catch (h) { setHata(h.message); } });
  };

  const Sekmeler = () => (
    <div className="sekmeler" role="tablist">
      <button type="button" role="tab" className={sekme === 'giris' ? 'aktif' : ''} aria-selected={sekme === 'giris'} onClick={() => git('giris')}>Giriş Yap</button>
      <button type="button" role="tab" className={sekme === 'kayit' ? 'aktif' : ''} aria-selected={sekme === 'kayit'} onClick={() => git('kayit')}>Kayıt Ol</button>
    </div>
  );

  if (sekme === 'giris') return (<>
    <Sekmeler />
    {bilgi && <p className="bilgi-kutu-basari" role="status">{bilgi}</p>}
    <form className="form" onSubmit={gonderGiris} noValidate>
      <FormHata mesaj={hata} />
      <label>E-posta Adresi veya Telefon<input name="kimlik" defaultValue={kimlik} autoComplete="username" required autoFocus /></label>
      <label>Parola<input name="parola" type="password" autoComplete="current-password" required /></label>
      <button type="submit" className="dugme birincil tam" disabled={mesgul}>Giriş Yap <Ikon ad="arrow" boyut={18} /></button>
      <p className="merkez"><button type="button" className="baglanti-dugme" onClick={() => git('sifre')}>Parolamı unuttum</button></p>
    </form>
    {ayar.demo_hesaplar?.length > 0 && (
      <div className="demo-kutu"><p className="soluk">Demo hesaplar (yalnızca geliştirme ortamında görünür):</p>
        <div className="demo-dugmeler">{ayar.demo_hesaplar.map((d) => (
          <button key={d.kimlik} type="button" className="demo-dugme" onClick={() => girisYap(d.kimlik, d.parola)}><strong>{d.etiket}</strong><small>{d.ad}</small></button>))}</div></div>)}
  </>);

  if (sekme === 'kayit') return (<>
    <Sekmeler />
    <form className="form" onSubmit={gonderKayit} noValidate>
      <FormHata mesaj={hata} />
      <label>Ad Soyad *<input name="ad_soyad" placeholder="Örn: Elif Demir" autoComplete="name" required maxLength={80} autoFocus /></label>
      <div className="iki-alan"><label>Telefon Numarası *<input name="telefon" type="tel" placeholder="05XX XXX XX XX" autoComplete="tel" required /></label>
        <label>E-posta Adresi *<input name="eposta" type="email" placeholder="ornek@eposta.com" autoComplete="email" required /></label></div>
      <label>Parola *<input name="parola" type="password" placeholder="En az 8 karakter" autoComplete="new-password" minLength={8} required /></label>
      <KvkkOnay isaretli={kvkk} degis={setKvkk} />
      <button type="submit" className="dugme birincil tam" disabled={mesgul}>Kaydı Tamamla <Ikon ad="arrow" boyut={18} /></button>
    </form>
  </>);

  return (
    <form className="form" onSubmit={gonderSifre} noValidate>
      <p>Kayıtlı e-posta adresinizi girin; parola sıfırlama bağlantısı gönderelim.</p>
      <FormHata mesaj={hata} />
      <label>E-posta Adresi<input name="eposta" type="email" autoComplete="email" required autoFocus /></label>
      <button type="submit" className="dugme birincil tam" disabled={mesgul}>Bağlantı Gönder</button>
      <p className="merkez"><button type="button" className="baglanti-dugme" onClick={() => git('giris')}>← Giriş ekranına dön</button></p>
    </form>
  );
}
