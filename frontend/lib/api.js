// Sunucu çağrılarının tamamı buradan geçer.
// Erişim token'ı (JWT) YALNIZCA bellekte tutulur (localStorage'a yazılmaz -> XSS ile çalınamaz).
// Sayfa yenilenince HttpOnly "yenileme çerezi" ile /api/auth/refresh çağrılıp yeni token alınır.
let erisimToken = null;
let oturumDustu = () => {};
let yenileniyor = null;

export const tokenAyarla = (t) => { erisimToken = t; };
export const oturumDustuDinle = (fn) => { oturumDustu = fn; };

async function ham(yol, { metot = 'GET', govde, form, token = true } = {}) {
  const basliklar = { 'X-Nova': '1' };                       // sunucudaki CSRF koruması bu başlığı ister
  if (token && erisimToken) basliklar.Authorization = `Bearer ${erisimToken}`;
  const secenek = { method: metot, credentials: 'same-origin', headers: basliklar };
  if (govde !== undefined) { basliklar['Content-Type'] = 'application/json'; secenek.body = JSON.stringify(govde); }
  if (form) secenek.body = form;
  let yanit;
  try { yanit = await fetch('/api' + yol, secenek); }
  catch { throw Object.assign(new Error('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.'), { kod: 0 }); }
  let veri = {};
  if (yanit.status !== 204) { try { veri = await yanit.json(); } catch { /* boş gövde */ } }
  return { yanit, veri };
}

/** Çerezdeki yenileme token'ı ile yeni erişim token'ı alır. Başarılıysa kullanıcıyı döner, değilse null. */
export async function oturumuYenile() {
  yenileniyor ||= (async () => {
    try {
      const { yanit, veri } = await ham('/auth/refresh', { metot: 'POST', token: false });
      if (!yanit.ok) { erisimToken = null; return null; }
      erisimToken = veri.accessToken;
      return veri.kullanici;
    } finally { setTimeout(() => { yenileniyor = null; }, 0); }
  })();
  return yenileniyor;
}

export async function api(yol, secenek = {}) {
  let { yanit, veri } = await ham(yol, secenek);
  if (yanit.status === 401 && erisimToken && !yol.startsWith('/auth/')) {   // token süresi dolmuş olabilir: bir kez yenile, tekrar dene
    const k = await oturumuYenile();
    if (k) ({ yanit, veri } = await ham(yol, secenek));
    else oturumDustu();
  }
  if (!yanit.ok) {
    const e = veri.error || {};
    throw Object.assign(new Error(e.message || 'Beklenmeyen bir hata oluştu.'), { kod: yanit.status, kodAdi: e.code, ayrinti: e.details, veri: e });
  }
  return veri;
}
