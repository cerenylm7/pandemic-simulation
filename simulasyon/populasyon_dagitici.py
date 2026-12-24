#!/usr/bin/env python3


import json
import pandas as pd
import random
from pathlib import Path
from shapely.geometry import shape, Point


class PopulasyonDagitici:
    def __init__(self, geojson_path, nufus_csv_path):
        self.geojson_path = Path(geojson_path)
        self.nufus_csv_path = Path(nufus_csv_path)
        self.il_merkezleri = {}
        self.il_nufuslari = {}
        self.il_geometrileri = {}
        self._veri_yukle()

    def _veri_yukle(self):
        """GeoJSON venüfusyükle"""
        print("\n📂 Veri Yükleniyor...")


        try:
            with open(self.geojson_path, 'r', encoding='utf-8') as f:
                geo_data = json.load(f)
            print(f"   ✅ GeoJSON yüklendi: {len(geo_data['features'])} feature")
        except Exception as e:
            print(f"   ❌ GeoJSON hatası: {e}")
            raise


        try:
            nufus_df = pd.read_csv(self.nufus_csv_path)
            print(f"   ✅ Nüfus CSV yüklendi: {len(nufus_df)} satır")

            nufus_df['il_kodu'] = nufus_df['il_kodu'].astype(int).astype(str)

            for _, row in nufus_df.iterrows():
                il_kodu = str(row['il_kodu'])
                self.il_nufuslari[il_kodu] = int(row['nufus'])

            print(f"   🔍 Nüfus CSV'deki il kodları: {sorted(self.il_nufuslari.keys(), key=int)[:10]}...")

        except Exception as e:
            print(f"   ❌ Nüfus CSV hatası: {e}")
            raise


        print("\n   🗺️  GeoJSON geometrileri işleniyor...")
        basarili = 0
        atlanan = 0

        for idx, feature in enumerate(geo_data['features']):
            props = feature.get('properties', {})

            if idx == 0:
                print(f"   🔬 İlk feature properties: {props}")


            raw_kod = (
                props.get('plaka') or
                props.get('number') or
                props.get('il_kodu') or
                props.get('id')
            )

            if not raw_kod:
                if idx < 3:
                    print(f"   ⚠️  Feature #{idx}: İl kodu bulunamadı")
                atlanan += 1
                continue


            try:
                if isinstance(raw_kod, str):
                    raw_kod = raw_kod.replace('TR', '').strip()
                il_kodu = str(int(raw_kod))
            except (ValueError, TypeError):
                if idx < 3:
                    print(f"   ⚠️  Feature #{idx}: Geçersiz kod '{raw_kod}'")
                atlanan += 1
                continue


            il_adi = (
                props.get('il_adi') or
                props.get('name') or
                props.get('NAME_1') or
                f'İl_{il_kodu}'
            )


            try:
                geom = shape(feature['geometry'])

                if not geom.is_valid:
                    geom = geom.buffer(0)
                    if not geom.is_valid:
                        continue

                self.il_geometrileri[il_kodu] = geom

                rep_point = geom.representative_point()

                self.il_merkezleri[il_kodu] = {
                    'il_adi': il_adi,
                    'lon': rep_point.x,
                    'lat': rep_point.y,
                    'geometry': geom
                }

                basarili += 1

                if basarili <= 3:
                    print(f"   ✅ {il_kodu:>2} - {il_adi:<15} → ({rep_point.x:.2f}, {rep_point.y:.2f})")

            except Exception as e:
                if basarili < 3:
                    print(f"   ❌ {il_adi} ({il_kodu}): {e}")


        print(f"\n   📊 İşlem Özeti:")
        print(f"      ✅ Başarılı: {basarili} geometri")
        print(f"      ⏭️  Atlanan: {atlanan}")
        print(f"   🔍 İl kodları: {sorted(self.il_geometrileri.keys(), key=int)[:10]}")

        eslesen = set(self.il_nufuslari.keys()) & set(self.il_geometrileri.keys())
        print(f"\n   🔗 Eşleşme: {len(eslesen)}/{len(self.il_nufuslari)} il")

        if basarili == 0:
            raise ValueError("Geometri yüklenemedi!")

        print("   " + "=" * 50)

    def dagilim_hesapla(self, toplam_birey):

        print(f"\n🧮 Popülasyon Dağılımı ({toplam_birey:,} birey)...")

        eslesen = set(self.il_merkezleri.keys()) & set(self.il_nufuslari.keys())

        if not eslesen:
            print("   ❌ Eşleşen il yok!")
            return {}

        toplam_nufus = sum(self.il_nufuslari[k] for k in eslesen)
        dagilim = {}

        for il_kodu in sorted(eslesen, key=int):
            nufus = self.il_nufuslari[il_kodu]
            il_merkez = self.il_merkezleri[il_kodu]

            oran = nufus / toplam_nufus
            birey_sayisi = int(toplam_birey * oran)

            if birey_sayisi > 0:
                dagilim[il_kodu] = birey_sayisi
                emoji = "🗺️ " if il_kodu in self.il_geometrileri else "📍"
                print(f"   {emoji} {il_kodu:>2} - {il_merkez['il_adi']:<20} → {birey_sayisi:4} ({100*oran:.1f}%)")

        atanan = sum(dagilim.values())
        kalan = toplam_birey - atanan

        if kalan > 0:
            en_buyukler = sorted(dagilim.keys(), key=lambda k: dagilim[k], reverse=True)
            for i in range(min(kalan, len(en_buyukler))):
                dagilim[en_buyukler[i]] += 1

        print(f"   ✅ Toplam: {sum(dagilim.values()):,} kişi")
        print("   " + "=" * 50)
        return dagilim

    def populasyon_olustur_detayli(self, covid_data, dagilim, verbose=True):

        if verbose:
            print(f"\n🏗️  {sum(dagilim.values()):,} birey oluşturuluyor...")

        bireyler = []
        birey_id = 0
        covid_idx = 0

        for il_kodu, sayi in dagilim.items():
            if sayi == 0:
                continue

            il_merkez = self.il_merkezleri[il_kodu]

            for _ in range(sayi):
                if covid_idx >= len(covid_data):
                    covid_idx = 0

                row = covid_data.iloc[covid_idx]
                x, y = self._geometri_icinde_nokta_uret(il_kodu)
                yas = self._yas_isle(row.get('Age', 65))

                bireyler.append({
                    'birey_id': birey_id,
                    'il_kodu': il_kodu,
                    'il_adi': il_merkez['il_adi'],
                    'x': x,
                    'y': y,
                    'yas': yas,
                    'risk_faktorleri': self._risk_faktorleri(row, yas)
                })

                birey_id += 1
                covid_idx += 1

        if verbose:
            print(f"   ✅ {len(bireyler):,} birey hazır")
            print("   " + "=" * 50)

        return bireyler

    def _yas_isle(self, yas):

        if isinstance(yas, (int, float)):
            return int(yas)

        s = str(yas).strip()
        if '>80' in s: return 85
        elif '>70' in s: return 75
        elif '>60' in s: return 65
        elif '0-60' in s: return 45
        return 65

    def _risk_faktorleri(self, row, yas):

        return {
            'Age': yas,
            'Severity': row.get('Severity', 0),
            'MI': row.get('MI', 0),
            'PVD': row.get('PVD', 0),
            'CHF': row.get('CHF', 0),
            'CVD': row.get('CVD', 0),
            'DEMENT': row.get('DEMENT', 0),
            'COPD': row.get('COPD', 0),
            'DM Complicated': row.get('DM Complicated', 0),
            'DM Simple': row.get('DM Simple', 0),
            'Renal Disease': row.get('Renal Disease', 0),
            'All CNS': row.get('All CNS', 0),
            'Pure CNS': row.get('Pure CNS', 0),
            'Stroke': row.get('Stroke', 0),
            'Seizure': row.get('Seizure', 0),
            'O2 Sat < 94': row.get('O2 Sat < 94', 0),
            'Temp > 38': row.get('Temp > 38', 0),
            'MAP < 70': row.get('MAP < 70', 0),
            'D-Dimer > 3': row.get('D-Dimer > 3', 0),
            'PltsScore': row.get('PltsScore', 0),
            'INR > 1.2': row.get('INR > 1.2', 0),
            'BUN > 30': row.get('BUN > 30', 0),
            'CrtnScore': row.get('CrtnScore', 0),
            'Sodium < 139 or > 154': row.get('Sodium < 139 or > 154', 0),
            'Glucose <60 or > 500': row.get('Glucose <60 or > 500', 0),
            'AST > 40': row.get('AST > 40', 0),
            'ALT > 40': row.get('ALT > 40', 0),
            'WBC <1.8 or > 4.8': row.get('WBC <1.8 or > 4.8', 0),
            'Lymphocytes < 1': row.get('Lymphocytes < 1', 0),
            'IL6 > 150': row.get('IL6 > 150', 0),
            'Ferritin > 300': row.get('Ferritin > 300', 0),
            'C-Reactive Prot > 10': row.get('C-Reactive Prot > 10', 0),
            'Procalcitonin > 0.1': row.get('Procalcitonin > 0.1', 0),
            'Troponin > 0.1': row.get('Troponin > 0.1', 0)
        }

    def _geometri_icinde_nokta_uret(self, il_kodu):

        if il_kodu not in self.il_geometrileri:
            merkez = self.il_merkezleri[il_kodu]
            return merkez['lon'], merkez['lat']

        geom = self.il_geometrileri[il_kodu]


        geom_guvenli = geom.buffer(-0.05)


        if geom_guvenli.is_empty or not geom_guvenli.is_valid:
            geom_guvenli = geom

        bounds = geom_guvenli.bounds


        for _ in range(500):
            x = random.uniform(bounds[0], bounds[2])
            y = random.uniform(bounds[1], bounds[3])
            if geom_guvenli.contains(Point(x, y)):
                return x, y


        rep = geom_guvenli.representative_point()
        return rep.x, rep.y