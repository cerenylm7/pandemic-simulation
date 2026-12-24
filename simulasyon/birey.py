#!/usr/bin/env python3

import random
import math


class Birey:


    def __init__(self, birey_id, yas, x, y, ai_risk_skoru=0.5):
        self.birey_id = birey_id
        self.yas = yas


        self.TURKIYE_SINIRLAR = {
            'min_lon': 25.7,
            'max_lon': 44.8,
            'min_lat': 35.8,
            'max_lat': 42.1
        }


        self.x = max(self.TURKIYE_SINIRLAR['min_lon'] + 0.1,
                     min(self.TURKIYE_SINIRLAR['max_lon'] - 0.1, x))
        self.y = max(self.TURKIYE_SINIRLAR['min_lat'] + 0.1,
                     min(self.TURKIYE_SINIRLAR['max_lat'] - 0.1, y))

        self.ai_risk_skoru = ai_risk_skoru


        self.saglik_durumu = "sağlıklı"
        self.hasta = False
        self.vefat = False
        self.iyilesen = False


        self.hastalik_gunleri = 0
        self.iyilesme_suresi = random.randint(10, 20)


        self.hiz = random.uniform(0.005, 0.01)
        self.yon = random.uniform(0, 2 * math.pi)
        self.guvenlik_marji = 0.8


        self.il_kodu = None
        self.il_adi = None

    def hareket_et(self, sinirlar=None):

        if self.vefat:
            return


        if sinirlar:
            minx, maxx, miny, maxy = sinirlar
        else:
            minx = self.TURKIYE_SINIRLAR['min_lon']
            maxx = self.TURKIYE_SINIRLAR['max_lon']
            miny = self.TURKIYE_SINIRLAR['min_lat']
            maxy = self.TURKIYE_SINIRLAR['max_lat']

        # 1: Dışarıdaysa içeri çek
        disarida = False
        if self.x < minx:
            self.x = minx + 0.2
            disarida = True
        elif self.x > maxx:
            self.x = maxx - 0.2
            disarida = True

        if self.y < miny:
            self.y = miny + 0.2
            disarida = True
        elif self.y > maxy:
            self.y = maxy - 0.2
            disarida = True

        if disarida:
            self.yon = random.uniform(0, 2 * math.pi)
            return

        #2: Sınıra yakınsa yön değiştir
        yakin_sinir = False

        if self.x < minx + self.guvenlik_marji:
            self.yon = random.uniform(-math.pi / 4, math.pi / 4)
            yakin_sinir = True
        elif self.x > maxx - self.guvenlik_marji:
            self.yon = random.uniform(3 * math.pi / 4, 5 * math.pi / 4)
            yakin_sinir = True

        if self.y < miny + self.guvenlik_marji:
            self.yon = random.uniform(math.pi / 4, 3 * math.pi / 4)
            yakin_sinir = True
        elif self.y > maxy - self.guvenlik_marji:
            self.yon = random.uniform(-3 * math.pi / 4, -math.pi / 4)
            yakin_sinir = True

        # Hareket hesapla
        if yakin_sinir:
            yeni_x = self.x + self.hiz * 0.5 * math.cos(self.yon)
            yeni_y = self.y + self.hiz * 0.5 * math.sin(self.yon)
        else:
            yeni_x = self.x + self.hiz * math.cos(self.yon)
            yeni_y = self.y + self.hiz * math.sin(self.yon)

        #3: Sınır dışındaysa yansıt
        if yeni_x < minx:
            yeni_x = minx + 0.05
            self.yon = math.pi - self.yon
        elif yeni_x > maxx:
            yeni_x = maxx - 0.05
            self.yon = math.pi - self.yon

        if yeni_y < miny:
            yeni_y = miny + 0.05
            self.yon = -self.yon
        elif yeni_y > maxy:
            yeni_y = maxy - 0.05
            self.yon = -self.yon

        #4: Son güvenlik
        self.x = max(minx + 0.01, min(maxx - 0.01, yeni_x))
        self.y = max(miny + 0.01, min(maxy - 0.01, yeni_y))

        #yön değişimi
        if not yakin_sinir and random.random() < 0.02:
            self.yon += random.uniform(-0.2, 0.2)

    def durum_guncelle(self):

        if self.vefat:
            return

        if self.hasta:
            self.hastalik_gunleri += 0.1

            if self.hastalik_gunleri >= self.iyilesme_suresi:
                olum_sansi = self.ai_risk_skoru * 0.15

                if random.random() < olum_sansi:
                    self.vefat = True
                    self.saglik_durumu = "vefat"
                    self.hasta = False
                else:
                    self.hasta = False
                    self.iyilesen = True
                    self.saglik_durumu = "iyileşti"

    def hastalik_baslat(self):

        if not self.vefat and not self.iyilesen:
            self.hasta = True
            self.saglik_durumu = "hasta"
            self.hastalik_gunleri = 0

    def mesafe_hesapla(self, diger_birey):

        dx = self.x - diger_birey.x
        dy = self.y - diger_birey.y
        return math.sqrt(dx * dx + dy * dy)


class SaglikCalisani(Birey):


    def __init__(self, birey_id, yas, x, y, ai_risk_skoru=0.5):
        super().__init__(birey_id, yas, x, y, ai_risk_skoru)
        self.saglik_calisani = True
        self.koruma_orani = 0.7
        self.tedavi_yarıcapı = 0.3
        self.tedavi_edilen_sayisi = 0

    def hareket_et(self, sinirlar=None):

        pass

    def hastalik_baslat(self):

        if random.random() > self.koruma_orani:
            super().hastalik_baslat()

    def tedavi_et(self, hasta_birey):

        mesafe = self.mesafe_hesapla(hasta_birey)

        if mesafe < self.tedavi_yarıcapı and hasta_birey.hasta:
            tedavi_sansi = 0.1
            if random.random() < tedavi_sansi:
                hasta_birey.iyilesme_suresi = max(1, hasta_birey.iyilesme_suresi - 3)
                self.tedavi_edilen_sayisi += 1
                return True
        return False


# ============================================================================
# ESKİ FONKSİYONLAR garanti olsun diye şimdilik silmedim sunumdan sonra sil.
# ============================================================================
def populasyon_olustur_covid_verisinden(covid_data, model=None, max_birey=None):

    print("⚠️  UYARI: Eski fonksiyon - Yeni sistem kullanın!")
    return []


def saglik_calisanlari_ekle(populasyon, oran=0.05):

    return populasyon