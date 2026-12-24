#!/usr/bin/env python3


import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import shap
import lime
import lime.lime_tabular
from pathlib import Path
import pickle
import warnings

warnings.filterwarnings('ignore')


class SHAPAciklayici:


    def __init__(self, model, feature_names, background_data=None):

        self.model = model
        self.feature_names = feature_names
        self.background_data = background_data
        self.explainer = None
        self.shap_values = None

        self._explainer_olustur()

    def _explainer_olustur(self):

        print("🔍 SHAP Explainer oluşturuluyor...")
        try:
            # TreeExplainer (CatBoost için en uygun)
            self.explainer = shap.TreeExplainer(self.model)
            print("   ✅ SHAP TreeExplainer başarıyla oluşturuldu")
        except Exception as e:
            print(f"   ⚠️  TreeExplainer hata: {e}")
            print("   ℹ️  KernelExplainer alternatifi kullanılacak...")
            try:
                if self.background_data is not None:
                    self.explainer = shap.KernelExplainer(
                        self.model.predict_proba,
                        shap.sample(self.background_data, min(100, len(self.background_data)))
                    )
                    print("   ✅ SHAP KernelExplainer başarıyla oluşturuldu")
            except Exception as e2:
                print(f"   ❌ Explainer oluşturulamadı: {e2}")

    def global_onem_analizi(self, X):

        print("\n📊 Global SHAP Analizi yapılıyor...")

        try:
            shap_values = self.explainer.shap_values(X)


            if isinstance(shap_values, list):
                shap_values = shap_values[1]

            self.shap_values = shap_values


            feature_importance = np.abs(shap_values).mean(axis=0)

            importance_df = pd.DataFrame({
                'feature': self.feature_names,
                'importance': feature_importance
            }).sort_values('importance', ascending=False)

            print("   ✅ Global SHAP analizi tamamlandı")
            return importance_df

        except Exception as e:
            print(f"   ❌ Global analiz hatası: {e}")
            return None

    def lokal_onem_analizi(self, X, instance_idx=0):

        print(f"\n🎯 Lokal SHAP Analizi (Birey #{instance_idx})...")

        try:
            if self.shap_values is None:
                shap_values = self.explainer.shap_values(X)
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
            else:
                shap_values = self.shap_values

            instance_shap = shap_values[instance_idx]


            pred = self.model.predict_proba(X[instance_idx:instance_idx + 1])[0, 1]


            top_indices = np.argsort(np.abs(instance_shap))[-10:][::-1]

            explain_df = pd.DataFrame({
                'feature': [self.feature_names[i] for i in top_indices],
                'shap_value': instance_shap[top_indices],
                'feature_value': X.iloc[instance_idx][top_indices].values
            })

            print(f"   ✅ Tahmin: {pred:.4f} (Risk)")
            print("   🎯 En önemli özellikler:")
            for idx, row in explain_df.head(5).iterrows():
                etki = "⬆️ Arttırıyor" if row['shap_value'] > 0 else "⬇️ Azaltıyor"
                print(f"      {row['feature']:30s}: {row['shap_value']:+.4f} {etki}")

            return explain_df, pred

        except Exception as e:
            print(f"   ❌ Lokal analiz hatası: {e}")
            return None, None

    def gorsel_force_plot(self, X, instance_idx=0, output_dir=None):

        try:
            if self.shap_values is None:
                shap_values = self.explainer.shap_values(X)
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
            else:
                shap_values = self.shap_values

            base_value = self.explainer.expected_value
            if isinstance(base_value, list):
                base_value = base_value[1]


            force_plot = shap.force_plot(
                base_value,
                shap_values[instance_idx],
                X.iloc[instance_idx],
                feature_names=self.feature_names,
                matplotlib=False  # HTML için False
            )


            if output_dir:
                html_path = Path(output_dir) / f'shap_force_{instance_idx}.html'
                shap.save_html(str(html_path), force_plot)
                print(f"   ✅ Force plot kaydedildi: {html_path}")
                return str(html_path)

            return None

        except Exception as e:
            print(f"   ❌ Force plot hatası: {e}")
            return None

    def gorsel_summary_plot(self, X, plot_type='bar', output_dir=None):

        try:
            if self.shap_values is None:
                shap_values = self.explainer.shap_values(X)
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
            else:
                shap_values = self.shap_values

            plt.figure(figsize=(12, 8))

            if plot_type == 'bar':
                shap.summary_plot(shap_values, X, feature_names=self.feature_names,
                                  plot_type="bar", show=False, max_display=15)
            else:
                shap.summary_plot(shap_values, X, feature_names=self.feature_names,
                                  show=False, max_display=15)

            plt.tight_layout()

            # Kaydet
            if output_dir:
                png_path = Path(output_dir) / f'shap_summary_{plot_type}.png'
                plt.savefig(str(png_path), dpi=300, bbox_inches='tight')
                print(f"   ✅ Summary plot kaydedildi: {png_path}")
                plt.close()
                return str(png_path)

            plt.close()
            return None

        except Exception as e:
            print(f"   ❌ Summary plot hatası: {e}")
            return None


