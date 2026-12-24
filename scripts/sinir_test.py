#!/usr/bin/env python3
"""Bireyler sınırları ihlal ediyor mu test et"""

import sys

sys.path.append('..')

from simulasyon.birey import Birey
import random

# Test sınırları
TURKIYE_SINIRLAR = (25.7, 44.8, 35.8, 42.1)

print("🧪 Sınır İhlali Test Ediliyor...")
print(f"Sınırlar: {TURKIYE_SINIRLAR}\n")

# 100 birey oluştur ve 1000 adım hareket ettir
bireyler = []
for i in range(100):
    x = random.uniform(28, 42)  # Türkiye ortasında başlat
    y = random.uniform(37, 41)
    birey = Birey(i, random.randint(20, 80), x, y)
    bireyler.append(birey)

# 1000 adım simüle et
tasmalar = []
for adim in range(1000):
    for birey in bireyler:
        birey.hareket_et(sinirlar=TURKIYE_SINIRLAR)

        # Sınır kontrolü
        minx, maxx, miny, maxy = TURKIYE_SINIRLAR
        if (birey.x < minx or birey.x > maxx or
                birey.y < miny or birey.y > maxy):
            tasmalar.append({
                'adim': adim,
                'birey_id': birey.birey_id,
                'x': birey.x,
                'y': birey.y
            })
            print(f"❌ Adım {adim}: Birey {birey.birey_id} taştı! "
                  f"({birey.x:.4f}, {birey.y:.4f})")

if tasmalar:
    print(f"\n❌ TOPLAM {len(tasmalar)} TAŞMA TESPİT EDİLDİ!")
else:
    print(f"\n✅ 1000 adımda HİÇ TAŞMA YOK! Sistem çalışıyor.")