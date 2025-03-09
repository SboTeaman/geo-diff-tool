"""
Demo: użycie geo-diff-tool bezpośrednio z Pythona (bez API).
Uruchom: python diff_demo.py
"""

import sys
from pathlib import Path

# Dodaj geo-diff-tool do ścieżki
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "geo-diff-tool"))

from src.comparator import compare_datasets  # type: ignore

v1 = HERE / "parki_v1.geojson"
v2 = HERE / "parki_v2.geojson"

print("Porównanie: parki_v1.geojson → parki_v2.geojson")
print("-" * 50)

result = compare_datasets(v1, v2, match_by="attribute")

print(f"Dodane:        {result.summary.added}")
print(f"Usunięte:      {result.summary.removed}")
print(f"Zmodyfikowane: {result.summary.modified}")
print(f"Niezmienione:  {result.summary.unchanged}")

print("\nSzczegóły:")
for f in result.added:
    print(f"  [+] {f.properties.get('name', '?')}")
for f in result.removed:
    print(f"  [-] {f.properties.get('name', '?')}")
for m in result.modified:
    name = m.after.properties.get("name", "?")
    print(f"  [~] {name}: zmienione pola → {', '.join(m.changed_fields)}")