class LIMEAciklayici:


    def __init__(self, model, feature_names, training_data, categorical_features=None):

        self.model = model
        self.feature_names = feature_names
        self.explainer = lime.lime_tabular.LimeTabularExplainer(
            training_data=training_data.values,
            feature_names=feature_names,
            verbose=True,
            mode='classification'
        )

    def lokal_aciklama(self, X, instance_idx=0, num_features=10):

        print(f"\n🍋 LIME Açıklaması (Birey #{instance_idx})...")

        try:
            instance = X.iloc[instance_idx].values


            pred = self.model.predict_proba([instance])[0]


            exp = self.explainer.explain_instance(
                instance,
                self.model.predict_proba,
                num_features=num_features,
                top_labels=1
            )

            print(f"   ✅ Tahmin (Ölüm olasılığı): {pred[1]:.4f}")
            print(f"   🍋 En etkili {num_features} özellik:")

            explanations = []
            for feature, weight in exp.as_list():
                print(f"      {feature:50s} → {weight:+.4f}")
                explanations.append({'feature': feature, 'weight': weight})

            return exp, explanations, pred[1]

        except Exception as e:
            print(f"   ❌ LIME açıklaması hatası: {e}")
            return None, None, None

    def gorsel_aciklama(self, X, instance_idx=0, num_features=10, output_dir=None):

        html_path = None
        png_path = None

        try:
            instance = X.iloc[instance_idx].values

            exp = self.explainer.explain_instance(
                instance,
                self.model.predict_proba,
                num_features=num_features,
                top_labels=1
            )

            if output_dir:
                # HTML kaydet
                try:
                    html = exp.as_html()
                    html_path = Path(output_dir) / f'lime_explanation_{instance_idx}.html'
                    with open(html_path, 'w', encoding='utf-8') as f:
                        f.write(html)
                    print(f"   ✅ LIME HTML kaydedildi: {html_path}")
                    html_path = str(html_path)
                except Exception as e:
                    print(f"   ❌ LIME HTML hatası: {e}")

                # PNG kaydet
                try:
                    exp_list = exp.as_list()

                    if not exp_list:
                        print(f"   ⚠️  LIME açıklama listesi boş!")
                        return html_path, None

                    features = [item[0] for item in exp_list]
                    weights = [item[1] for item in exp_list]

                    # Grafik oluştur
                    fig, ax = plt.subplots(figsize=(12, 6))

                    colors = ['green' if w > 0 else 'red' for w in weights]
                    ax.barh(range(len(features)), weights, color=colors, alpha=0.7)
                    ax.set_yticks(range(len(features)))
                    ax.set_yticklabels(features, fontsize=10)
                    ax.set_xlabel('LIME Weight', fontsize=12)
                    ax.set_title(f'LIME Açıklaması - Birey #{instance_idx}',
                                 fontsize=14, fontweight='bold')
                    ax.axvline(x=0, color='black', linestyle='--', linewidth=1)
                    ax.grid(True, alpha=0.3, axis='x')

                    plt.tight_layout()

                    png_path = Path(output_dir) / f'lime_explanation_{instance_idx}.png'
                    plt.savefig(str(png_path), dpi=150, bbox_inches='tight')
                    plt.close(fig)

                    print(f"   ✅ LIME PNG kaydedildi: {png_path}")
                    png_path = str(png_path)

                except Exception as e:
                    print(f"   ❌ LIME PNG hatası: {e}")
                    import traceback
                    traceback.print_exc()
                    if 'fig' in locals():
                        plt.close(fig)

            return html_path, png_path

        except Exception as e:
            print(f"   ❌ LIME görselleştirme ana hatası: {e}")
            import traceback
            traceback.print_exc()
            return html_path, png_path


class XAIYöneticisi:


    def __init__(self, model, feature_names, training_data):

        self.model = model
        self.feature_names = feature_names
        self.training_data = training_data
        self.cikti_klasoru = None

        self.shap_aciklayici = None
        self.lime_aciklayici = None

        self._initialize()

    def _initialize(self):

        print("\n" + "=" * 70)
        print("🔍 Açıklanabilir AI (XAI) Sistemi Başlatılıyor")
        print("=" * 70)


        try:
            self.shap_aciklayici = SHAPAciklayici(
                self.model,
                self.feature_names,
                self.training_data
            )
        except Exception as e:
            print(f"   ❌ SHAP başlatma hatası: {e}")


        try:
            self.lime_aciklayici = LIMEAciklayici(
                self.model,
                self.feature_names,
                self.training_data
            )
        except Exception as e:
            print(f"   ❌ LIME başlatma hatası: {e}")

        print("   ✅ XAI sistemi hazır!")

    def tam_analiz(self, X_test, instance_idx=0):

        print("\n" + "=" * 70)
        print(f"📊 Tam XAI Analizi (Birey #{instance_idx})")
        print("=" * 70)

        # SHAP
        if self.shap_aciklayici:
            explain_df, pred = self.shap_aciklayici.lokal_onem_analizi(X_test, instance_idx)

        # LIME
        if self.lime_aciklayici:
            exp, explanations, lime_pred = self.lime_aciklayici.lokal_aciklama(
                X_test, instance_idx, num_features=10
            )

        print("\n" + "=" * 70)

    def global_rapor(self, X_test):

        print("\n" + "=" * 70)
        print("📈 GLOBAL MODEL AÇIKLAMA RAPORU")
        print("=" * 70)

        if self.shap_aciklayici:
            importance_df = self.shap_aciklayici.global_onem_analizi(X_test)
            if importance_df is not None:
                print("\n🔍 SHAP Feature Importance (Top 10):")
                print(importance_df.head(10).to_string(index=False))

    def kaydet(self, klasor='xai_models'):

        Path(klasor).mkdir(exist_ok=True)

        if self.shap_aciklayici and self.shap_aciklayici.explainer:
            path = Path(klasor) / 'shap_explainer.pkl'
            with open(path, 'wb') as f:
                pickle.dump(self.shap_aciklayici.explainer, f)
            print(f"   ✅ SHAP explainer kaydedildi: {path}")



if __name__ == "__main__":
    print("🔍 Açıklanabilir AI (XAI) Modülü")
    print("SHAP ve LIME entegrasyonu ile model açıklaması")