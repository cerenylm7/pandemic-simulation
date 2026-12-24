# roc_curve_olustur.py
import pandas as pd
import numpy as np
from catboost import CatBoost
from sklearn.metrics import roc_curve, auc, confusion_matrix, classification_report, accuracy_score, precision_score, \
    recall_score, f1_score
import matplotlib.pyplot as plt
import matplotlib

matplotlib.use('Agg')  # Headless mode


# ========================================================================
# VERİ ÖN İŞLEME FONKSİYONU (EKLE!)
# ========================================================================
def covid_veri_onisleme(df):
    """
    COVID verisi ön işleme
    Eksik değerleri doldur, kategorik string'leri numerik'e çevir
    """
    # Kopyasını al
    df = df.copy()

    # ">80" gibi string değerleri temizle
    for col in df.columns:
        if df[col].dtype == 'object':  # String sütun
            # ">" ve "<" işaretlerini kaldır
            df[col] = df[col].astype(str).str.replace('>', '', regex=False)
            df[col] = df[col].astype(str).str.replace('<', '', regex=False)

            # Numeric'e çevir
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Eksik değerleri 0 ile doldur
    df = df.fillna(0)

    # Sonsuz değerleri temizle
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        df[col] = df[col].replace([np.inf, -np.inf], 0)

    return df


# ========================================================================
# ANA KOD
# ========================================================================

# Veri yükle
print("📂 Veri yükleniyor...")
df = pd.read_excel('data/Mortality_CovidData.xlsx')

print(f"   ✔ Toplam kayıt: {len(df):,}")
print(f"   ✔ Sütun sayısı: {len(df.columns)}")

# VERİ ÖN İŞLEME UYGULA (ÖNEMLİ!)
print("\n🔧 Veri ön işleme uygulanıyor...")
df = covid_veri_onisleme(df)
print("   ✔ Veri temizlendi")

# Hedef değişken
y = df['Death'].values

# Özellikler (Death hariç)
feature_cols = [col for col in df.columns if col != 'Death']
X = df[feature_cols]

print(f"   ✔ Özellik sayısı: {len(feature_cols)}")

# Model yükle
print("\n🤖 Model yükleniyor...")
model = CatBoost()
model.load_model('models/catboost_model.cbm')
print("   ✔ Model yüklendi")

# Tahmin yap (olasılıklar)
print("\n🔮 Tahminler yapılıyor...")
y_pred_proba = model.predict(X, prediction_type='Probability')[:, 1]  # Vefat olasılığı
y_pred = (y_pred_proba > 0.5).astype(int)  # Binary tahmin
print("   ✔ Tahminler tamamlandı")

# ROC Curve hesapla
print("\n📊 ROC Curve hesaplanıyor...")
fpr, tpr, thresholds = roc_curve(y, y_pred_proba)
roc_auc = auc(fpr, tpr)

# ROC Curve çiz
plt.figure(figsize=(10, 8))
plt.plot(fpr, tpr, color='darkorange', lw=2,
         label=f'ROC Curve (AUC = {roc_auc:.3f})')
plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--',
         label='Random Classifier (AUC = 0.500)')
plt.xlim([0.0, 1.0])
plt.ylim([0.0, 1.05])
plt.xlabel('False Positive Rate (1 - Specificity)', fontsize=14)
plt.ylabel('True Positive Rate (Sensitivity)', fontsize=14)
plt.title('ROC Curve - CatBoost Model Performance', fontsize=16, fontweight='bold')
plt.legend(loc="lower right", fontsize=12)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('roc_curve.png', dpi=300, bbox_inches='tight')
print(f"✅ ROC Curve kaydedildi: roc_curve.png (AUC = {roc_auc:.3f})")

# Confusion Matrix
cm = confusion_matrix(y, y_pred)
print("\n📊 Confusion Matrix:")
print(cm)

# Classification Report
print("\n📋 Classification Report:")
print(classification_report(y, y_pred, target_names=['Survived', 'Died']))

# Ek Metrikler
accuracy = accuracy_score(y, y_pred)
precision = precision_score(y, y_pred)
recall = recall_score(y, y_pred)
f1 = f1_score(y, y_pred)

print("\n📈 Performans Metrikleri:")
print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print(f"  AUC:       {roc_auc:.4f}")

# Confusion Matrix Görselleştirme
plt.figure(figsize=(8, 6))
plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
plt.title('Confusion Matrix', fontsize=16, fontweight='bold')
plt.colorbar()
tick_marks = np.arange(2)
plt.xticks(tick_marks, ['Survived (0)', 'Died (1)'])
plt.yticks(tick_marks, ['Survived (0)', 'Died (1)'])

# Confusion matrix değerlerini yaz
thresh = cm.max() / 2.
for i in range(cm.shape[0]):
    for j in range(cm.shape[1]):
        plt.text(j, i, format(cm[i, j], 'd'),
                 ha="center", va="center",
                 color="white" if cm[i, j] > thresh else "black",
                 fontsize=20, fontweight='bold')

plt.ylabel('True Label', fontsize=14)
plt.xlabel('Predicted Label', fontsize=14)
plt.tight_layout()
plt.savefig('confusion_matrix.png', dpi=300, bbox_inches='tight')
print("✅ Confusion Matrix kaydedildi: confusion_matrix.png")

print("\n" + "=" * 60)
print("🎉 TÜM GRAFİKLER BAŞARIYLA OLUŞTURULDU!")
print("=" * 60)