"""Ortak yollar ve sabitler."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

# Sonuçların yeniden üretilebilmesi için veri deposu bu commit'e sabitlenmiştir.
COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
BASE_URL = f"https://raw.githubusercontent.com/statsbomb/open-data/{COMMIT}/data/"

# Lisans, yayımlanan her analizde StatsBomb logosunu zorunlu tutar (rapor/ klasörüne göre yol)
LOGO = '<img src="img/statsbomb-logo.png" alt="StatsBomb" width="240">'

ON_TARGET = ("Goal", "Saved", "Saved to Post")
