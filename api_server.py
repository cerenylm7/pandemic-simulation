
import matplotlib
matplotlib.use('Agg')
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse  # ← YENİ EKLEME!
import threading
import os
import sys
import pandas as pd
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = BASE_DIR
sys.path.insert(0, BASE_DIR)


def check_files():

    data_file = os.path.join(BASE_DIR, "data", "Mortality_CovidData.xlsx")
    model_file = os.path.join(BASE_DIR, "models", "catboost_model.cbm")
    geojson_file = os.path.join(BASE_DIR, "data", "turkiye_provinces.geojson")

    required = [
        ("Veri seti", data_file),
        ("CatBoost modeli", model_file),
        ("GeoJSON harita", geojson_file),
    ]

    print("\n📋 Dosya Kontrolü:")
    all_ok = True
    for name, path in required:
        if os.path.exists(path):
            print(f"✅ {name}: {path}")
        else:
            print(f"❌ {name} EKSİK: {path}")
            all_ok = False

    return {"ok": all_ok}


def load_covid_data():

    print("\n📊 COVID-19 verisi yükleniyor...")
    try:
        data_file = os.path.join(BASE_DIR, "data", "Mortality_CovidData.xlsx")
        df = pd.read_excel(data_file)
        print(f"   ✔ Toplam kayıt: {len(df):,}")
        return df
    except Exception as e:
        print(f"❌ Veri yüklenemedi: {e}")
        return None


def load_ai_model():

    print("\n🤖 AI Modeli yükleniyor...")
    try:
        from simulasyon.risk_model import SimulasyonRiskHesaplayici
        model = SimulasyonRiskHesaplayici()
        if model.hazirla():
            print("   ✔ AI modeli hazır!")
            return model
        else:
            print("❌ Model hazırlanamadı")
            return None
    except Exception as e:
        print(f"❌ Model yükleme hatası: {e}")
        import traceback
        traceback.print_exc()
        return None


app = FastAPI(
    title="Pandemi API",
    version="0.1.0",
    description="Pandemi simülasyonu + XAI için API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


xai_output_path = os.path.join(BASE_DIR, "xai_outputs")
os.makedirs(xai_output_path, exist_ok=True)

print(f"📂 XAI Output Path: {xai_output_path}")
print(f"📂 Path exists: {os.path.exists(xai_output_path)}")


app.mount("/static", StaticFiles(directory=xai_output_path, html=True), name="static")


@app.get("/health")
async def health():

    return {"status": "ok", "version": "0.1.0"}


@app.get("/static-test")
async def static_test():

    files = []
    if os.path.exists(xai_output_path):
        files = os.listdir(xai_output_path)

    return {
        "path": xai_output_path,
        "exists": os.path.exists(xai_output_path),
        "files": files,
        "count": len(files)
    }


@app.get("/files")
async def files_status():


    result = check_files()
    return result


@app.get("/analyze")
async def analyze():

    df = load_covid_data()
    if df is None:
        return {"ok": False, "error": "Veri yüklenemedi."}

    rows = len(df)
    cols = len(df.columns)
    death_rate = float(df["Death"].mean()) if "Death" in df.columns else 0.0

    return {
        "ok": True,
        "total_rows": rows,
        "total_cols": cols,
        "death_rate": death_rate,
    }


def _run_simulation_background():

    try:
        print("\n" + "=" * 60)
        print("[SIM] Flutter'dan simülasyon talebi alındı")
        print("=" * 60)


        import matplotlib
        matplotlib.use('TkAgg')

        files_check = check_files()
        if not files_check["ok"]:
            print("[SIM] ❌ Dosya kontrolü başarısız")
            return

        df = load_covid_data()
        if df is None:
            print("[SIM] ❌ Veri yüklenemedi")
            return

        ai_model = load_ai_model()
        if ai_model is None:
            print("[SIM] ❌ AI modeli yüklenemedi")
            return

        print("[SIM] ✅ Tüm kontroller başarılı, simülasyon başlıyor...")

        temp_file = os.path.join(BASE_DIR, "temp_simulation.xlsx")
        df.to_excel(temp_file, index=False)
        print(f"[SIM] 📄 Geçici dosya: {temp_file}")

        from simulasyon.simulation import AIDestekliSimulasyonMotoru
        geojson_path = os.path.join(BASE_DIR, "data", "turkiye_provinces.geojson")
        sim = AIDestekliSimulasyonMotoru(temp_file, geojson_path=geojson_path)

        if sim.hazirla(max_birey=None, saglik_calisani_orani=0.05, ai_kullan=True):
            print("[SIM] 🎬 Animasyon başlatılıyor...")
            sim.akiskan_animasyon_baslat(sure=30, fps=10)
        else:
            print("[SIM] ❌ Simülasyon hazırlanamadı")

        if os.path.exists(temp_file):
            os.remove(temp_file)
            print(f"[SIM] 🧹 Geçici dosya silindi")

        print("[SIM] ✅ Simülasyon tamamlandı!")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"[SIM] ❌ HATA: {e}")
        import traceback
        traceback.print_exc()

