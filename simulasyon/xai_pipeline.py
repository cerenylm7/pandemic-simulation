#!/usr/bin/env python3
"""
XAI Pipeline - SHAP + LIME Analizi
DataFrame ve Model ile direkt çalışır
"""
#xai_pipeline.py
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

# XAI modüllerini import et
from simulasyon.xai_aciklayici import XAIYöneticisi


class XAIPipeline:


    def __init__(self, model, data):

        self.model = model


        from simulasyon.veri_isleme import covid_veri_onisleme
        self.data = covid_veri_onisleme(data)

        self.feature_names = None
        self.xai_manager = None


        if hasattr(model, 'feature_names_'):
            self.feature_names = model.feature_names_
        else:

            self.feature_names = [col for col in self.data.columns if col != 'Death']

        print(f"✅ XAIPipeline oluşturuldu ({len(self.feature_names)} özellik)")

    def xai_sistemi_olustur(self):

        print("\n🔍 XAI Sistemi Oluşturuluyor...")

        try:

            X = self.data[self.feature_names].fillna(0)


            self.xai_manager = XAIYöneticisi(
                model=self.model,
                feature_names=self.feature_names,
                training_data=X.head(500)
            )

            print("   ✅ XAI sistemi hazır!")
            return True

        except Exception as e:
            print(f"   ❌ XAI sistemi oluşturma hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def birey_analizi(self, instance_idx=0):

        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return False

        try:
            X = self.data[self.feature_names].fillna(0)

            print("\n" + "=" * 70)
            print(f"👤 AYRINTILI BİREY ANALİZİ (Birey #{instance_idx})")
            print("=" * 70)

            self.xai_manager.tam_analiz(X, instance_idx)
            return True

        except Exception as e:
            print(f"❌ Birey analizi hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def global_analiz(self):

        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return False

        try:
            X = self.data[self.feature_names].fillna(0)
            self.xai_manager.global_rapor(X)
            return True

        except Exception as e:
            print(f"❌ Global analiz hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def gorselleştirmeler(self, instance_idx=0, output_dir=None):

        if not self.xai_manager:
            print("❌ XAI sistemi hazır değil!")
            return False

        try:
            X = self.data[self.feature_names].fillna(0)

            print("\n" + "=" * 70)
            print("📊 GÖRSELLEŞTİRMELER OLUŞTURULUYOR")
            print("=" * 70)

            if self.xai_manager.shap_aciklayici:
                print("\n🔍 SHAP Görselleştirmeleri:")
                self.xai_manager.shap_aciklayici.gorsel_summary_plot(X, plot_type='bar', output_dir=output_dir)
                self.xai_manager.shap_aciklayici.gorsel_summary_plot(X, plot_type='dot', output_dir=output_dir)
                self.xai_manager.shap_aciklayici.gorsel_force_plot(X, instance_idx, output_dir=output_dir)

            if self.xai_manager.lime_aciklayici:
                print("\n🍋 LIME Görselleştirmesi:")
                self.xai_manager.lime_aciklayici.gorsel_aciklama(X, instance_idx, output_dir=output_dir)

            return True

        except Exception as e:
            print(f"❌ Görselleştirme hatası: {e}")
            import traceback
            traceback.print_exc()
            return False

    def run_full_analysis(self, sample_idx=0, output_dir=None):

        print("\n" + "=" * 70)
        print("🚀 XAI TAM ANALİZ BAŞLANIYOR")
        print("=" * 70)


        if not self.xai_sistemi_olustur():
            return False


        print("\n📊 Global Analiz...")
        self.global_analiz()


        print(f"\n👤 Birey #{sample_idx} Analizi...")
        self.birey_analizi(sample_idx)


        print("\n🎨 Görselleştirmeler...")
        self.gorselleştirmeler(sample_idx, output_dir)


        if output_dir and self.xai_manager:
            print(f"\n💾 Çıktılar kaydediliyor: {output_dir}")
            self.xai_manager.cikti_klasoru = output_dir
            self.xai_manager.kaydet()

        print("\n" + "=" * 70)
        print("✅ XAI TAM ANALİZ TAMAMLANDI!")
        print("=" * 70)

        return True



if __name__ == "__main__":
    print("🔍 XAI Pipeline Test")
    print("=" * 70)


    data = pd.read_excel("data/Covid.xlsx")


    from simulasyon.risk_model import RiskModelYoneticisi

    risk_manager = RiskModelYoneticisi()
    risk_manager.model_yukle()


    xai = XAIPipeline(model=risk_manager.model, data=data)
    xai.run_full_analysis(sample_idx=0, output_dir="xai_outputs")