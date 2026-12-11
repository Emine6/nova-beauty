"""Dahili (internal) uçlar: yalnızca güvenilir zamanlayıcı/worker çağırır, herkese açık değildir.

POST /api/internal/jobs/reminders/run   204; 401/403
Kimlik: X-Internal-Token başlığı = INTERNAL_JOB_TOKEN ortam değişkeni. Değişken tanımlı değilse uç tamamen kapalıdır (403).
"""
import hmac

from flask import Blueprint, jsonify, make_response, request

from . import ayarlar, bildirim, isler, zaman
from .db import db
from .hatalar import hata_json

bp = Blueprint("ic", __name__, url_prefix="/api/internal")


@bp.post("/jobs/reminders/run")
def hatirlatma_calistir():
    beklenen = ayarlar.ic_is_anahtari()
    if not beklenen:
        return jsonify(hata_json(403, "Bu uç kapalıdır.")), 403
    verilen = request.headers.get("X-Internal-Token", "")
    if not verilen:
        return jsonify(hata_json(401, "Kimlik gerekli.")), 401
    if not hmac.compare_digest(verilen, beklenen):
        return jsonify(hata_json(403, "Yetkisiz.")), 403
    simdi = zaman.simdi()
    isler.hatirlatmalari_tara(db(), simdi)
    bildirim.kuyrugu_isle(db(), simdi)
    return make_response("", 204)
