"""Yedekten geri yükleme.   python betikler/geri_yukle.py yedekler/nova_20261211_020000.dump
DİKKAT: mevcut veriler yedektekiyle DEĞİŞTİRİLİR. Önce siteyi durdurun. Rapor hedefi: RTO ≤ 1 saat."""
import os
import shutil
import subprocess
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
from nova import ayarlar  # noqa: E402

if len(sys.argv) < 2 or not os.path.exists(sys.argv[1]):
    sys.exit("Kullanım: python betikler/geri_yukle.py <yedek dosyası>")
dosya = sys.argv[1]
if input(f"{dosya} geri yüklenecek, mevcut veriler SİLİNİR. Devam? (evet/hayır) ").strip().lower() != "evet":
    sys.exit("Vazgeçildi.")
if ayarlar.DB_TUR == "pgsql":
    p = ayarlar.PG
    env = {**os.environ, "PGPASSWORD": p["password"]}
    subprocess.run(["pg_restore", "-h", p["host"], "-p", str(p["port"]), "-U", p["user"], "-d", p["dbname"],
                    "--clean", "--if-exists", "--no-owner", dosya], check=True, env=env)
else:
    os.makedirs(os.path.dirname(ayarlar.DB_YOLU), exist_ok=True)
    shutil.copyfile(dosya, ayarlar.DB_YOLU)
print("Geri yükleme tamamlandı. Siteyi yeniden başlatın.")
