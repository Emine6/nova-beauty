// Ortak biçimlendirme araçları ve simgeler.
export const tl = (n) => new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY', maximumFractionDigits: n % 1 ? 2 : 0 }).format(n);
export const GUNLER = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'];
export const AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
export const GUN_ADI_ISO = { 1: 'Pazartesi', 2: 'Salı', 3: 'Çarşamba', 4: 'Perşembe', 5: 'Cuma', 6: 'Cumartesi', 7: 'Pazar' };
export const tarihTR = (iso) => { const [y, m, d] = iso.split('-'); return `${d}.${m}.${y}`; };
export const tarihUzun = (iso) => { const d = new Date(iso + 'T12:00:00'); return `${d.getDate()} ${AYLAR[d.getMonth()]} ${d.getFullYear()}, ${GUNLER[d.getDay()]}`; };
export const isoTarih = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const gunEkle = (iso, n) => { const d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + n); return isoTarih(d); };
export const bas = (ad = '') => ad.split(' ').map((p) => p[0]).slice(0, 2).join('').toLocaleUpperCase('tr');
export const DURUM = { Onaylandi: 'Onaylandı', HatirlatmaGonderildi: 'Hatırlatma Gönderildi', Islemde: 'İşlemde', Tamamlandi: 'Tamamlandı', IptalEdildi: 'İptal Edildi', Gelmedi: 'Gelmedi' };
export const ROL_ADI = { uye: 'Üye', uzman: 'Uzman Estetisyen', on_buro: 'Ön Büro', yonetici: 'Salon Yöneticisi' };
export const personel = (k) => !!k && k.rol !== 'uye';

const YOL = {
  x: <path d="M6 6l12 12M18 6L6 18" />, check: <path d="M5 13l4 4L19 7" />, arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  phone: <path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z" />,
  chat: <path d="M4 5h16v11H9l-5 4z" />, pin: <><path d="M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11z" /><circle cx="12" cy="10" r="2.5" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>, calendar: <><rect x="4" y="5" width="16" height="15" rx="2" /><path d="M4 10h16M9 3v4M15 3v4" /></>,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" /></>, info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5v.5" /></>,
  sparkle: <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" />, drop: <path d="M12 3s6 6.5 6 11a6 6 0 01-12 0c0-4.5 6-11 6-11z" />,
  wave: <path d="M3 9c3-4 6-4 9 0s6 4 9 0M3 15c3-4 6-4 9 0s6 4 9 0" />, eye: <><path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
  hand: <path d="M8 12V6a1.5 1.5 0 013 0v5V4.5a1.5 1.5 0 013 0V11V6a1.5 1.5 0 013 0v8a7 7 0 01-7 7c-3 0-4.5-1.5-6-4l-2-3a1.5 1.5 0 012.5-1.5z" />,
  gift: <><rect x="4" y="9" width="16" height="11" rx="1.5" /><path d="M12 9v11M3 9h18M12 9c-3 0-5-4-2-4s2 4 2 4zm0 0c3 0 5-4 2-4s-2 4-2 4z" /></>,
  shield: <path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z" />,
};
export const Ikon = ({ ad, boyut = 20 }) => (
  <svg className="ikon" width={boyut} height={boyut} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{YOL[ad]}</svg>
);
export const KAT_IKON = ['sparkle', 'drop', 'wave', 'eye', 'hand', 'gift'];
export const Rozet = ({ durum }) => <span className={`rozet durum-${durum}`}>{DURUM[durum] || durum}</span>;

/** Hata mesajı gösteren kutu (form içinde). */
export const FormHata = ({ mesaj }) => (mesaj ? <div className="form-hata" role="alert">{mesaj}</div> : null);
export const Yukleniyor = () => <div className="yukleniyor" role="status"><span className="donen" /> Yükleniyor…</div>;
