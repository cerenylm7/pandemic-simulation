"""HTTP API used by the Flutter app.

Long calls answer when the work is done, so the client never has to guess how long to wait.
"""

from __future__ import annotations

import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import MODEL_FILE, OUTPUT_DIR, PATIENT_DATA, PROVINCE_MAP, SimulationConfig
from .data import TARGET, build_features, load_patients
from .explain import Explainer
from .render import write_html
from .risk_model import load_model, predict_risk
from .simulation import Simulation

SIMULATION_PAGE = "simulation.html"


def create_app(patients: pd.DataFrame | None = None, output_dir: Path = OUTPUT_DIR) -> FastAPI:
    output_dir.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.patients = load_patients() if patients is None else patients
        app.state.features = build_features(app.state.patients)
        app.state.model = load_model()
        app.state.explainer = None  # built on first use: it takes a few seconds
        # One heavy job at a time: they share output files, and matplotlib is not thread-safe.
        app.state.lock = threading.Lock()
        yield

    app = FastAPI(
        title="Pandemic simulation API",
        version=__version__,
        description="Educational project. Not for medical decisions.",
        lifespan=lifespan,
    )
    # Lets a Flutter web build on this computer call the API during development.
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_methods=["GET", "POST"],
    )
    app.mount("/static", StaticFiles(directory=output_dir), name="static")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__}

    @app.get("/files")
    def files() -> dict:
        found = {
            "patient_data": patients is not None or PATIENT_DATA.exists(),
            "risk_model": MODEL_FILE.exists(),
            "province_map": PROVINCE_MAP.exists(),
        }
        return {"ok": all(found.values()), "files": found}

    @app.get("/analyze")
    def analyze(request: Request) -> dict:
        data = request.app.state.patients
        return {
            "total_rows": len(data),
            "total_cols": len(data.columns),
            "model_features": request.app.state.features.shape[1],
            "death_rate": float(data[TARGET].mean()),
        }

    @app.post("/run_simulation")
    def run_simulation(request: Request, seed: Annotated[int, Query(ge=0)] = 42) -> dict:
        state = request.app.state
        with state.lock:
            risks = predict_risk(state.model, state.features)
            result = Simulation(risks, SimulationConfig(seed=seed)).run()
            write_html(result, output_dir / SIMULATION_PAGE)
        return {"summary": result.summary, "url": "/simulation/html"}

    @app.get("/simulation/html")
    def simulation_html() -> FileResponse:
        page = output_dir / SIMULATION_PAGE
        if not page.exists():
            raise HTTPException(404, "No simulation has been run yet")
        return FileResponse(page, media_type="text/html")

    @app.post("/run_xai")
    def run_xai(request: Request, patient_index: Annotated[int, Query(ge=0)]) -> dict:
        state = request.app.state
        if patient_index >= len(state.features):
            raise HTTPException(404, f"patient_index must be below {len(state.features)}")
        with state.lock:
            if state.explainer is None:
                state.explainer = Explainer(state.model, state.features)
                state.global_files = state.explainer.write_global_plots(output_dir)
            created = state.global_files | state.explainer.write_patient(patient_index, output_dir)
        return {
            "patient_index": patient_index,
            "risk": round(state.explainer.risk(patient_index), 4),
            "top_factors": state.explainer.top_factors(patient_index),
            "files": {key: f"/static/{name}" for key, name in created.items()},
        }

    return app
