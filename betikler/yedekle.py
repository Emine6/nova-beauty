"""Veri tabanı yedeği (rapor NFR-06: RPO ≤ 24 saat, RTO ≤ 1 saat).

Kullanım:   python betikler/yedekle.py            -> yedekler/ klasörüne tarih damgalı bir yedek yazar
            python betikler/yedekle.py --sakla 14 -> en yeni 14 yedeği tutar, eskileri siler (varsayılan 14)
PostgreSQL kullanılıyorsa `pg_dump` (PostgreSQL ile birlikte gelir) çalıştırılır; SQLite ise dosya kopyalanır.
Her gün çalışması için: Windows "Görev Zamanlayıcı" (Task Scheduler) veya Linux cron ile bu komutu günlük çalıştırın (DEPLOY.md).
"""
import glob
import os
import shutil
import subprocess
import sys
from datetime import datetime

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
from nova import ayarlar  # noqa: E402

sakla = int(sys.argv[sys.argv.index("--sakla") + 1]) if "--sakla" in sys.argv else 14
klasor = os.path.join(KOK, "yedekler")
os.makedirs(klasor, exist_ok=True)
damga = datetime.now().strftime("%Y%m%d_%H%M%S")

if ayarlar.DB_TUR == "pgsql":
    p = ayarlar.PG
    hedef = os.path.join(klasor, f"nova_{damga}.dump")
    env = {**os.environ, "PGPASSWORD": p["password"]}
    komut = ["pg_dump", "-h", p["host"], "-p", str(p["port"]), "-U", p["user"], "-Fc", "-f", hedef, p["dbname"]]     # -Fc: sıkıştırılmış özel biçim
    try:
        subprocess.run(komut, check=True, env=env)
    except FileNotFoundError:
        sys.exit("pg_dump bulunamadı. PostgreSQL'in 'bin' klasörünü PATH'e ekleyin (DEPLOY.md).")
    except subprocess.CalledProcessError as e:
        sys.exit(f"Yedek alınamadı: {e}")
else:
    hedef = os.path.join(klasor, f"nova_{damga}.db")
    import sqlite3
    kaynak, kopya = sqlite3.connect(ayarlar.DB_YOLU), sqlite3.connect(hedef)
    kaynak.backup(kopya)                      # çalışan veri tabanının tutarlı kopyası
    kopya.close(); kaynak.close()

print(f"Yedek alındı: {hedef}  ({os.path.getsize(hedef) / 1024:.0f} KB)")
eskiler = sorted(glob.glob(os.path.join(klasor, "nova_*")))[:-sakla]
for e in eskiler:
    os.remove(e)
if eskiler:
    print(f"{len(eskiler)} eski yedek silindi (son {sakla} tutuluyor).")
