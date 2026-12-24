#!/usr/bin/env python3
"""
GeoJSON'dan gerçek Türkiye sınırlarını hesapla
"""

import json
from shapely.geometry import shape


def gercek_sinir_bul(geojson_path):
    """GeoJSON'daki tüm koordinatlardan min/max bulur"""

    with open(geojson_path, 'r', encoding='utf-8') as f:
        geo_data = json.load(f)

    min_lon = float('inf')
    max_lon = float('-inf')
    min_lat = float('inf')
    max_lat = float('-inf')

    for feature in geo_data['features']:
        geom = shape(feature['geometry'])
        bounds = geom.bounds  # (minx, miny, maxx, maxy)

        min_lon = min(min_lon, bounds[0])
        min_lat = min(min_lat, bounds[1])
        max_lon = max(max_lon, bounds[2])
        max_lat = max(max_lat, bounds[3])

    print("🗺️  GeoJSON'dan Hesaplanan GERÇEK Sınırlar:")
    print("=" * 60)
    print(f"Min Boylam (West):  {min_lon:.6f}")
    print(f"Max Boylam (East):  {max_lon:.6f}")
    print(f"Min Enlem (South):  {min_lat:.6f}")
    print(f"Max Enlem (North):  {max_lat:.6f}")
    print("=" * 60)

    print("\n📋 Kodda kullanılacak format:")
    print(f"TURKIYE_SINIRLAR = ({min_lon:.1f}, {max_lon:.1f}, {min_lat:.1f}, {max_lat:.1f})")

    return (min_lon, max_lon, min_lat, max_lat)


if __name__ == "__main__":
    import sys

    sys.path.append('..')

    # İki dosyayı da test et
    print("\n1️⃣ data/turkiye_provinces.geojson:")
    try:
        gercek_sinir_bul("data/turkiye_provinces.geojson")
    except Exception as e:
        print(f"   ❌ Hata: {e}")

    print("\n2️⃣ data/turkiye_provinces_fixed.geojson:")
    try:
        gercek_sinir_bul("data/turkiye_provinces_fixed.geojson")
    except Exception as e:
        print(f"   ❌ Hata: {e}")