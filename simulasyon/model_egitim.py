#!/usr/bin/env python3

#model_egitim.py
import pandas as pd
import numpy as np
from catboost import CatBoostClassifier, Pool
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (roc_auc_score, accuracy_score, precision_score,
                             recall_score, f1_score, confusion_matrix,
                             classification_report, roc_curve)
import matplotlib.pyplot as plt
import seaborn as sns
import pickle
import os
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')


class CovidModelEgitici:


    def __init__(self, veri_dosyasi):
        self.veri_dosyasi = veri_dosyasi
        self.covid_data = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.model = None
        self.feature_names = None
        self.feature_importance = None

        # Model kaydetme klasörü
        self.model_klasoru = "models"
        if not os.path.exists(self.model_klasoru):
            os.makedirs(self.model_klasoru)
            print(f"✅ '{self.model_klasoru}' klasörü oluşturuldu")

    def veri_yukle(self):

        print("\n" + "=" * 60)
        print("📂 VERİ YÜKLEME")
        print("=" * 60)

        try:
            if self.veri_dosyasi.endswith('.xlsx') or self.veri_dosyasi.endswith('.xls'):
                self.covid_data = pd.read_excel(self.veri_dosyasi)
            else:
                self.covid_data = pd.read_csv(self.veri_dosyasi)

            print(f"✅ Veri başarıyla yüklendi!")
            print(f"   📊 Satır sayısı: {len(self.covid_data):,}")
            print(f"   📊 Sütun sayısı: {len(self.covid_data.columns)}")
            print(f"   📊 Bellek kullanımı: {self.covid_data.memory_usage(deep=True).sum() / 1024:.1f} KB")

            return True

        except Exception as e:
            print(f"❌ Veri yükleme hatası: {e}")
            return False

    def veri_onisleme(self):

        print("\n" + "=" * 60)
        print("🔧 VERİ ÖN İŞLEME")
        print("=" * 60)


        if 'Death' not in self.covid_data.columns:
            print("❌ 'Death' sütunu bulunamadı!")
            return False


        print(f"\n📋 Eksik değer analizi:")
        missing = self.covid_data.isnull().sum()
        missing_percent = (missing / len(self.covid_data)) * 100
        missing_info = pd.DataFrame({
            'Eksik_Sayı': missing[missing > 0],
            'Eksik_Yüzde': missing_percent[missing > 0]
        }).sort_values('Eksik_Yüzde', ascending=False)

        if len(missing_info) > 0:
            print(f"   ⚠️ {len(missing_info)} sütunda eksik değer var")
            print(missing_info.head(10))
        else:
            print("   ✅ Eksik değer yok!")


        print(f"\n🎯 Özellik seçimi yapılıyor...")

        # Demografik
        demographic_features = ['Age', 'Severity']

        # Komorbidite
        comorbidity_features = [
            'MI', 'PVD', 'CHF', 'CVD', 'DEMENT', 'COPD',
            'DM Complicated', 'DM Simple', 'Renal Disease'
        ]

        # Nöral
        neuro_features = ['All CNS', 'Pure CNS', 'Stroke', 'Seizure']

        # Lab değerleri (Y/N)
        lab_features = [
            'O2 Sat < 94', 'Temp > 38', 'MAP < 70', 'D-Dimer > 3',
            'PltsScore', 'INR > 1.2', 'BUN > 30', 'CrtnScore',
            'Sodium < 139 or > 154', 'Glucose <60 or > 500',
            'AST > 40', 'ALT > 40', 'WBC <1.8 or > 4.8',
            'Lymphocytes < 1', 'IL6 > 150', 'Ferritin > 300',
            'C-Reactive Prot > 10', 'Procalcitonin > 0.1', 'Troponin > 0.1'
        ]


        all_features = demographic_features + comorbidity_features + neuro_features + lab_features


        available_features = [f for f in all_features if f in self.covid_data.columns]

        print(f"   ✅ {len(available_features)} özellik seçildi:")
        print(f"      - Demografik: {len([f for f in demographic_features if f in available_features])}")
        print(f"      - Komorbidite: {len([f for f in comorbidity_features if f in available_features])}")
        print(f"      - Nörolojik: {len([f for f in neuro_features if f in available_features])}")
        print(f"      - Lab değerleri: {len([f for f in lab_features if f in available_features])}")


        if 'Age' in available_features:
            print(f"\n📊 Yaş verisi işleniyor...")
            processed_ages = []
            for age_val in self.covid_data['Age']:
                try:
                    if pd.isna(age_val):
                        processed_ages.append(65)
                    elif isinstance(age_val, str):
                        if '-' in age_val or '>' in age_val or '<' in age_val:

                            if '>80' in age_val:
                                processed_ages.append(85)
                            elif '>70' in age_val:
                                processed_ages.append(75)
                            elif '>60' in age_val:
                                processed_ages.append(65)
                            elif '0-60' in age_val or '<60' in age_val:
                                processed_ages.append(45)
                            else:
                                processed_ages.append(65)
                        else:
                            processed_ages.append(int(float(age_val)))
                    else:
                        processed_ages.append(int(float(age_val)))
                except:
                    processed_ages.append(65)

            self.covid_data['Age'] = processed_ages
            print(f"   ✅ Yaş verisi işlendi. Ortalama: {np.mean(processed_ages):.1f}")


        X = self.covid_data[available_features].copy()
        y = self.covid_data['Death'].copy()

        #  kan mesela 0 normal, doldur.
        X = X.fillna(0)


        for col in X.columns:
            if X[col].dtype == 'object':
                try:
                    X[col] = pd.to_numeric(X[col], errors='coerce').fillna(0)
                except:
                    X[col] = 0

        self.feature_names = available_features

        print(f"\n✅ Veri ön işleme tamamlandı!")
        print(f"   📊 Özellik sayısı: {X.shape[1]}")
        print(f"   📊 Örnek sayısı: {X.shape[0]:,}")
        print(f"   📊 Pozitif sınıf (Ölüm): {y.sum():,} (%{(y.sum() / len(y)) * 100:.2f})")
        print(f"   📊 Negatif sınıf (Hayatta): {(1 - y).sum():,} (%{((1 - y).sum() / len(y)) * 100:.2f})")

        return X, y

    def train_test_ayir(self, X, y, test_size=0.2, random_state=42):
        """Train-test ayrımı yap"""
        print(f"\n🔀 Train-Test ayrımı yapılıyor...")

        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )

        print(f"   ✅ Train set: {len(self.X_train):,} örnek")
        print(f"   ✅ Test set: {len(self.X_test):,} örnek")
        print(f"   📊 Train pozitif oran: %{(self.y_train.sum() / len(self.y_train)) * 100:.2f}")
        print(f"   📊 Test pozitif oran: %{(self.y_test.sum() / len(self.y_test)) * 100:.2f}")

        return True

    def model_egit(self, use_best_params=True):
        """CatBoost modelini eğit"""
        print("\n" + "=" * 60)
        print("🤖 CATBOOST MODEL EĞİTİMİ")
        print("=" * 60)

        if use_best_params:

            params = {
                'iterations': 1000,
                'learning_rate': 0.05,
                'depth': 6,
                'l2_leaf_reg': 3,
                'loss_function': 'Logloss',
                'eval_metric': 'AUC',
                'random_seed': 42,
                'verbose': 100,
                'early_stopping_rounds': 50,
                'task_type': 'CPU',
                'auto_class_weights': 'Balanced'
            }
            print("✅ En iyi hiperparametreler kullanılıyor")
        else:

            params = {
                'iterations': 500,
                'learning_rate': 0.1,
                'depth': 6,
                'loss_function': 'Logloss',
                'eval_metric': 'AUC',
                'random_seed': 42,
                'verbose': 100,
                'early_stopping_rounds': 50
            }
            print("ℹ️ Varsayılan parametreler kullanılıyor")

        print(f"\n📋 Model parametreleri:")
        for key, value in params.items():
            print(f"   {key}: {value}")


        self.model = CatBoostClassifier(**params)

        # Pool oluşturur neden catboost kullancak
        train_pool = Pool(self.X_train, self.y_train)
        test_pool = Pool(self.X_test, self.y_test)


        print(f"\n🚀 Model eğitimi başlıyor...")
        start_time = datetime.now()

        self.model.fit(
            train_pool,
            eval_set=test_pool,
            use_best_model=True,
            plot=False
        )

        end_time = datetime.now()
        training_time = (end_time - start_time).total_seconds()

        print(f"\n✅ Model eğitimi tamamlandı!")
        print(f"   ⏱️ Eğitim süresi: {training_time:.2f} saniye")
        print(f"   🎯 En iyi iterasyon: {self.model.best_iteration_}")
        print(f"   📊 En iyi skor: {self.model.best_score_['validation']['AUC']:.4f}")

        # Feature importance
        self.feature_importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)

        return True

    def model_degerlendir(self):

        print("\n" + "=" * 60)
        print("📊 MODEL DEĞERLENDİRME")
        print("=" * 60)


        y_pred = self.model.predict(self.X_test)
        y_pred_proba = self.model.predict_proba(self.X_test)[:, 1]


        auc = roc_auc_score(self.y_test, y_pred_proba)
        accuracy = accuracy_score(self.y_test, y_pred)
        precision = precision_score(self.y_test, y_pred, zero_division=0)
        recall = recall_score(self.y_test, y_pred, zero_division=0)
        f1 = f1_score(self.y_test, y_pred, zero_division=0)

        print(f"\n🎯 PERFORMANS METRİKLERİ:")
        print(f"   🏆 AUC Score: {auc:.4f}")
        print(f"   ✅ Accuracy: {accuracy:.4f}")
        print(f"   🎯 Precision: {precision:.4f}")
        print(f"   🔍 Recall: {recall:.4f}")
        print(f"   📊 F1 Score: {f1:.4f}")


        cm = confusion_matrix(self.y_test, y_pred)
        print(f"\n📋 Confusion Matrix:")
        print(f"   TN: {cm[0, 0]:4d}  |  FP: {cm[0, 1]:4d}")
        print(f"   FN: {cm[1, 0]:4d}  |  TP: {cm[1, 1]:4d}")


        print(f"\n📊 Detaylı Rapor:")
        print(classification_report(self.y_test, y_pred,
                                    target_names=['Hayatta', 'Vefat']))


        print(f"\n🔝 EN ÖNEMLİ 10 ÖZELLİK:")
        for idx, row in self.feature_importance.head(10).iterrows():
            print(f"   {row['feature']:30s}: {row['importance']:6.2f}")

        return {
            'auc': auc,
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'confusion_matrix': cm
        }

    def grafik_ciz(self):

        print(f"\n📈 Grafikler oluşturuluyor...")

        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('🤖 CatBoost Model Değerlendirme Grafikleri',
                     fontsize=16, fontweight='bold')

        # 1. ROC
        y_pred_proba = self.model.predict_proba(self.X_test)[:, 1]
        fpr, tpr, thresholds = roc_curve(self.y_test, y_pred_proba)
        auc = roc_auc_score(self.y_test, y_pred_proba)

        axes[0, 0].plot(fpr, tpr, 'b-', linewidth=2, label=f'ROC (AUC = {auc:.4f})')
        axes[0, 0].plot([0, 1], [0, 1], 'r--', linewidth=2, label='Random')
        axes[0, 0].set_xlabel('False Positive Rate')
        axes[0, 0].set_ylabel('True Positive Rate')
        axes[0, 0].set_title('📈 ROC Curve')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)

        # 2. Confusion Matrix
        y_pred = self.model.predict(self.X_test)
        cm = confusion_matrix(self.y_test, y_pred)
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=axes[0, 1],
                    xticklabels=['Hayatta', 'Vefat'],
                    yticklabels=['Hayatta', 'Vefat'])
        axes[0, 1].set_title('📋 Confusion Matrix')
        axes[0, 1].set_ylabel('Gerçek')
        axes[0, 1].set_xlabel('Tahmin')

        # 3. Feature Importance
        top_features = self.feature_importance.head(15)
        axes[1, 0].barh(range(len(top_features)), top_features['importance'],
                        color='teal', alpha=0.7)
        axes[1, 0].set_yticks(range(len(top_features)))
        axes[1, 0].set_yticklabels(top_features['feature'])
        axes[1, 0].set_xlabel('Importance')
        axes[1, 0].set_title('🎯 Feature Importance (Top 15)')
        axes[1, 0].grid(True, alpha=0.3, axis='x')

        # 4. Prediction Distribution
        axes[1, 1].hist(y_pred_proba[self.y_test == 0], bins=50, alpha=0.6,
                        label='Hayatta (Gerçek)', color='green')
        axes[1, 1].hist(y_pred_proba[self.y_test == 1], bins=50, alpha=0.6,
                        label='Vefat (Gerçek)', color='red')
        axes[1, 1].set_xlabel('Tahmin Olasılığı')
        axes[1, 1].set_ylabel('Frekans')
        axes[1, 1].set_title('📊 Risk Skoru Dağılımı')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)

        plt.tight_layout()


        grafik_dosyasi = os.path.join(self.model_klasoru, 'model_evaluation.png')
        plt.savefig(grafik_dosyasi, dpi=300, bbox_inches='tight')
        print(f"   ✅ Grafik kaydedildi: {grafik_dosyasi}")

        plt.show()

    def model_kaydet(self):
        """Modeli ve ilgili dosyaları kaydet"""
        print(f"\n💾 Model kaydediliyor...")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")


        model_file = os.path.join(self.model_klasoru, f'catboost_model_{timestamp}.cbm')
        self.model.save_model(model_file)
        print(f"   ✅ Model kaydedildi: {model_file}")


        feature_file = os.path.join(self.model_klasoru, f'feature_names_{timestamp}.pkl')
        with open(feature_file, 'wb') as f:
            pickle.dump(self.feature_names, f)
        print(f"   ✅ Feature names kaydedildi: {feature_file}")


        importance_file = os.path.join(self.model_klasoru, f'feature_importance_{timestamp}.csv')
        self.feature_importance.to_csv(importance_file, index=False)
        print(f"   ✅ Feature importance kaydedildi: {importance_file}")


        best_model_file = os.path.join(self.model_klasoru, 'catboost_model.cbm')
        self.model.save_model(best_model_file)

        best_feature_file = os.path.join(self.model_klasoru, 'feature_names.pkl')
        with open(best_feature_file, 'wb') as f:
            pickle.dump(self.feature_names, f)

        print(f"\n   🏆 En iyi model da kaydedildi:")
        print(f"      - {best_model_file}")
        print(f"      - {best_feature_file}")

        return {
            'model_file': model_file,
            'feature_file': feature_file,
            'importance_file': importance_file
        }

    def tam_pipeline_calistir(self):

        print("\n" + "=" * 60)
        print("🚀 COVID-19 MODEL EĞİTİM PİPELINE BAŞLIYOR")
        print("=" * 60)
        print(f"📅 Tarih: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


        if not self.veri_yukle():
            return False


        X, y = self.veri_onisleme()
        if X is None:
            return False


        self.train_test_ayir(X, y)


        self.model_egit(use_best_params=True)


        metrics = self.model_degerlendir()


        self.grafik_ciz()


        saved_files = self.model_kaydet()

        print("\n" + "=" * 60)
        print("✅ PIPELINE BAŞARIYLA TAMAMLANDI!")
        print("=" * 60)
        print(f"🏆 Final AUC Score: {metrics['auc']:.4f}")
        print(f"📊 Accuracy: {metrics['accuracy']:.4f}")
        print(f"📁 Model dosyaları: {self.model_klasoru}/")
        print("=" * 60)

        return True



if __name__ == "__main__":
    print("🤖 COVID-19 Model Eğitim Sistemi")
    print("=" * 60)


    veri_dosyasi = "data/Mortality_CovidData.xlsx"


    egitici = CovidModelEgitici(veri_dosyasi)


    egitici.tam_pipeline_calistir()

    print("\n✅ Model hazır! Şimdi simülasyonda kullanılabilir.")