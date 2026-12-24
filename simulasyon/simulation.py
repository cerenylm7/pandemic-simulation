#!/usr/bin/env python3


import pandas as pd
import numpy as np
import json
from shapely.geometry import shape
import random
from pathlib import Path
import plotly.graph_objects as go
import os

from simulasyon.risk_model import SimulasyonRiskHesaplayici
from simulasyon.birey import Birey, SaglikCalisani
from simulasyon.populasyon_dagitici import PopulasyonDagitici


def turkiye_sinirlarini_hesapla(geojson_path):

    try:
        with open(geojson_path, "r", encoding="utf-8") as f:
            geo_data = json.load(f)

        min_lon, min_lat = float('inf'), float('inf')
        max_lon, max_lat = float('-inf'), float('-inf')

        for feature in geo_data['features']:
            geom = shape(feature['geometry'])
            bounds = geom.bounds

            min_lon = min(min_lon, bounds[0])
            min_lat = min(min_lat, bounds[1])
            max_lon = max(max_lon, bounds[2])
            max_lat = max(max_lat, bounds[3])

        return (min_lon, max_lon, min_lat, max_lat)

    except Exception as e:
        print(f"   ⚠️  GeoJSON sınırları okunamadı: {e}")
        return (25.7, 44.8, 35.8, 42.1)


