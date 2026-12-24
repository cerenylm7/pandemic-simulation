#!/usr/bin/env python3
"""
GeoJSON'a İl Properties Ekler
turkiye_provinces.geojson dosyasına il_kodu ve il_adi ekler
"""

import json
from pathlib import Path

# İl merkez koordinatlarından il kodları çıkar
IL_MERKEZLERI = {
    1: {"il_adi": "Adana", "lon": 35.594837, "lat": 37.461414},
    2: {"il_adi": "Adıyaman", "lon": 38.335741, "lat": 37.804617},
    3: {"il_adi": "Afyonkarahisar", "lon": 30.655669, "lat": 38.622477},
    4: {"il_adi": "Ağrı", "lon": 43.050926, "lat": 39.748055},
    5: {"il_adi": "Amasya", "lon": 35.833333, "lat": 40.65},
    6: {"il_adi": "Ankara", "lon": 32.853333, "lat": 39.925533},
    7: {"il_adi": "Antalya", "lon": 30.713333, "lat": 36.896667},
    8: {"il_adi": "Artvin", "lon": 41.818056, "lat": 41.183611},
    9: {"il_adi": "Aydın", "lon": 27.845833, "lat": 37.851389},
    10: {"il_adi": "Balıkesir", "lon": 27.886111, "lat": 39.648611},
    11: {"il_adi": "Bilecik", "lon": 29.983056, "lat": 40.150278},
    12: {"il_adi": "Bingöl", "lon": 40.498611, "lat": 38.885278},
    13: {"il_adi": "Bitlis", "lon": 42.108611, "lat": 38.400833},
    14: {"il_adi": "Bolu", "lon": 31.605833, "lat": 40.739167},
    15: {"il_adi": "Burdur", "lon": 30.290278, "lat": 37.726111},
    16: {"il_adi": "Bursa", "lon": 29.066667, "lat": 40.183333},
    17: {"il_adi": "Çanakkale", "lon": 26.406389, "lat": 40.145556},
    18: {"il_adi": "Çankırı", "lon": 33.613333, "lat": 40.601389},
    19: {"il_adi": "Çorum", "lon": 34.955556, "lat": 40.550833},
    20: {"il_adi": "Denizli", "lon": 29.086667, "lat": 37.776389},
    21: {"il_adi": "Diyarbakır", "lon": 40.220833, "lat": 37.913889},
    22: {"il_adi": "Edirne", "lon": 26.555833, "lat": 41.677222},
    23: {"il_adi": "Elazığ", "lon": 39.226667, "lat": 38.681111},
    24: {"il_adi": "Erzincan", "lon": 39.490833, "lat": 39.750833},
    25: {"il_adi": "Erzurum", "lon": 41.276667, "lat": 39.908333},
    26: {"il_adi": "Eskişehir", "lon": 30.520556, "lat": 39.776667},
    27: {"il_adi": "Gaziantep", "lon": 37.376111, "lat": 37.066667},
    28: {"il_adi": "Giresun", "lon": 38.389167, "lat": 40.912778},
    29: {"il_adi": "Gümüşhane", "lon": 39.480833, "lat": 40.460278},
    30: {"il_adi": "Hakkari", "lon": 43.740833, "lat": 37.574167},
    31: {"il_adi": "Hatay", "lon": 36.401944, "lat": 36.401944},
    32: {"il_adi": "Isparta", "lon": 30.551944, "lat": 37.764722},
    33: {"il_adi": "Mersin", "lon": 34.641389, "lat": 36.812222},
    34: {"il_adi": "İstanbul", "lon": 28.978359, "lat": 41.008238},
    35: {"il_adi": "İzmir", "lon": 27.142826, "lat": 38.423734},
    36: {"il_adi": "Kars", "lon": 43.097778, "lat": 40.608333},
    37: {"il_adi": "Kastamonu", "lon": 33.782778, "lat": 41.388889},
    38: {"il_adi": "Kayseri", "lon": 35.488889, "lat": 38.733611},
    39: {"il_adi": "Kırklareli", "lon": 27.225833, "lat": 41.733333},
    40: {"il_adi": "Kırşehir", "lon": 34.160833, "lat": 39.145833},
    41: {"il_adi": "Kocaeli", "lon": 29.881944, "lat": 40.765278},
    42: {"il_adi": "Konya", "lon": 32.483333, "lat": 37.866667},
    43: {"il_adi": "Kütahya", "lon": 29.983333, "lat": 39.424167},
    44: {"il_adi": "Malatya", "lon": 38.355556, "lat": 38.356944},
    45: {"il_adi": "Manisa", "lon": 27.428611, "lat": 38.619167},
    46: {"il_adi": "Kahramanmaraş", "lon": 36.937778, "lat": 37.585833},
    47: {"il_adi": "Mardin", "lon": 40.735278, "lat": 37.321389},
    48: {"il_adi": "Muğla", "lon": 28.363889, "lat": 37.215556},
    49: {"il_adi": "Muş", "lon": 41.501389, "lat": 38.743611},
    50: {"il_adi": "Nevşehir", "lon": 34.723889, "lat": 38.625},
    51: {"il_adi": "Niğde", "lon": 34.679444, "lat": 37.966667},
    52: {"il_adi": "Ordu", "lon": 37.881389, "lat": 40.983889},
    53: {"il_adi": "Rize", "lon": 40.521944, "lat": 41.020833},
    54: {"il_adi": "Sakarya", "lon": 30.400556, "lat": 40.756944},
    55: {"il_adi": "Samsun", "lon": 36.33, "lat": 41.292222},
    56: {"il_adi": "Siirt", "lon": 41.940833, "lat": 37.927778},
    57: {"il_adi": "Sinop", "lon": 35.153333, "lat": 42.026667},
    58: {"il_adi": "Sivas", "lon": 37.015556, "lat": 39.747778},
    59: {"il_adi": "Tekirdağ", "lon": 27.511389, "lat": 40.978056},
    60: {"il_adi": "Tokat", "lon": 36.554444, "lat": 40.316667},
    61: {"il_adi": "Trabzon", "lon": 39.726667, "lat": 41.005278},
    62: {"il_adi": "Tunceli", "lon": 39.54309, "lat": 39.107361},
    63: {"il_adi": "Şanlıurfa", "lon": 38.791667, "lat": 37.158333},
    64: {"il_adi": "Uşak", "lon": 29.406389, "lat": 38.682222},
    65: {"il_adi": "Van", "lon": 43.380556, "lat": 38.494444},
    66: {"il_adi": "Yozgat", "lon": 34.804444, "lat": 39.820556},
    67: {"il_adi": "Zonguldak", "lon": 31.788889, "lat": 41.456389},
    68: {"il_adi": "Aksaray", "lon": 34.03, "lat": 38.368333},
    69: {"il_adi": "Bayburt", "lon": 40.255278, "lat": 40.255278},
    70: {"il_adi": "Karaman", "lon": 33.215, "lat": 37.181111},
    71: {"il_adi": "Kırıkkale", "lon": 33.515278, "lat": 39.846944},
    72: {"il_adi": "Batman", "lon": 41.135278, "lat": 37.881111},
    73: {"il_adi": "Şırnak", "lon": 42.461111, "lat": 37.516667},
    74: {"il_adi": "Bartın", "lon": 32.3375, "lat": 41.635833},
    75: {"il_adi": "Ardahan", "lon": 42.702222, "lat": 41.110556},
    76: {"il_adi": "Iğdır", "lon": 44.044167, "lat": 39.923611},
    77: {"il_adi": "Yalova", "lon": 29.276667, "lat": 40.655},
    78: {"il_adi": "Karabük", "lon": 32.626111, "lat": 41.200556},
    79: {"il_adi": "Kilis", "lon": 37.121111, "lat": 36.718333},
    80: {"il_adi": "Osmaniye", "lon": 36.247778, "lat": 37.074444},
    81: {"il_adi": "Düzce", "lon": 31.165556, "lat": 40.843889}
}


