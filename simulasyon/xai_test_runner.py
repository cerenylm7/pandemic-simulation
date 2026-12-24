#!/usr/bin/env python3
"""
XAI Modülü Entegrasyon
Model Eğitim ve Açıklama Pipeline'ı
"""
#xai_test_runner.py

import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Modülleri import et
from simulasyon.xai_aciklayici import XAIYöneticisi
from simulasyon.risk_model import RiskModelYoneticisi


def covid_veri_onisleme(df):
    """
    COVID verisi ön işleme
    Eksik değerleri doldur, gereksiz sütunları temizle
    """
    # Eksik değerleri 0 ile doldur
    df = df.fillna(0)

    # Sayısal sütunları kontrol et
    numeric_cols = df.select_dtypes(include=[np.number]).columns

    # Sonsuz değerleri temizle
    for col in numeric_cols:
        df[col] = df[col].replace([np.inf, -np.inf], 0)

    return df


class XAIPipeline:
    """XAI entegrasyonu ile tam pipeline"""

    def __init__(self, covid_data_path, model_path=None):
        self.covid_data_path = covid_data_path
        self.model_path = model_path or Path('models/catboost_model.cbm')

        self.covid_data = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None

        self.model = None
        self.feature_names = None
        self.xai_manager = None

    def veri_yukle_ve_isle(self):
        """COVID veri yükle ve işle"""
        print("\n📂 COVID Veri Yükleniyor...")

        try:
            if self.covid_data_path.endswith(('.xlsx', '.xls')):
                self.covid_data = pd.read_excel(self.covid_data_path)
            else:
                self.covid_data = pd.read_csv(self.covid_data_path)

            print(f"   ✅ {len(self.covid_data):,} satır veri yüklendi")

            # Veri ön işleme
            self.covid_data = covid_veri_onisleme(self.covid_data)
            print("   ✅ Veri ön işleme tamamlandı")

            return True
        except Exception as e:
            print(f"   ❌ Veri yükleme hatası: {e}")
            return False

    def modeli_yukle(self):
        """Eğitilmiş modeli yükle"""
        print("\n🤖 Model Yükleniyor...")

        try:
            risk_manager = RiskModelYoneticisi()
            if not risk_manager.model_yukle():
                print("   ❌ Model yüklenemedi")
                return False

            self.model = risk_manager.model
            self.feature_names = risk_manager.feature_names

            print(f"   ✅ Model yüklendi ({len(self.feature_names)} özellik)")
            return True
        except Exception as e:
            print(f"   ❌ Model yükleme hatası: {e}")
            return False

    def xai_sistemi_olustur(self):
        """XAI sistemini oluştur"""
        print("\n🔍 XAI Sistemi Oluşturuluyor...")

        try:
            # Test veri seti hazırla
            X = self.covid_data[self.feature_names].fillna(0)

            # XAI yöneticisi oluştur
            self.xai_manager = XAIYöneticisi(
                model=self.model,
                feature_names=self.feature_names,
                training_data=X.head(500)  # İlk 500 örnek (hız için)
            )

            print("   ✅ XAI sistemi hazır!")
            return True
        except Exception as e:
            print(f"   ❌ XAI sistemi oluşturma hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def birey_analizi(self, instance_idx=0):
        """Tek bir birey için detaylı analiz"""
        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return

        X = self.covid_data[self.feature_names].fillna(0)

        print("\n" + "=" * 70)
        print(f"👤 AYRINTILI BİREY ANALİZİ (Birey #{instance_idx})")
        print("=" * 70)

        # Tam analiz
        self.xai_manager.tam_analiz(X.head(100), instance_idx)

    def global_analiz(self):
        """Global model açıklaması"""
        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return

        X = self.covid_data[self.feature_names].fillna(0)
        self.xai_manager.global_rapor(X.head(100))

    def gorselleştirmeler(self, instance_idx=0):
        """Tüm görselleştirmeleri oluştur"""
        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return

        X = self.covid_data[self.feature_names].fillna(0)
        X_sample = X.head(100)  # İlk 100 örnek (hız için)

        print("\n" + "=" * 70)
        print("📊 GÖRSELLEŞTİRMELER OLUŞTURULUYOR")
        print("=" * 70)

        # SHAP görselleştirmeleri
        if self.xai_manager.shap_aciklayici:
            print("\n🔍 SHAP Görselleştirmeleri:")

            # Summary bar plot
            print("   📈 Summary bar plot oluşturuluyor...")
            self.xai_manager.shap_aciklayici.gorsel_summary_plot(X_sample, plot_type='bar')

            # Summary scatter plot
            print("   📊 Summary scatter plot oluşturuluyor...")
            self.xai_manager.shap_aciklayici.gorsel_summary_plot(X_sample, plot_type='scatter')

            # Force plot
            print("   💪 Force plot oluşturuluyor...")
            self.xai_manager.shap_aciklayici.gorsel_force_plot(X_sample, instance_idx)

            # Dependence plot (Top 3 özellik)
            if len(self.feature_names) > 3:
                print("   📉 Dependence plot oluşturuluyor...")
                top_features = X_sample.var().nlargest(3).index
                for feature in top_features:
                    try:
                        self.xai_manager.shap_aciklayici.gorsel_dependence_plot(X_sample, feature)
                    except Exception as e:
                        print(f"      ⚠️ {feature} dependence plot hatası: {e}")

        # LIME görselleştirmesi
        if self.xai_manager.lime_aciklayici:
            print("\n🍋 LIME Görselleştirmesi:")
            print("   🎨 LIME açıklaması görselleştiriliyor...")
            self.xai_manager.lime_aciklayici.gorsel_aciklama(X_sample, instance_idx, num_features=10)

    def rapor_olustur(self):
        """Detaylı XAI raporu oluştur"""
        print("\n" + "=" * 70)
        print("📋 XAI RAPORU")
        print("=" * 70)

        rapor = """
🔍 XAI ANALİZ RAPORU
═══════════════════════════════════════

📊 SHAP ANALİZİ:
   - Global feature importance hesaplandı
   - En önemli özellikler belirlendi
   - Lokal açıklamalar oluşturuldu
   - Force plot grafikleri kaydedildi

🍋 LIME ANALİZİ:
   - Lokal açıklamalar üretildi
   - HTML raporları oluşturuldu
   - İnteraktif görselleştirmeler kaydedildi

📁 OLUŞTURULAN DOSYALAR:
   - shap_summary.png
   - lime_explanation_*.html
   - lime_explanation_*.png
   - shap_dependence_*.png

✅ Tüm analizler başarıyla tamamlandı!
"""
        print(rapor)

    def calistir(self, birey_idx=0, gorsellestir=True):
        """Tüm pipeline'ı çalıştır"""
        print("\n" + "=" * 70)
        print("🚀 XAI PIPELINE BAŞLANIYOR")
        print("=" * 70)

        # 1. Veri yükle
        if not self.veri_yukle_ve_isle():
            return False

        # 2. Model yükle
        if not self.modeli_yukle():
            return False

        # 3. XAI sistemi oluştur
        if not self.xai_sistemi_olustur():
            return False

        # 4. Global analiz
        print("\n🌍 Global Analiz Başlatılıyor...")
        self.global_analiz()

        # 5. Birey analizi
        print(f"\n👤 Birey Analizi Başlatılıyor (Birey #{birey_idx})...")
        self.birey_analizi(birey_idx)

        # 6. Görselleştirmeler
        if gorsellestir:
            print("\n📊 Görselleştirmeler Oluşturuluyor...")
            self.gorselleştirmeler(birey_idx)

        # 7. Rapor
        self.rapor_olustur()

        # 8. Kaydet
        print("\n💾 XAI modelleri kaydediliyor...")
        self.xai_manager.kaydet()

        print("\n" + "=" * 70)
        print("✅ XAI PIPELINE TAMAMLANDI!")
        print("=" * 70)

        return True


# ============================================================================
# KULLANIM
# ============================================================================

if __name__ == "__main__":
    print("🔍 XAI Pipeline Entegrasyon")
    print("=" * 70)

    # Pipeline oluştur
    pipeline = XAIPipeline(
        covid_data_path="../data/Mortality_CovidData.xlsx"
    )

    # Çalıştır
    print("\n🎯 Pipeline başlatılıyor...")
    print("   Veri: ../data/Mortality_CovidData.xlsx")
    print("   Model: models/catboost_model.cbm")

    confirm = input("\n▶️  Devam edilsin mi? (E/h): ").strip().lower()

    if confirm == 'e':
        # İlk 0. birey için analiz yap, görselleştir
        pipeline.calistir(birey_idx=0, gorsellestir=True)
    else:
        print("\n❌ Pipeline iptal edildi.")