#!/usr/bin/env python3
"""
COVID-19 Pandemi Simülasyonu - AI Destekli Simülasyon Motoru
GeoJSON'dan gerçek sınırlar + İl bazlı dağıtım
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import json
from shapely.geometry import shape
import random
from pathlib import Path

from simulasyon.risk_model import SimulasyonRiskHesaplayici
from simulasyon.birey import Birey, SaglikCalisani
from simulasyon.populasyon_dagitici import PopulasyonDagitici

plt.rcParams['font.family'] = ['DejaVu Sans']


def turkiye_sinirlarini_hesapla(geojson_path):
    """GeoJSON'dan Türkiye'nin gerçek sınırlarını hesaplar"""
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

        # GeoJSON'dan GERÇEK sınırları çek
        self.TURKIYE_SINIRLAR = turkiye_sinirlarini_hesapla(geojson_path)
        print(f"🇹🇷 Gerçek Türkiye sınırları (GeoJSON'dan): {self.TURKIYE_SINIRLAR}")

        # İstatistikler
        self.gunluk_saglikli = []
        self.gunluk_enfekte = []
        self.gunluk_iyilesen = []
        self.gunluk_olum = []

        # AI
        self.risk_hesaplayici = SimulasyonRiskHesaplayici()
        self.ai_aktif = False

        # Görselleştirme
        self.fig = None
        self.ax = None
        self.scatter = None
        self.scatter_saglik = None
        self.stats_text = None
        self.geo = None
        self.saglik_merkezleri = []

        print("✅ AI Destekli Simülasyon Motoru (Haritalı + İl Bazlı) oluşturuldu")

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

    def _populasyon_olustur_il_bazli(self, max_birey=None, saglik_calisani_orani=0.05):
        """İl bazlı popülasyon oluştur"""
        try:
            print("\n📍 İl bazlı popülasyon oluşturuluyor...")

            nufus_csv_path = "data/il_nufuslari.csv"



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

            self._saglik_calisanlari_ekle(saglik_calisani_orani)

            print(f"✅ {len(self.populasyon):,} kişilik popülasyon oluşturuldu")
            print(f"   📍 İl bazlı dağıtım: {len(dagilim)} il")
            print(f"   👨‍⚕️ Sağlık çalışanı: {sum(1 for b in self.populasyon if isinstance(b, SaglikCalisani))}")

            return True

        except Exception as e:
            print(f"❌ İl bazlı popülasyon hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _saglik_calisanlari_ekle(self, oran=0.05):
        """Bazı bireyleri sağlık çalışanına dönüştür"""
        saglik_sayisi = int(len(self.populasyon) * oran)
        saglikli_bireyler = [b for b in self.populasyon
                             if not isinstance(b, SaglikCalisani)
                             and b.saglik_durumu == "sağlıklı"]

        if not saglikli_bireyler:
            return

        secilen = random.sample(saglikli_bireyler, min(saglik_sayisi, len(saglikli_bireyler)))

        for birey in secilen:
            idx = self.populasyon.index(birey)
            saglik_calisani = SaglikCalisani(
                birey_id=birey.birey_id,
                yas=birey.yas,
                x=birey.x,
                y=birey.y,
                ai_risk_skoru=birey.ai_risk_skoru
            )
            saglik_calisani.il_kodu = getattr(birey, 'il_kodu', None)
            saglik_calisani.il_adi = getattr(birey, 'il_adi', None)
            self.populasyon[idx] = saglik_calisani

    def _ornek_nufus_csv_olustur(self, dosya_yolu):
        """Örnek nüfus CSV oluştur"""
        ornek_nufus = pd.DataFrame({
            'il_kodu': ['34', '6', '35', '1', '16', '7', '55', '61', '33', '21',
                        '27', '38', '42', '20', '10', '54', '41', '58', '44', '52'],
            'il_adi': ['İstanbul', 'Ankara', 'İzmir', 'Adana', 'Bursa', 'Antalya',
                       'Samsun', 'Trabzon', 'Mersin', 'Diyarbakır', 'Gaziantep',
                       'Kayseri', 'Konya', 'Denizli', 'Balıkesir', 'Sakarya',
                       'Kocaeli', 'Sivas', 'Malatya', 'Ordu'],
            'nufus': [15840900, 5747325, 4463000, 2284631, 3134480, 2714925,
                      1362000, 818023, 1938389, 1804880, 2154051, 1441523,
                      2277017, 1056332, 1257590, 1068346, 2033441, 648424,
                      806677, 771932]
        })

        Path(dosya_yolu).parent.mkdir(parents=True, exist_ok=True)
        ornek_nufus.to_csv(dosya_yolu, index=False)
        print(f"   ✅ Örnek nüfus CSV oluşturuldu: {dosya_yolu}")

    def akiskan_animasyon_baslat(self, sure=30, fps=20):
        print(f"\n🎬 Harita üzerinde {sure} sn animasyon başlıyor...")

        self._animasyon_kurulum()
        frame_sayisi = sure * fps

        def animate(frame):
            self._simulasyon_adimi()
            self._gorselleri_guncelle()
            self._istatistik_metni_guncelle(frame)

            elements = []
            if hasattr(self, 'scatter') and self.scatter is not None:
                elements.append(self.scatter)
            if hasattr(self, 'scatter_saglik') and self.scatter_saglik is not None:
                elements.append(self.scatter_saglik)
            if hasattr(self, 'stats_text') and self.stats_text is not None:
                elements.append(self.stats_text)

            return tuple(elements)

        ani = animation.FuncAnimation(
            self.fig, animate, frames=frame_sayisi,
            interval=1000 // fps, blit=False, repeat=False
        )

        plt.tight_layout()
        plt.show()

    def _animasyon_kurulum(self):
        """Türkiye haritası görselleştirme"""
        print("🗺️  Türkiye il sınırları çiziliyor...")

        self.fig, self.ax = plt.subplots(figsize=(14, 10))
        self.ax.set_title(
            "🦠 Türkiye COVID-19 Pandemi Simülasyonu (AI + İl Bazlı)",
            fontsize=16, fontweight="bold", pad=15
        )

        try:
            with open(self.geojson_path, "r", encoding="utf-8") as f:
                self.geo = json.load(f)
        except FileNotFoundError:
            print(f"❌ GeoJSON dosyası bulunamadı: {self.geojson_path}")
            return

        for feature in self.geo["features"]:
            geom = shape(feature["geometry"])
            if geom.geom_type == "Polygon":
                x, y = geom.exterior.xy
                self.ax.plot(x, y, color="#444444", linewidth=0.8, alpha=0.6)
            elif geom.geom_type == "MultiPolygon":
                for poly in geom.geoms:
                    x, y = poly.exterior.xy
                    self.ax.plot(x, y, color="#444444", linewidth=0.8, alpha=0.6)

            self.saglik_merkezleri.append((geom.centroid.x, geom.centroid.y))

        if self.saglik_merkezleri:
            sc_x = [m[0] for m in self.saglik_merkezleri]
            sc_y = [m[1] for m in self.saglik_merkezleri]
            self.ax.scatter(sc_x, sc_y, color='#00FF00', s=120,
                            marker='^', label='Sağlık Merkezi',
                            edgecolors='white', linewidths=1.5, zorder=10)

        min_lon, max_lon, min_lat, max_lat = self.TURKIYE_SINIRLAR
        self.ax.set_xlim(min_lon - 0.5, max_lon + 0.5)
        self.ax.set_ylim(min_lat - 0.5, max_lat + 0.5)
        self.ax.set_aspect('equal')

        renk_haritasi = {
            "sağlıklı": "#1565C0",
            "hasta": "#F44336",
            "iyileşti": "#00E5FF",
            "vefat": "#000000",
        }

        saglik_pos = [[b.x, b.y] for b in self.populasyon if isinstance(b, SaglikCalisani)]
        if saglik_pos:
            sc_pos = np.array(saglik_pos)
            self.scatter_saglik = self.ax.scatter(
                sc_pos[:, 0], sc_pos[:, 1],
                c='#00FF00', s=100, marker='^',
                alpha=0.9, edgecolors='white', linewidth=1.5, zorder=5
            )

        normal_pos = []
        normal_colors = []
        normal_sizes = []
        for birey in self.populasyon:
            if not isinstance(birey, SaglikCalisani):
                normal_pos.append([birey.x, birey.y])
                normal_colors.append(renk_haritasi.get(birey.saglik_durumu, "#1565C0"))

                if birey.saglik_durumu == "hasta":
                    normal_sizes.append(50)
                elif birey.saglik_durumu == "vefat":
                    normal_sizes.append(30)
                else:
                    normal_sizes.append(25)

        if normal_pos:
            norm_pos = np.array(normal_pos)
            self.scatter = self.ax.scatter(
                norm_pos[:, 0], norm_pos[:, 1],
                c=normal_colors, s=normal_sizes,
                alpha=0.7, edgecolors='white', linewidth=0.3, zorder=3
            )

        self.stats_text = self.ax.text(
            0.02, 0.98, '', transform=self.ax.transAxes,
            fontsize=11, color='black', verticalalignment='top',
            bbox=dict(boxstyle='round,pad=1', facecolor='#1a237e', alpha=0.9, edgecolor='black')
        )

        self.ax.set_facecolor("white")
        self.fig.patch.set_facecolor('white')
        self._lejant_ekle()

        print("✅ Harita görselleştirmesi hazır!")

    def _lejant_ekle(self):
        """Lejant"""
        from matplotlib.patches import Patch
        from matplotlib.lines import Line2D

        legend_elements = [
            Line2D([0], [0], marker='^', color='w', markerfacecolor='#00FF00',
                   markersize=10, label='Sağlık Çalışanı', linestyle='None'),
            Patch(facecolor="#1565C0", label="Sağlıklı"),
            Patch(facecolor="#F44336", label="Hasta"),
            Patch(facecolor="#00E5FF", label="İyileşen"),
            Patch(facecolor="#000000", label="Vefat"),
        ]
        self.ax.legend(handles=legend_elements, loc="upper right",
                       framealpha=0.9, facecolor='#1a237e', edgecolor='black')

    def _simulasyon_adimi(self):
        """Her frame'de çalışan simülasyon"""
        self.gun += 0.1

        for birey in self.populasyon:
            if not birey.vefat:
                birey.hareket_et(sinirlar=self.TURKIYE_SINIRLAR)
                birey.durum_guncelle()

        self._bulasma_kontrolu()

    def _bulasma_kontrolu(self):
        """Bulaşma kontrolü"""
        hasta_bireyler = [b for b in self.populasyon
                          if b.hasta and not isinstance(b, SaglikCalisani)]
        saglikli_bireyler = [b for b in self.populasyon
                             if b.saglik_durumu == "sağlıklı"]

        for hasta in hasta_bireyler:
            for saglikli in saglikli_bireyler:
                mesafe = hasta.mesafe_hesapla(saglikli)

                if mesafe < 0.2:
                    bulasma_sansi = 0.05 * hasta.ai_risk_skoru
                    if random.random() < bulasma_sansi:
                        saglikli.hastalik_baslat()

    def _gorselleri_guncelle(self):
        """Görselleri güncelle"""
        normal_pos = []
        normal_colors = []
        normal_sizes = []
        saglik_pos = []

        renk_haritasi = {
            "sağlıklı": "#1565C0",
            "hasta": "#F44336",
            "iyileşti": "#00E5FF",
            "vefat": "#000000",
        }

        for birey in self.populasyon:
            if isinstance(birey, SaglikCalisani):
                saglik_pos.append([birey.x, birey.y])
            else:
                normal_pos.append([birey.x, birey.y])
                normal_colors.append(renk_haritasi.get(birey.saglik_durumu, "#1565C0"))

                if birey.saglik_durumu == "hasta":
                    normal_sizes.append(50)
                elif birey.saglik_durumu == "vefat":
                    normal_sizes.append(30)
                else:
                    normal_sizes.append(25)

        if normal_pos and hasattr(self, 'scatter') and self.scatter is not None:
            self.scatter.set_offsets(np.array(normal_pos))
            self.scatter.set_color(normal_colors)
            self.scatter.set_sizes(normal_sizes)

        if saglik_pos and hasattr(self, 'scatter_saglik') and self.scatter_saglik is not None:
            self.scatter_saglik.set_offsets(np.array(saglik_pos))

    def _istatistik_metni_guncelle(self, frame):
        """İstatistik kutusu"""
        saglikli = sum(1 for b in self.populasyon if b.saglik_durumu == "sağlıklı")
        hasta = sum(1 for b in self.populasyon if b.saglik_durumu == "hasta")
        iyilesen = sum(1 for b in self.populasyon if b.saglik_durumu == "iyileşti")
        olum = sum(1 for b in self.populasyon if b.saglik_durumu == "vefat")

        toplam = len(self.populasyon)
        text = (f"📅 Gün: {int(self.gun)}\n"
                f"👥 Toplam: {toplam}\n"
                f"━━━━━━━━━━━━━━\n"
                f"🔵 Sağlıklı: {saglikli} ({100 * saglikli / toplam:.1f}%)\n"
                f"🔴 Hasta: {hasta} ({100 * hasta / toplam:.1f}%)\n"
                f"🟢 İyileşen: {iyilesen} ({100 * iyilesen / toplam:.1f}%)\n"
                f"⚫ Vefat: {olum} ({100 * olum / toplam:.1f}%)")

        if hasattr(self, 'stats_text') and self.stats_text is not None:
            self.stats_text.set_text(text)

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
        """İlk enfeksiyonları başlat"""
        saglikli_bireyler = [b for b in self.populasyon
                             if b.saglik_durumu == "sağlıklı"
                             and not isinstance(b, SaglikCalisani)]

        if saglikli_bireyler:
            ilk_hastalar = random.sample(saglikli_bireyler,
                                         min(enfekte_sayisi, len(saglikli_bireyler)))
            for hasta in ilk_hastalar:
                hasta.hastalik_baslat()
            print(f"🦠 {len(ilk_hastalar)} kişi ile enfeksiyon başlatıldı.")


if __name__ == "__main__":
    sim = AIDestekliSimulasyonMotoru("../data/Mortality_CovidData.xlsx")
    if sim.hazirla(max_birey=500, saglik_calisani_orani=0.05):
        sim.akiskan_animasyon_baslat(sure=60, fps=20)