def geojson_geometriyi_ile_eslestir(geojson_path, output_path):
    """
    GeoJSON'daki her geometry'yi en yakın il merkezine göre eşleştir
    """
    print("🔧 GeoJSON Properties Ekleniyor...\n")

    # GeoJSON yükle
    with open(geojson_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"📂 Mevcut feature sayısı: {len(data['features'])}")

    # Her feature için properties ekle
    from shapely.geometry import shape, Point

    for i, feature in enumerate(data['features']):
        geom = shape(feature['geometry'])
        centroid = geom.centroid

        # En yakın il merkezini bul
        min_mesafe = float('inf')
        eslesen_il = None

        for il_kodu, il_data in IL_MERKEZLERI.items():
            merkez = Point(il_data['lon'], il_data['lat'])
            mesafe = centroid.distance(merkez)

            if mesafe < min_mesafe:
                min_mesafe = mesafe
                eslesen_il = il_kodu

        # Properties ekle
        if eslesen_il:
            feature['properties'] = {
                'il_kodu': str(eslesen_il).zfill(2),
                'il_adi': IL_MERKEZLERI[eslesen_il]['il_adi'],
                'plaka': eslesen_il
            }
            print(f"   ✅ Feature {i + 1} -> {IL_MERKEZLERI[eslesen_il]['il_adi']} ({eslesen_il})")
        else:
            print(f"   ⚠️  Feature {i + 1} eşleştirilemedi")

    # Kaydet
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Düzeltilmiş GeoJSON kaydedildi: {output_path}")
    print(f"   Toplam {len(data['features'])} il eklendi")


if __name__ == "__main__":
    GEOJSON_PATH = "../data/turkiye_provinces.geojson"
    OUTPUT_PATH = "../data/turkiye_provinces_fixed.geojson"

    geojson_geometriyi_ile_eslestir(GEOJSON_PATH, OUTPUT_PATH)

    print("\n" + "=" * 60)
    print("🎯 Şimdi populasyon_dagitici.py'de şunu değiştirin:")
    print("   GEOJSON = '../data/turkiye_provinces_fixed.geojson'")
    print("=" * 60)