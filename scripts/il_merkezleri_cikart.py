#!/usr/bin/env python3
"""
Türkiye İl Merkezlerini GeoJSON'dan Çıkarma Script'i
Her ilin centroid (merkez) koordinatlarını hesaplar ve kaydeder.
"""

import json
from pathlib import Path
from shapely.geometry import shape

# !/usr/bin/env python3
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
    # İki dosyayı da test et
    print("\n1️⃣ turkiye_provinces.geojson:")
    try:
        gercek_sinir_bul("../data/turkiye_provinces.geojson")
    except:
        print("   ❌ Dosya bulunamadı")

    print("\n2️⃣ turkiye_provinces_fixed.geojson:")
    try:
        gercek_sinir_bul("../data/turkiye_provinces_fixed.geojson")
    except:
        print("   ❌ Dosya bulunamadı")

# Dosya yolları
GEOJSON_PATH = Path("../data/turkiye_provinces.geojson")
OUTPUT_JSON = Path("../data/il_merkezleri.json")
OUTPUT_CSV   = Path("../data/il_merkezleri.csv")


def il_merkezlerini_cikart():
    """GeoJSON'dan il merkezlerini çıkar ve kaydet"""
    print("🗺️  Türkiye GeoJSON dosyası yükleniyor...")

    try:
        with open(GEOJSON_PATH, 'r', encoding='utf-8') as f:
            geo_data = json.load(f)
    except FileNotFoundError:
        print(f"❌ HATA: GeoJSON dosyası bulunamadı: {GEOJSON_PATH}")
        print("   Lütfen dosya yolunu kontrol edin (relative path proje köküne göre).")
        return False

    features = geo_data.get('features', [])
    print(f"✅ GeoJSON yüklendi: {len(features)} özellik bulundu")

    # İl merkezlerini hesapla
    merkezler = {}
    merkezler_list = []

    for feature in features:
        try:
            props = feature.get('properties', {}) or {}

            # 🔑 Senin dosyanda: name = il adı, number = il kodu
            il_kodu = (
                props.get("number") or  # öncelik
                props.get("id") or
                props.get("il_kodu") or
                props.get("ISO_2") or
                props.get("ISO3166-2")
            )
            il_adi = (
                props.get("name") or
                props.get("il_adi") or
                props.get("NAME_1") or
                props.get("NAME_TR") or
                props.get("NAME") or
                props.get("Name") or
                props.get("ADI")
            )

            if not il_kodu or not il_adi:
                print("⚠️  Atlanan özellik: il_kodu veya il_adi eksik")
                continue

            il_kodu = str(il_kodu)

            geom = shape(feature['geometry'])
            centroid = geom.centroid

            merkez_info = {
                'il_kodu': il_kodu,
                'il_adi': il_adi,
                'lon': round(centroid.x, 6),
                'lat': round(centroid.y, 6),
                # Not: geom.area derece^2 cinsinden; karşılaştırma için yeterli.
                'alan_km2': round(geom.area, 2)
            }

            merkezler[il_kodu] = merkez_info
            merkezler_list.append(merkez_info)

            print(f"   ✓ {il_kodu:>2} - {il_adi:<20} → ({centroid.x:.4f}, {centroid.y:.4f})")

        except Exception as e:
            print(f"⚠️  Hata (özellik işlenirken): {e}")
            continue

    print(f"\n📊 Toplam {len(merkezler)} il merkezi hesaplandı")

    # Eğer hiç kayıt yoksa dosya yazma ve istatistikte boş liste hatasını önle
    if not merkezler_list:
        print("❌ İl merkezi çıkarılamadı. Muhtemel nedenler:")
        print("   • GeoJSON properties anahtarları beklenenden farklı (name/number yok)")
        print("   • geometry alanı hatalı")
        return False

    # JSON kaydet
    print(f"\n💾 JSON kaydediliyor: {OUTPUT_JSON}")
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(merkezler, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON kaydedildi: {OUTPUT_JSON}")

    # CSV kaydet
    print(f"\n💾 CSV kaydediliyor: {OUTPUT_CSV}")
    import csv
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['il_kodu', 'il_adi', 'lon', 'lat', 'alan_km2'])
        writer.writeheader()
        sorted_merkezler = sorted(merkezler_list, key=lambda x: int(x['il_kodu']))
        writer.writerows(sorted_merkezler)
    print(f"✅ CSV kaydedildi: {OUTPUT_CSV}")

    # Özet istatistikler
    print("\n" + "=" * 60)
    print("📈 İSTATİSTİKLER")
    print("=" * 60)

    lons = [m['lon'] for m in merkezler_list]
    lats = [m['lat'] for m in merkezler_list]

    print(f"Boylam aralığı: {min(lons):.4f} - {max(lons):.4f}")
    print(f"Enlem aralığı:  {min(lats):.4f} - {max(lats):.4f}")
    print(f"Ortalama boylam: {sum(lons) / len(lons):.4f}")
    print(f"Ortalama enlem:  {sum(lats) / len(lats):.4f}")

    sorted_by_area = sorted(merkezler_list, key=lambda x: x['alan_km2'], reverse=True)
    print(f"\n🏆 En büyük 3 il (alan):")
    for i, il in enumerate(sorted_by_area[:3], 1):
        print(f"   {i}. {il['il_adi']}: {il['alan_km2']:.2f} (göreli)")

    print(f"\n🔹 En küçük 3 il (alan):")
    for i, il in enumerate(sorted_by_area[-3:], 1):
        print(f"   {i}. {il['il_adi']}: {il['alan_km2']:.2f} (göreli)")

    print("\n" + "=" * 60)
    print("✅ İŞLEM TAMAMLANDI!")
    print("=" * 60)
    print("\nÇıktı dosyaları:")
    print(f"  📄 JSON: {OUTPUT_JSON.absolute()}")
    print(f"  📄 CSV:  {OUTPUT_CSV.absolute()}")
    print("\nBu dosyaları artık simulation.py'de kullanabilirsiniz!")

    return True


