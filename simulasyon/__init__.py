#!/usr/bin/env python3
"""
Simülasyon Paketi - COVID-19 Pandemi Simülasyonu
XAI (Açıklanabilir AI) Entegrasyon ile
"""

# Temel sınıflar
from .birey import Birey, SaglikCalisani

# AI modeli
from .risk_model import SimulasyonRiskHesaplayici, RiskModelYoneticisi

# Popülasyon dağıtıcı
from .populasyon_dagitici import PopulasyonDagitici

# XAI - Açıklanabilir AI
from .xai_aciklayici import (
    SHAPAciklayici,
    LIMEAciklayici,
    XAIYöneticisi
)

__version__ = '2.0.0-XAI'

__all__ = [
    # Temel
    'Birey',
    'SaglikCalisani',

    # AI Risk Modeli
    'SimulasyonRiskHesaplayici',
    'RiskModelYoneticisi',

    # Popülasyon
    'PopulasyonDagitici',

    # XAI
    'SHAPAciklayici',
    'LIMEAciklayici',
    'XAIYöneticisi',
]

print("✅ Simülasyon Paketi v2.0.0 (XAI ile) yüklendi")