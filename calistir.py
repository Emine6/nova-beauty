"""Uygulamayı başlatır:   python calistir.py     ->  http://127.0.0.1:5000"""
import os

from nova import create_app

if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  Nova Beauty çalışıyor: http://127.0.0.1:{port}\n  Durdurmak için Ctrl+C\n")
    # use_reloader=False: arka plan işleri (hatırlatma zamanlayıcısı) iki kez başlamasın diye
    app.run(host="127.0.0.1", port=port, threaded=True, use_reloader=False)