class AIDestekliSimulasyonMotoru:
    def __init__(self, veri_dosyasi, geojson_path="../data/turkiye_provinces.geojson"):
        self.veri_dosyasi = veri_dosyasi
        self.geojson_path = geojson_path
        self.covid_data = None
        self.populasyon = []
        self.gun = 0

        self.TURKIYE_SINIRLAR = turkiye_sinirlarini_hesapla(geojson_path)
        print(f"🇹🇷 Gerçek Türkiye sınırları (GeoJSON'dan): {self.TURKIYE_SINIRLAR}")

        self.gunluk_saglikli = []
        self.gunluk_enfekte = []
        self.gunluk_iyilesen = []
        self.gunluk_olum = []

        self.risk_hesaplayici = SimulasyonRiskHesaplayici()
        self.ai_aktif = False

        self.geo = None
        self.il_merkezleri = {}

        print("✅ AI Destekli Simülasyon Motoru (STATIC HOSPITALS) oluşturuldu")

    def hazirla(self, max_birey=None, saglik_calisani_orani=0.05, ai_kullan=True):
        print("\n🚀 Türkiye Haritalı Simülasyon Hazırlanıyor...")

        if not self._veri_yukle():
            return False

        self.ai_aktif = self.risk_hesaplayici.hazirla()
        if not self.ai_aktif:
            print("❌ AI modeli yüklenemedi!")
            return False

        if not self._populasyon_olustur_il_bazli(max_birey, saglik_calisani_orani):
            return False

        self._ilk_enfeksiyonlari_baslat()

        print("✅ Simülasyon hazır (İl bazlı dağıtım)!")
        return True

    def _il_merkezlerini_yukle(self):

        try:
            import os
            # Proje kökünü bul
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)
            csv_path = os.path.join(project_root, "data", "il_merkezleri.csv")

            df = pd.read_csv(csv_path)

            for _, row in df.iterrows():
                il_kodu = str(int(row['il_kodu']))
                self.il_merkezleri[il_kodu] = {
                    'il_adi': row['il_adi'],
                    'x': float(row['lon']),
                    'y': float(row['lat'])
                }

            print(f"   🏥 {len(self.il_merkezleri)} il merkezi CSV'den yüklendi")
            return True

        except Exception as e:
            print(f"   ⚠️ İl merkezleri CSV'den yüklenemedi: {e}")
            return False

    def _populasyon_olustur_il_bazli(self, max_birey=None, saglik_calisani_orani=0.05):

        try:
            print("\n📍 İl bazlı popülasyon oluşturuluyor...")

            self._il_merkezlerini_yukle()


            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)
            nufus_csv_path = os.path.join(project_root, "data", "il_nufuslari.csv")

            dagitici = PopulasyonDagitici(
                self.geojson_path,
                nufus_csv_path
            )

            birey_sayisi = max_birey if max_birey else len(self.covid_data)
            birey_sayisi = min(birey_sayisi, len(self.covid_data))

            dagilim = dagitici.dagilim_hesapla(birey_sayisi)

            bireyler_data = dagitici.populasyon_olustur_detayli(
                self.covid_data,
                dagilim,
                verbose=False
            )

            print("\n🧬 Birey nesneleri oluşturuluyor...")
            self.populasyon = []

            for birey_data in bireyler_data:
                risk_skoru = self.risk_hesaplayici.model_yoneticisi.risk_hesapla_tekil(
                    birey_data['risk_faktorleri']
                )

                if len(self.populasyon) < 5:
                    print(f"   🧬 Birey {len(self.populasyon) + 1}: Yaş={birey_data['yas']}, Risk={risk_skoru:.3f}")

                birey = Birey(
                    birey_id=birey_data['birey_id'],
                    yas=birey_data['yas'],
                    x=birey_data['x'],
                    y=birey_data['y'],
                    ai_risk_skoru=risk_skoru
                )

                birey.il_kodu = birey_data['il_kodu']
                birey.il_adi = birey_data['il_adi']

                self.populasyon.append(birey)

            self._saglik_calisanlari_ekle_il_merkezlerine(saglik_calisani_orani)

            print(f"✅ {len(self.populasyon):,} kişilik popülasyon oluşturuldu")
            print(f"   📍 İl bazlı dağıtım: {len(dagilim)} il")

            saglik_sayisi = sum(1 for b in self.populasyon if hasattr(b, 'saglik_calisani') and b.saglik_calisani)
            print(f"   🏥 Hastane sayısı: {saglik_sayisi}")

            return True

        except Exception as e:
            print(f"❌ İl bazlı popülasyon hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _saglik_calisanlari_ekle_il_merkezlerine(self, oran=0.05):


        print(f"\n🏥 Her ile 1 hastane yerleştiriliyor...")

        ekli_hastane = 0
        for il_kodu in self.il_merkezleri.keys():
            merkez_x = self.il_merkezleri[il_kodu]['x']
            merkez_y = self.il_merkezleri[il_kodu]['y']
            il_adi = self.il_merkezleri[il_kodu]['il_adi']


            offset_x = random.uniform(-0.02, 0.02)
            offset_y = random.uniform(-0.02, 0.02)

            hastane = SaglikCalisani(
                birey_id=f"HASTANE_{il_kodu}",
                yas=random.randint(25, 55),
                x=merkez_x + offset_x,
                y=merkez_y + offset_y,
                ai_risk_skoru=0.3
            )

            hastane.il_kodu = il_kodu
            hastane.il_adi = il_adi


            hastane.ilk_x = hastane.x
            hastane.ilk_y = hastane.y

            self.populasyon.append(hastane)
            ekli_hastane += 1

        print(f"   ✅ {ekli_hastane} hastane (her ile 1 tane) yerleştirildi")
    def akiskan_animasyon_baslat(self, sure=30, fps=20):

        print(f"\n🎬 Plotly ile {sure} sn animasyon oluşturuluyor...")

        try:
            with open(self.geojson_path, "r", encoding="utf-8") as f:
                self.geo = json.load(f)
        except FileNotFoundError:
            print(f"❌ GeoJSON dosyası bulunamadı: {self.geojson_path}")
            return

        frame_sayisi = sure * fps
        frames = []


        for frame_idx in range(frame_sayisi):
            self._simulasyon_adimi()
            frame_data = self._frame_olustur(frame_idx)
            frames.append(frame_data)


        first_frame = frames[0]


        fig = go.Figure(
            data=list(first_frame['data']),
            layout=go.Layout(
                autosize=True,
                margin=dict(l=0, r=0, t=50, b=0),
                title={
                    'text': "🦠 Türkiye COVID-19 Pandemi Simülasyonu",
                    'x': 0.5,
                    'xanchor': 'center',
                    'font': {'size': 20, 'color': '#1a237e'}
                },
                xaxis=dict(
                    range=[self.TURKIYE_SINIRLAR[0] - 0.5, self.TURKIYE_SINIRLAR[1] + 0.5],
                    showgrid=False,
                    zeroline=False,
                    showticklabels=False
                ),
                yaxis=dict(
                    range=[self.TURKIYE_SINIRLAR[2] - 0.5, self.TURKIYE_SINIRLAR[3] + 0.5],
                    showgrid=False,
                    zeroline=False,
                    showticklabels=False,
                    scaleanchor="x",
                    scaleratio=1
                ),
                plot_bgcolor='white',
                hovermode='closest',
                updatemenus=[{
                    'type': 'buttons',
                    'showactive': False,
                    'buttons': [
                        {
                            'label': '▶ Oynat',
                            'method': 'animate',
                            'args': [None, {
                                'frame': {'duration': 1000 // fps, 'redraw': True},  # ← REDRAW TRUE!
                                'fromcurrent': True,
                                'mode': 'immediate',
                                'transition': {'duration': 0}
                            }]
                        },
                        {
                            'label': '⏸ Duraklat',
                            'method': 'animate',
                            'args': [[None], {
                                'frame': {'duration': 0, 'redraw': False},
                                'mode': 'immediate',
                                'transition': {'duration': 0}
                            }]
                        }
                    ],
                    'x': 0.1,
                    'y': 1.15
                }],
                sliders=[{
                    'active': 0,
                    'yanchor': 'top',
                    'xanchor': 'left',
                    'currentvalue': {
                        'prefix': 'Gün: ',
                        'visible': True,
                        'xanchor': 'right'
                    },
                    'pad': {'b': 10, 't': 50},
                    'len': 0.9,
                    'x': 0.1,
                    'y': 0,
                    'steps': [{
                        'args': [[f['name']], {
                            'frame': {'duration': 0, 'redraw': True},  # ← REDRAW TRUE!
                            'mode': 'immediate',
                            'transition': {'duration': 0}
                        }],
                        'method': 'animate',
                        'label': str(round(i / fps, 1))
                    } for i, f in enumerate(frames)]
                }]
            ),
            frames=frames
        )

        output_path = Path("xai_outputs/simulation.html")
        output_path.parent.mkdir(exist_ok=True)

        fig.write_html(
            str(output_path),
            config={
                'responsive': True,
                'displayModeBar': True,
                'scrollZoom': True
            }
        )
        print(f"✅ İnteraktif animasyon kaydedildi: {output_path}")

        import webbrowser
        webbrowser.open(f'file://{output_path.absolute()}')

    def _frame_olustur(self, frame_idx):

        data = []


        for feature in self.geo["features"]:
            geom = shape(feature["geometry"])

            if geom.geom_type == "Polygon":
                x, y = geom.exterior.xy
                data.append(go.Scatter(
                    x=list(x), y=list(y),
                    mode='lines',
                    line=dict(color='#444444', width=1),
                    showlegend=False,
                    hoverinfo='skip'
                ))
            elif geom.geom_type == "MultiPolygon":
                for poly in geom.geoms:
                    x, y = poly.exterior.xy
                    data.append(go.Scatter(
                        x=list(x), y=list(y),
                        mode='lines',
                        line=dict(color='#444444', width=1),
                        showlegend=False,
                        hoverinfo='skip'
                    ))


        renk_haritasi = {
            "iyileşti": "#00FF00",
            "vefat": "#FF00FF",
            "hasta": "#F44336",
            "sağlıklı": "#1565C0",
        }


        for durum in ["iyileşti", "vefat", "hasta", "sağlıklı"]:
            renk = renk_haritasi[durum]


            bireyler = [b for b in self.populasyon
                        if not (hasattr(b, 'saglik_calisani') and b.saglik_calisani)
                        and b.saglik_durumu == durum]


            if durum == "sağlıklı":
                hastaneler = [b for b in self.populasyon
                              if hasattr(b, 'saglik_calisani') and b.saglik_calisani]
                bireyler.extend(hastaneler)


            x_coords = []
            y_coords = []
            sizes = []
            symbols = []
            line_widths = []

            for b in bireyler:

                if hasattr(b, 'saglik_calisani') and b.saglik_calisani:
                    if hasattr(b, 'ilk_x') and hasattr(b, 'ilk_y'):
                        x_coords.append(b.ilk_x)
                        y_coords.append(b.ilk_y)
                    else:
                        x_coords.append(b.x)
                        y_coords.append(b.y)
                    sizes.append(18)
                    symbols.append('triangle-up')
                    line_widths.append(3)
                else:
                    x_coords.append(b.x)
                    y_coords.append(b.y)
                    line_widths.append(0)

                    if durum == "vefat":
                        sizes.append(15)
                        symbols.append('star')
                    elif durum == "iyileşti":
                        sizes.append(12)
                        symbols.append('diamond')
                    else:
                        sizes.append(6 if durum == "hasta" else 6)
                        symbols.append('circle')



            if not x_coords:
                x_coords = [0]
                y_coords = [0]
                sizes = [0.1]
                symbols = ['circle']
                line_widths = [0]

            data.append(go.Scatter(
                x=x_coords,
                y=y_coords,
                mode='markers',
                marker=dict(
                    color=renk,
                    size=sizes,
                    symbol=symbols,
                    opacity=1.0 if durum in ["vefat", "iyileşti"] else 0.8,
                    line=dict(color='black', width=line_widths)
                ),
                name=durum.capitalize(),
                showlegend=(frame_idx == 0),
                hovertemplate=f'<b>{durum.capitalize()}</b><extra></extra>'
            ))


        saglikli_count = sum(1 for b in self.populasyon if b.saglik_durumu == "sağlıklı")
        hasta_count = sum(1 for b in self.populasyon if b.saglik_durumu == "hasta")
        iyilesen_count = sum(1 for b in self.populasyon if b.saglik_durumu == "iyileşti")
        olum_count = sum(1 for b in self.populasyon if b.saglik_durumu == "vefat")
        toplam = len(self.populasyon)

        return go.Frame(
            data=data,
            name=str(frame_idx),
            layout=go.Layout(
                annotations=[{
                    'text': (f'<b>Gün {int(self.gun)}</b><br>'
                             f'Toplam: {toplam}<br>'
                             f'━━━━━━━━<br>'
                             f'🔵 Sağlıklı: {saglikli_count} ({100 * saglikli_count / toplam:.1f}%)<br>'
                             f'🔴 Hasta: {hasta_count} ({100 * hasta_count / toplam:.1f}%)<br>'
                             f'💎 İyileşen: {iyilesen_count} ({100 * iyilesen_count / toplam:.1f}%)<br>'
                             f'⭐ Vefat: {olum_count} ({100 * olum_count / toplam:.1f}%)'),
                    'xref': 'paper',
                    'yref': 'paper',
                    'x': 0.02,
                    'y': 0.98,
                    'xanchor': 'left',
                    'yanchor': 'top',
                    'showarrow': False,
                    'bgcolor': 'rgba(26, 35, 126, 0.9)',
                    'bordercolor': 'black',
                    'borderwidth': 2,
                    'font': {'size': 12, 'color': 'white'}
                }]
            )
        )
    def _simulasyon_adimi(self):

        self.gun += 0.1

        hastaneler = [b for b in self.populasyon
                      if hasattr(b, 'saglik_calisani') and b.saglik_calisani]

        for hastane in hastaneler:
            if hasattr(hastane, 'ilk_x'):
                hastane.x = hastane.ilk_x
                hastane.y = hastane.ilk_y

        for birey in self.populasyon:
            if not birey.vefat:
                if not (hasattr(birey, 'saglik_calisani') and birey.saglik_calisani):
                    birey.hareket_et(sinirlar=self.TURKIYE_SINIRLAR)

                birey.durum_guncelle()

        self._bulasma_kontrolu()

    def _bulasma_kontrolu(self):

        hasta_bireyler = [b for b in self.populasyon if b.hasta]

        saglikli_normal_bireyler = [b for b in self.populasyon
                                    if b.saglik_durumu == "sağlıklı"
                                    and not (hasattr(b, 'saglik_calisani') and b.saglik_calisani)]



        for hasta in hasta_bireyler:
            # Sadece normal bireylere bulaş
            for saglikli in saglikli_normal_bireyler:
                mesafe = hasta.mesafe_hesapla(saglikli)
                if mesafe < 0.2:
                    bulasma_sansi = 0.05 * hasta.ai_risk_skoru
                    if random.random() < bulasma_sansi:
                        saglikli.hastalik_baslat()


    def _veri_yukle(self):
        try:
            if self.veri_dosyasi.endswith(('.xlsx', '.xls')):
                self.covid_data = pd.read_excel(self.veri_dosyasi)
            else:
                self.covid_data = pd.read_csv(self.veri_dosyasi)
            print(f"✅ {len(self.covid_data):,} satır veri yüklendi.")
            return True
        except Exception as e:
            print(f"❌ Veri yüklenemedi: {e}")
            return False

    def _ilk_enfeksiyonlari_baslat(self, enfekte_sayisi=5):

        saglikli_bireyler = [b for b in self.populasyon
                             if b.saglik_durumu == "sağlıklı"
                             and not (hasattr(b, 'saglik_calisani') and b.saglik_calisani)]

        if saglikli_bireyler:
            ilk_hastalar = random.sample(saglikli_bireyler,
                                         min(enfekte_sayisi, len(saglikli_bireyler)))
            for hasta in ilk_hastalar:
                hasta.hastalik_baslat()
            print(f"🦠 {len(ilk_hastalar)} kişi ile enfeksiyon başlatıldı.")


if __name__ == "__main__":
    import os


    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)


    data_path = os.path.join(project_root, "data", "Mortality_CovidData.xlsx")
    geojson_path = os.path.join(project_root, "data", "turkiye_provinces.geojson")

    sim = AIDestekliSimulasyonMotoru(data_path, geojson_path=geojson_path)

    if sim.hazirla(max_birey=None, saglik_calisani_orani=0.05):
        sim.akiskan_animasyon_baslat(sure=30, fps=10)