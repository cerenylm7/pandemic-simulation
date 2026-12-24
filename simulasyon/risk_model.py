#!/usr/bin/env python3


import pickle
import pandas as pd
import numpy as np
import os
from pathlib import Path
from catboost import CatBoostClassifier

try:
    from simulasyon.veri_isleme import covid_veri_onisleme
except ImportError:
    try:
        from veri_isleme import covid_veri_onisleme
    except ImportError:

        import sys
        import os
        sys.path.insert(0, os.path.dirname(__file__))
        from veri_isleme import covid_veri_onisleme



# ----------------------------------------------------------------------
# Ana model clss
# ----------------------------------------------------------------------

class RiskModelYoneticisi:


    def __init__(self, model_klasoru=None):
        # Proje kökünden models/ klasörüne erişim
        if model_klasoru is None:
            proje_koku = Path(__file__).parent.parent
            self.model_klasoru = proje_koku / "models"
        else:
            self.model_klasoru = Path(model_klasoru)

        self.model = None
        self.feature_names = None
        self.model_yuklendi = False

    def model_yukle(self, model_dosyasi=None, feature_dosyasi=None):

        print("\n📂 Model yükleniyor...")

        try:
            if model_dosyasi is None:
                model_dosyasi = self.model_klasoru / 'catboost_model.cbm'
            else:
                model_dosyasi = Path(model_dosyasi)

            if feature_dosyasi is None:
                feature_dosyasi = self.model_klasoru / 'feature_names.pkl'
            else:
                feature_dosyasi = Path(feature_dosyasi)


            if not model_dosyasi.exists():
                print(f"❌ Model dosyası bulunamadı: {model_dosyasi}")
                print("💡 Önce 'python model_egitim.py' çalıştırın!")
                return False


            self.model = CatBoostClassifier()
            self.model.load_model(str(model_dosyasi))
            print(f"✅ Model yüklendi: {model_dosyasi}")


            if feature_dosyasi.exists():
                with open(feature_dosyasi, 'rb') as f:
                    self.feature_names = pickle.load(f)
                print(f"✅ Feature names yüklendi: {len(self.feature_names)} özellik")
            else:
                print("⚠️ Feature names dosyası bulunamadı.")
                self.feature_names = None

            self.model_yuklendi = True
            return True

        except Exception as e:
            print(f"❌ Model yükleme hatası: {e}")
            import traceback
            traceback.print_exc()
            return False



    def risk_hesapla_tekil(self, ozellikler):

        if not self.model_yuklendi:
            raise RuntimeError("❌ Model yüklenmemiş!")

        try:
            input_data = pd.DataFrame([ozellikler])
            input_data = covid_veri_onisleme(input_data)  # 👈 Ortak ön işleme
            if self.feature_names is not None:
                for f in self.feature_names:
                    if f not in input_data.columns:
                        input_data[f] = 0
                input_data = input_data[self.feature_names]

            risk_skoru = self.model.predict_proba(input_data)[0, 1]
            return float(risk_skoru)

        except Exception as e:
            raise RuntimeError(f"❌ Risk hesaplama hatası: {e}")



    def risk_hesapla_toplu(self, ozellikler_listesi):

        if not self.model_yuklendi:
            raise RuntimeError("❌ Model yüklenmemiş!")

        try:
            input_data = pd.DataFrame(ozellikler_listesi)
            input_data = covid_veri_onisleme(input_data)  # 👈 Ortak ön işleme

            if self.feature_names is not None:
                for f in self.feature_names:
                    if f not in input_data.columns:
                        input_data[f] = 0
                input_data = input_data[self.feature_names]

            return self.model.predict_proba(input_data)[:, 1]

        except Exception as e:
            raise RuntimeError(f"❌ Toplu risk hesaplama hatası: {e}")



    def risk_kategorisi_belirle(self, risk_skoru):
        """Risk skoruna göre kategori belirle"""
        if risk_skoru < 0.2:
            return "Düşük Risk"
        elif risk_skoru < 0.5:
            return "Orta Risk"
        elif risk_skoru < 0.7:
            return "Yüksek Risk"
        else:
            return "Çok Yüksek Risk"



    def ozellik_onemlilik_al(self):

        if not self.model_yuklendi:
            raise RuntimeError("❌ Model yüklü değil!")
        if self.feature_names is None:
            return None

        importance = self.model.get_feature_importance()
        return pd.DataFrame({
            "feature": self.feature_names,
            "importance": importance
        }).sort_values("importance", ascending=False)



    def model_bilgileri_goster(self):

        print("\n" + "=" * 60)
        print("ℹ️  MODEL BİLGİLERİ")
        print("=" * 60)

        if not self.model_yuklendi:
            print("❌ Model yüklenmemiş!")
            return

        print("✅ Model durumu: Yüklendi ve hazır")
        if self.feature_names:
            print(f"📊 Özellik sayısı: {len(self.feature_names)}")

            importance_df = self.ozellik_onemlilik_al()
            if importance_df is not None:
                print("\n🎯 EN ÖNEMLİ 10 ÖZELLİK:")
                for idx, row in importance_df.head(10).iterrows():
                    print(f"   {row['feature']:30s}: {row['importance']:6.2f}")

        print("=" * 60)


# ----------------------------------------------------------------------
# Sim için risk hesaplama
# ----------------------------------------------------------------------

class SimulasyonRiskHesaplayici:


    def __init__(self):
        self.model_yoneticisi = RiskModelYoneticisi()
        self.model_hazir = False

    def hazirla(self):

        print("🚀 Simülasyon için risk modeli hazırlanıyor...")
        self.model_hazir = self.model_yoneticisi.model_yukle()

        if self.model_hazir:
            print("✅ Risk modeli hazır!")
            self.model_yoneticisi.model_bilgileri_goster()
        else:
            raise RuntimeError("❌ Model yüklenemedi!")

        return self.model_hazir

    def populasyon_risk_hesapla(self, populasyon_df):

        if not self.model_hazir:
            raise RuntimeError("❌ Model hazır değil!")
        ozellikler_listesi = populasyon_df.to_dict("records")
        return self.model_yoneticisi.risk_hesapla_toplu(ozellikler_listesi)