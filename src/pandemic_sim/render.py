"""Turn a simulation result into one self-contained, interactive HTML page."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import shapely

from .population import load_provinces
from .simulation import SimulationResult, State

# Okabe-Ito colours, readable with colour blindness: label, colour, marker size.
STYLE = {
    State.HEALTHY: ("Healthy", "#56B4E9", 4),
    State.SICK: ("Sick", "#D55E00", 5),
    State.RECOVERED: ("Recovered", "#009E73", 4),
    State.DEAD: ("Died", "#000000", 7),
}
LATITUDE_SCALE = 1.28  # 1 / cos(39 degrees): keeps the shape of Turkey right


def _borders() -> go.Scatter:
    """All province borders as one line, with gaps between the rings."""
    lines = []
    for ring in shapely.get_rings(shapely.get_parts(list(load_provinces().values()))):
        outline = shapely.get_coordinates(ring.simplify(0.005)).round(3)
        lines.append(np.vstack([outline, [np.nan, np.nan]]))
    xy = np.vstack(lines)
    return go.Scatter(
        x=xy[:, 0],
        y=xy[:, 1],
        mode="lines",
        line={"color": "#9AA0A6", "width": 0.8},
        hoverinfo="skip",
    )


def _agents(result: SimulationResult, index: int) -> list[go.Scatter]:
    # Plain SVG markers: WebGL ones are faster but do not work in every phone browser.
    traces = []
    for state, (_, color, size) in STYLE.items():
        points = result.positions[index][result.states[index] == state]
        traces.append(
            go.Scatter(
                x=points[:, 0],
                y=points[:, 1],
                mode="markers",
                hoverinfo="skip",
                marker={"color": color, "size": size, "opacity": 0.8},
            )
        )
    return traces


def _title(result: SimulationResult, index: int) -> dict:
    row = result.history.iloc[index]
    counts = "  ".join(
        f"<span style='color:{color}'>\u25cf</span> {label} {int(row[state.name.lower()]):,}"
        for state, (label, color, _) in STYLE.items()
    )
    return {"text": f"<b>Day {row['day']:g}</b><br><sup>{counts}</sup>", "x": 0.5}


def build_figure(result: SimulationResult) -> go.Figure:
    # The borders are drawn once. Frames only replace the four agent layers.
    frames = [
        go.Frame(
            data=_agents(result, i),
            traces=[1, 2, 3, 4],
            name=str(i),
            layout={"title": _title(result, i)},
        )
        for i in range(len(result.history))
    ]
    instant = {"mode": "immediate", "transition": {"duration": 0}}
    play = {"frame": {"duration": 150, "redraw": True}, "fromcurrent": True, **instant}
    jump = {"frame": {"duration": 0, "redraw": True}, **instant}
    buttons = [
        {"label": "Play", "method": "animate", "args": [None, play]},
        {"label": "Pause", "method": "animate", "args": [[None], jump]},
    ]
    slider_steps = [
        {"label": f"{day:g}", "method": "animate", "args": [[str(i)], jump]}
        for i, day in enumerate(result.history["day"])
    ]
    figure = go.Figure(data=[_borders(), *_agents(result, 0)], frames=frames)
    figure.update_layout(
        title=_title(result, 0),
        margin={"l": 10, "r": 10, "t": 80, "b": 10},
        plot_bgcolor="white",
        showlegend=False,
        xaxis={"visible": False, "range": [25.5, 45], "fixedrange": True},
        yaxis={
            "visible": False,
            "range": [35.6, 42.3],
            "scaleanchor": "x",
            "scaleratio": LATITUDE_SCALE,
            "fixedrange": True,
        },
        updatemenus=[
            {
                "type": "buttons",
                "direction": "left",
                "showactive": False,
                "x": 0,
                "y": 0,
                "xanchor": "left",
                "yanchor": "top",
                "pad": {"t": 65},
                "buttons": buttons,
            }
        ],
        sliders=[
            {
                "active": 0,
                "x": 0,
                "len": 1,
                "pad": {"t": 5},
                "currentvalue": {"visible": False},
                "steps": slider_steps,
            }
        ],
    )
    return figure


def write_html(result: SimulationResult, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    build_figure(result).write_html(path, config={"responsive": True, "displayModeBar": False})
    return path
