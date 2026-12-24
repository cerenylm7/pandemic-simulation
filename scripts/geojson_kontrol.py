#!/usr/bin/env python3
"""
GeoJSON Properties Kontrol Script'i
Hangi property'lerin nasıl formatlandığını gösterir
"""

import json
from pathlib import Path

GEOJSON_PATH = Path("../data/turkiye_provinces.geojson")  # ../ ekledik

def properties_kontrol():
    """GeoJSON'daki properties yapısını analiz et"""

    print("=" * 70)
    print("🔍 GEOJSON PROPERTIES ANALİZİ")
    print("=" * 70)

    try:
        with open(GEOJSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Dosya bulunamadı: {GEOJSON_PATH}")
        return

    features = data.get('features', [])
    print(f"\n📊 Toplam feature sayısı: {len(features)}")

    if not features:
        print("❌ Feature bulunamadı!")
        return

    # İlk 5 feature'ı detaylı göster
    print("\n" + "=" * 70)
    print("📋 İLK 5 FEATURE PROPERTIES:")
    print("=" * 70)

    for i, feature in enumerate(features[:5], 1):
        props = feature.get('properties', {})
        print(f"\n{i}. Feature:")
        print("-" * 50)
        for key, value in props.items():
            value_type = type(value).__name__
            print(f"   {key:20} = {value!r:30} (tip: {value_type})")

    # Tüm features'larda hangi key'ler var?
    print("\n" + "=" * 70)
    print("🔑 TÜM FEATURES'LARDA BULUNAN KEY'LER:")
    print("=" * 70)

    all_keys = set()
    for feat in features:
        all_keys.update(feat.get('properties', {}).keys())

    print(f"\nBulunan key'ler: {sorted(all_keys)}")

    # number/id property tipi analizi
    print("\n" + "=" * 70)
    print("🎯 'number' ve 'id' PROPERTYLERİNİN TİP ANALİZİ:")
    print("=" * 70)

    number_types = {}
    id_types = {}

    for feat in features:
        props = feat.get('properties', {})

        if 'number' in props:
            val = props['number']
            val_type = type(val).__name__
            number_types[val_type] = number_types.get(val_type, 0) + 1

        if 'id' in props:
            val = props['id']
            val_type = type(val).__name__
            id_types[val_type] = id_types.get(val_type, 0) + 1

    print(f"\n'number' property tipleri:")
    for tip, adet in number_types.items():
        print(f"   {tip:10} : {adet} adet")

    print(f"\n'id' property tipleri:")
    for tip, adet in id_types.items():
        print(f"   {tip:10} : {adet} adet")

    # Örnek değerler
    print("\n" + "=" * 70)
    print("📝 ÖRNEK 'number' DEĞERLERİ (ilk 10):")
    print("=" * 70)

    for i, feat in enumerate(features[:10], 1):
        props = feat.get('properties', {})
        number = props.get('number', 'YOK')
        name = props.get('name', props.get('il_adi', 'Bilinmiyor'))
        print(f"   {i:2}. {name:20} -> number = {number!r} (tip: {type(number).__name__})")

    print("\n" + "=" * 70)
    print("✅ ANALİZ TAMAMLANDI")
    print("=" * 70)


if __name__ == "__main__":
    properties_kontrol()