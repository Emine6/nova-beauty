// Randevu sihirbazının "ön seçimi": hizmet kartından / uzman kartından / kampanyadan gelen seçimler burada beklenir.
let on = {};
export const rvOnAyarla = (o = {}) => { on = o; };
export const rvOnAl = () => { const o = on; on = {}; return o; };