@app.post("/run_simulation")
async def run_simulation():

    print("\n[API] /run_simulation endpoint çağrıldı")

    t = threading.Thread(target=_run_simulation_background, daemon=True)
    t.start()

    return {
        "started": True,
        "message": "Simülasyon arka planda başlatıldı. PC ekranından izleyebilirsiniz."
    }



def _run_xai_background(birey_idx: int):

    try:
        print(f"\n[XAI] ========================================")
        print(f"[XAI] Birey {birey_idx} için XAI analizi başlatılıyor...")
        print(f"[XAI] ========================================")

        covid_df = load_covid_data()
        model = load_ai_model()

        if covid_df is None or model is None:
            print("[XAI] ❌ Veri veya model yüklenemedi!")
            return

        from simulasyon.xai_pipeline import XAIPipeline

        print(f"[XAI] 🔬 XAI Pipeline oluşturuluyor...")
        xai = XAIPipeline(model=model.model_yoneticisi.model, data=covid_df)

        output_dir = Path(PROJECT_ROOT) / "xai_outputs"
        output_dir.mkdir(exist_ok=True)
        print(f"[XAI] 📂 Çıktı klasörü: {output_dir}")

        print(f"[XAI] 🚀 Tam analiz başlatılıyor...")
        success = xai.run_full_analysis(
            sample_idx=birey_idx,
            output_dir=str(output_dir)
        )

        if success:
            print(f"[XAI] ✅ Birey {birey_idx} analizi tamamlandı!")


            files = list(output_dir.glob("*"))
            print(f"[XAI] 📋 Oluşturulan dosyalar:")
            for f in files:
                print(f"    - {f.name}")
        else:
            print(f"[XAI] ❌ Analiz başarısız!")

        print(f"[XAI] ========================================\n")

    except Exception as e:
        print(f"[XAI] ❌ Hata: {e}")
        import traceback
        traceback.print_exc()


@app.post("/run_xai")
async def run_xai(birey_idx: int):

    print(f"\n[API] /run_xai endpoint çağrıldı (birey_idx={birey_idx})")

    files_ok = check_files()
    if not files_ok["ok"]:
        return {
            "started": False,
            "message": "Veri veya model dosyası eksik"
        }


    base_url = "http://172.20.10.2:8000/static"
    files = {
        "shap_summary_bar": f"{base_url}/shap_summary_bar.png",
        "shap_summary_dot": f"{base_url}/shap_summary_dot.png",
        "shap_force_html": f"{base_url}/shap_force_{birey_idx}.html",
        "lime_html": f"{base_url}/lime_explanation_{birey_idx}.html",
        "lime_png": f"{base_url}/lime_explanation_{birey_idx}.png"
    }


    thread = threading.Thread(
        target=_run_xai_background,
        args=(birey_idx,),
        daemon=True
    )
    thread.start()

    return {
        "started": True,
        "message": f"Birey {birey_idx} için XAI analizi başlatıldı. Dosyalar 5-10 saniye içinde hazır olacak.",
        "birey_idx": birey_idx,
        "files": files
    }



@app.get("/xai/files")
async def list_xai_files():

    output_dir = Path(PROJECT_ROOT) / "xai_outputs"

    if not output_dir.exists():
        return {"files": [], "message": "Henüz XAI analizi yapılmamış"}

    files = []
    base_url = "http://172.20.10.2:8000/static"
    for file_path in output_dir.iterdir():
        if file_path.is_file():
            files.append({
                "name": file_path.name,
                "url": f"{base_url}/{file_path.name}",
                "size": file_path.stat().st_size,
                "type": file_path.suffix[1:]
            })

    return {
        "files": files,
        "count": len(files),
        "directory": str(output_dir)
    }
@app.get("/simulasyon/html")
async def get_simulation_html():
    html_path = Path("xai_outputs/simulation.html")
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Simülasyon henüz oluşturulmadı")
    return FileResponse(html_path, media_type="text/html")

if __name__ == "__main__":
    import uvicorn

    print("🚀 Pandemi API Sunucusu - PROFESYONEL VERSİYON")
    print("=" * 60)
    print("📍 Local: http://127.0.0.1:8000")
    print("📍 Network (PC): http://172.20.10.2:8000")
    print("📍 Android (WiFi): http://172.20.10.2:8000")
    print("📖 API Docs: http://127.0.0.1:8000/docs")
    print("📂 Static Files: http://172.20.10.2:8000/static/")
    print("=" * 60)

    uvicorn.run(app, host="0.0.0.0", port=8000)