def merkezleri_test_et():
    """Üretilen merkezleri test et (opsiyonel)"""
    print("\n" + "=" * 60)
    print("🧪 MERKEZLERİ TEST EDİYORUZ")
    print("=" * 60)

    try:
        with open(OUTPUT_JSON, 'r', encoding='utf-8') as f:
            merkezler = json.load(f)

        if not merkezler:
            print("⚠️  Test edilecek merkez bulunamadı.")
            return

        TURKIYE_LON_MIN, TURKIYE_LON_MAX = 26.0, 44.8
        TURKIYE_LAT_MIN, TURKIYE_LAT_MAX = 36.0, 42.1

        disarida = []
        for info in merkezler.values():
            lon, lat = info['lon'], info['lat']
            if not (TURKIYE_LON_MIN <= lon <= TURKIYE_LON_MAX and
                    TURKIYE_LAT_MIN <= lat <= TURKIYE_LAT_MAX):
                disarida.append(info['il_adi'])

        if disarida:
            print(f"⚠️  Türkiye sınırları dışındaki iller: {', '.join(disarida)}")
        else:
            print("✅ Tüm il merkezleri Türkiye sınırları içinde!")

        # Örnek birkaç il
        ornek_kodlar = ['34', '6', '35', '1', '16']  # İstanbul, Ankara, İzmir, Adana, Bursa
        print("\n📍 Örnek İl Koordinatları:")
        for kod in ornek_kodlar:
            if kod in merkezler:
                info = merkezler[kod]
                print(f"   {info['il_adi']:<15} → ({info['lon']:.4f}, {info['lat']:.4f})")

        print("\n✅ Test tamamlandı!")

    except FileNotFoundError:
        print("❌ Test edilecek dosya bulunamadı!")


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     🇹🇷  TÜRKİYE İL MERKEZLERİ ÇIKARICI                     ║
║                                                              ║
║  GeoJSON'dan her ilin merkez koordinatlarını hesaplar       ║
║  ve JSON + CSV formatlarında kaydeder.                      ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)

    success = il_merkezlerini_cikart()

    if success:
        merkezleri_test_et()
        print("\n" + "=" * 60)
        print("🎉 SONRAKI ADIMLAR:")
        print("=" * 60)
        print("1. ✅ data/il_merkezleri.json dosyasını kontrol et")
        print("2. 📊 data/il_nufuslari.csv dosyasını hazırla (örnek:)")
        print("      il_kodu,il_adi,nufus")
        print("      34,İstanbul,15840900")
        print("      6,Ankara,5747325")
        print("3. 🚀 PopulasyonDagitici sınıfını yazalım!")
    else:
        print("\n❌ İşlem başarısız. Hataları kontrol edin.")
