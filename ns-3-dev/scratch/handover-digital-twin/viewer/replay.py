"""Read and visualize recorded simulator output without modifying it."""

from math import cos, sin

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

NS = 1_000_000_000
BIN = 20_000_000
COLORS = {"LOS": "#007f75", "NLOS": "#af542e", "Bilinmiyor": "#929bab"}


def discover(root):
    """List completed runs that have the required playback files."""
    return sorted(p.parent for p in root.rglob("summary.csv")
                  if p.stat().st_size and all((p.parent / name).is_file() and
                             (p.parent / name).stat().st_size
                             for name in ("cells.csv", "grid.csv", "arguments.txt")))


def load(path):
    """Read required and optional CSVs for a completed run."""
    names = ("cells", "grid", "buildings", "los-state", "measurements", "dl-sinr",
             "prb-slots", "qos", "packet-rx", "handover-start", "handover-success")
    result = {}
    for name in names:
        file = path / f"{name}.csv"
        if file.is_file() and file.stat().st_size:
            result[name] = pd.read_csv(file)
    for name in names:
        result.setdefault(name, pd.DataFrame())
    result["positions"] = (result["grid"].drop_duplicates(["time_ns", "imsi"])
                           .sort_values(["time_ns", "imsi"]))
    return result


def prb_windows(slots):
    """Aggregate observed slot allocations in half-open 20 ms intervals."""
    if slots.empty:
        return pd.DataFrame(columns=["end_ns", "cell", "bwp", "usage_pct", "observed_slots"])
    view = slots.assign(end_ns=(slots["time_ns"] // BIN + 1) * BIN)
    view = view.groupby(["end_ns", "cell", "bwp"], as_index=False).agg(
        used=("used_prb_symbols", "sum"), available=("available_prb_symbols", "sum"),
        observed_slots=("slot", "count"))
    view["usage_pct"] = view["used"] * 100 / view["available"].where(view["available"] > 0)
    return view


def events_for(data):
    """Match each event to its most recent recorded UE position without interpolation."""
    parts = []
    for key, label, symbol, color in (
        ("handover-start", "HO başlangıcı", "x", "#db4e31"),
        ("handover-success", "HO tamamlanması", "diamond-open", "#294f9b"),
    ):
        event = data[key]
        if event.empty:
            continue
        cols = ["time_ns", "imsi", "x_m", "y_m"]
        pos = data["positions"][cols].rename(columns={"time_ns": "position_ns"})
        matched = pd.merge_asof(event.sort_values("time_ns"), pos.sort_values("position_ns"),
                                left_on="time_ns", right_on="position_ns", by="imsi")
        matched["label"] = label
        matched["symbol"] = symbol
        matched["color"] = color
        parts.append(matched)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def topology(data, user, load_bins, events):
    """Build a Plotly animation using only recorded position timestamps."""
    cells = data["cells"].set_index("cell")
    positions = data["positions"]
    times = positions["time_ns"].unique()
    stride = max(1, (len(times) + 199) // 200)
    selected = list(times[::stride])
    if selected[-1] != times[-1]:
        selected.append(times[-1])
    chosen = positions[positions["imsi"] == user]
    static = [go.Scatter(x=chosen["x_m"], y=chosen["y_m"], mode="lines",
                         line={"color": "#bf7953", "dash": "dot"}, name="Seçili UE · tam rota")]
    for box in data["buildings"].itertuples():
        static.append(go.Scatter(
            x=[box.xmin, box.xmax, box.xmax, box.xmin, box.xmin],
            y=[box.ymin, box.ymin, box.ymax, box.ymax, box.ymin], fill="toself",
            mode="lines", line={"color": "#666c76", "width": 1},
            fillcolor="rgba(105,112,123,0.18)", name="Bina", showlegend=False,
            hovertemplate=f"Bina yüksekliği: {box.zmin}–{box.zmax} m<extra></extra>"))
    bx, by = [], []
    for c in cells.itertuples():
        bx.extend([c.x_m, c.x_m + 18*cos(c.bearing_rad), None])
        by.extend([c.y_m, c.y_m + 18*sin(c.bearing_rad), None])
    static.append(go.Scatter(x=bx, y=by, mode="lines", name="Sektör yönü",
                             hoverinfo="skip", line={"color": "#243452", "width": 2}))

    los = data["los-state"]
    frames = []
    grouped = positions.groupby("time_ns")
    for t in selected:
        sample = grouped.get_group(t)
        recent = {} if los.empty else (
            los[los["time_ns"] <= t].sort_values("time_ns")
            .drop_duplicates(["imsi", "cell"], keep="last").set_index(["imsi", "cell"])
            ["condition"].to_dict())
        links = {label: ([], []) for label in COLORS}
        for row in sample.itertuples():
            if row.serving_cell not in cells.index:
                continue
            cell = cells.loc[row.serving_cell]
            label = recent.get((row.imsi, row.serving_cell), "Bilinmiyor")
            x, y = links.get(label, links["Bilinmiyor"])
            x.extend([row.x_m, cell.x_m, None])
            y.extend([row.y_m, cell.y_m, None])
        dynamic = [go.Scatter(x=x, y=y, mode="lines", name=label, hoverinfo="skip",
                              line={"color": COLORS[label], "width": 1})
                   for label, (x, y) in links.items()]

        # When the frame lies between bins, display the latest completed bin.
        end = (t // BIN) * BIN
        use = load_bins[(load_bins["end_ns"] == end) & (load_bins["bwp"] == 0)]
        levels = use.set_index("cell")["usage_pct"].reindex(cells.index)
        known = levels.notna()
        for mask, label in ((known, "gNB · PRB"), (~known, "gNB · PRB yok")):
            c = cells[mask]
            marker = {"symbol": "triangle-up", "size": 12, "color": "#929bab"}
            if label == "gNB · PRB":
                marker.update(color=levels[mask].tolist(), colorscale="Turbo", cmin=0, cmax=100,
                              showscale=True, colorbar={"title": "PRB %"})
            hover = []
            for row in c.itertuples():
                base = f"Hücre {row.Index} · saha {row.site} · sektör {row.sector}"
                value = levels.loc[row.Index]
                hover.append(base + (f"<br>PRB {value:.1f}%" if pd.notna(value) else "<br>PRB yok"))
            dynamic.append(go.Scatter(x=c["x_m"], y=c["y_m"], text=c.index.astype(str),
                                      textposition="top center", mode="markers+text",
                                      marker=marker, name=label, hovertext=hover,
                                      hovertemplate="%{hovertext}<extra></extra>"))
        dynamic.append(go.Scatter(
            x=sample["x_m"], y=sample["y_m"], mode="markers", name="UE",
            marker={"size": [11 if i == user else 6 for i in sample["imsi"]],
                    "color": ["#d67533" if i == user else "#263e5c" for i in sample["imsi"]]},
            customdata=sample[["imsi", "serving_cell"]],
            hovertemplate="IMSI %{customdata[0]} · hücre %{customdata[1]}<extra></extra>"))
        for label, symbol, color in (("HO başlangıcı", "x", "#db4e31"),
                                     ("HO tamamlanması", "diamond-open", "#294f9b")):
            history = events if events.empty else events[
                (events["label"] == label) & (events["time_ns"] <= t)].dropna(subset=["x_m"])
            hover = (["IMSI %s · olay %.3f s · konum %.3f s" %
                      (r.imsi, r.time_ns / NS, r.position_ns / NS)
                      for r in history.itertuples()] if not history.empty else [])
            dynamic.append(go.Scatter(x=history.get("x_m", []), y=history.get("y_m", []),
                                      mode="markers", name=label, hovertext=hover,
                                      hovertemplate="%{hovertext}<extra></extra>",
                                      marker={"symbol": symbol, "color": color, "size": 9}))
        frames.append(go.Frame(name=str(t), data=dynamic,
                               traces=list(range(len(static), len(static) + len(dynamic)))))
    fig = go.Figure(data=static + list(frames[0].data), frames=frames)
    opts = {"frame": {"duration": 120, "redraw": True}, "transition": {"duration": 0},
            "mode": "immediate"}
    fig.update_layout(
        height=670, margin={"l": 0, "r": 15, "t": 85, "b": 105},
        xaxis={"title": "Doğu / x (m)", "range": [min(positions.x_m.min(), cells.x_m.min())-28,
                                                  max(positions.x_m.max(), cells.x_m.max())+28]},
        yaxis={"title": "Kuzey / y (m)", "scaleanchor": "x",
               "range": [min(positions.y_m.min(), cells.y_m.min())-28,
                         max(positions.y_m.max(), cells.y_m.max())+28]},
        legend={"orientation": "h", "y": 1.08},
        updatemenus=[{"type": "buttons", "direction": "left", "x": 0, "y": -0.12, "buttons": [
            {"label": "Oynat", "method": "animate", "args": [None, dict(opts, fromcurrent=True)]},
            {"label": "Duraklat", "method": "animate",
             "args": [[None], {"mode": "immediate", "frame": {"duration": 0, "redraw": False},
                               "transition": {"duration": 0}}]}]}],
        sliders=[{"x": .22, "len": .76, "y": -0.105, "currentvalue": {"prefix": "Simülasyon · "},
                  "steps": [{"method": "animate", "label": f"{t / NS:.3f} s",
                             "args": [[str(t)], dict(opts, frame={"duration": 0, "redraw": True})]}
                            for t in selected]}])
    return fig, stride


def series(frame, value, title, group=None, time="time_ns", markers=False):
    """Make a time chart with only available observations."""
    view = frame.dropna(subset=[value]).sort_values(time).assign(s=lambda d: d[time] / NS)
    if group:
        view[group] = view[group].astype(str)
    return px.scatter(view, x="s", y=value, color=group,
                      labels={"s": "Simülasyon zamanı (s)", value: title}) if markers else px.line(
        view, x="s", y=value, color=group, markers=True,
        labels={"s": "Simülasyon zamanı (s)", value: title})
