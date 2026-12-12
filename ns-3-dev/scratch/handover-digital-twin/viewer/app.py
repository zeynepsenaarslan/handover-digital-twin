"""Streamlit entry point for recorded handover experiments."""

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from replay import BIN, NS, discover, events_for, load, prb_windows, series, topology

st.set_page_config(page_title="Handover kayıt oynatıcı", layout="wide")

ROOT = Path(os.environ.get("HDT_RESULTS_ROOT", Path(__file__).resolve().parents[1] / "results"))
runs = discover(ROOT)
st.title("Handover kayıt oynatıcı")
st.caption("Kayıtlı simülasyon verilerinin yeniden oynatılması. Görünümde eksik ölçümler doldurulmaz.")
if not runs:
    st.error(f"Tamamlanmış deney bulunamadı. Sonuç dizini: {ROOT}")
    st.stop()


@st.cache_data(max_entries=4, show_spinner="CSV kayıtları okunuyor")
def read_run(path, version):
    """Cache completed runs, keyed by file names, sizes and change times."""
    return load(path)


default = next((i for i, p in enumerate(runs)
                if p.parent.name == "pilot-prep.0RSRSf" and p.name == "combined-low-background"), 0)
run = st.sidebar.selectbox("Deney klasörü", runs, index=default,
                           format_func=lambda p: str(p.relative_to(ROOT)))
version = tuple((f.name, f.stat().st_size, f.stat().st_mtime_ns)
                for f in sorted(run.glob("*.csv")))
try:
    data = read_run(run, version)
except (OSError, ValueError, KeyError) as error:
    st.error(f"Deney kayıtları okunamadı. {error}")
    st.stop()

positions = data["positions"]
if positions.empty or data["cells"].empty:
    st.warning("Bu koşuda oynatılabilir konum veya hücre kaydı yok.")
    st.stop()
users = sorted(positions["imsi"].unique())
user = st.sidebar.selectbox("UE · IMSI", users, key=f"ue-{run}")
cell_ids = sorted(data["cells"]["cell"].unique())
cell = st.sidebar.selectbox("PRB grafiği · hücre", cell_ids, key=f"cell-{run}")
cols = st.columns(3)
cols[0].metric("Hücre", len(cell_ids))
cols[1].metric("Kayıtlı UE", len(users))
cols[2].metric("Son konum zamanı", f"{positions.time_ns.max() / NS:.3f} s")

prb = prb_windows(data["prb-slots"])
events = events_for(data)
map_tab, radio, load_tab, twin_tab = st.tabs(
    ["Ağ ve oynatma", "UE radyo kayıtları", "Hücre yükü ve QoS", "Dijital ikiz"])
with map_tab:
    fig, stride = topology(data, user, prb, events)
    st.plotly_chart(fig, width="stretch")
    st.caption("Bağlantı çizgilerinde gri, LOS/NLOS kaydının bulunmadığını gösterir. "
               "Hücre renkleri BWP 0 için son tamamlanan 20 ms PRB penceresidir. "
               "Handover işareti olaydan önceki son kayıtlı UE konumundadır.")
    if stride > 1:
        st.caption(f"Oynatıcı her {stride}. konum zamanını ve son zamanı gösterir. "
                   "Grafiklerde tüm ölçüm olayları kullanılabilir.")
    if data["buildings"].empty:
        st.info("Bu koşuda bina geometrisi kaydedilmemiş.")
    if not events.empty:
        fields = ["time_ns", "label", "cell", "source_cell", "target_cell", "position_ns"]
        st.dataframe(events[events["imsi"] == user].reindex(columns=fields), width="stretch",
                     hide_index=True)

with radio:
    raw = data["measurements"]
    raw = raw[raw["imsi"] == user].copy() if not raw.empty else raw
    if raw.empty:
        st.info("Bu UE için ham PHY RSRP/RSRQ raporu yok.")
    else:
        available = sorted(raw["measured_cell"].unique())
        chosen = st.multiselect("Ölçülen hücreler", available, default=available,
                                key=f"radio-{run}-{user}")
        raw = raw[raw["measured_cell"].isin(chosen)].copy()
        raw["rol"] = raw["is_serving"].map({1: "servis", 0: "komşu"})
        raw["hücre ve rol"] = raw["measured_cell"].astype(str) + " · " + raw["rol"]
        for metric, title in (("rsrp_dbm", "RSRP (dBm)"), ("rsrq_db", "RSRQ (dB)")):
            chart = series(raw, metric, title, "hücre ve rol", markers=True)
            if not events.empty:
                for event in events[events["imsi"] == user].itertuples():
                    chart.add_vline(x=event.time_ns / NS, line_color=event.color,
                                    line_dash="dot")
            st.plotly_chart(chart, width="stretch", key=f"{metric}-{run}-{user}")
        st.caption("Kırmızı çizgi handover başlangıcı, mavi çizgi tamamlanması.")
    sinr = data["dl-sinr"]
    sinr = sinr[sinr["imsi"] == user] if not sinr.empty else sinr
    if sinr.empty or sinr["sinr_db"].dropna().empty:
        st.info("Bu UE için dB cinsinden DL veri SINR kaydı yok.")
    else:
        st.plotly_chart(series(sinr, "sinr_db", "DL veri SINR (dB)", "serving_cell",
                               markers=True), width="stretch")

with load_tab:
    p = prb[(prb["cell"] == cell) & (prb["bwp"] == 0)]
    if p.empty or p["usage_pct"].dropna().empty:
        st.info("Seçili hücre için PRB tahsis kaydı yok.")
    else:
        st.plotly_chart(series(p, "usage_pct", "PRB-sembol tahsisi (%)", time="end_ns",
                               markers=True), width="stretch")
        st.caption(f"Pencere {BIN / 1e6:g} ms. Yalnız yayımlanan slotların pay ve paydaları toplanır.")
    qos = data["qos"]
    if qos.empty:
        st.info("Bu koşuda akış QoS özeti yok.")
    else:
        st.subheader("Koşu sonu akış özeti")
        st.dataframe(qos[qos["imsi"] == user], width="stretch", hide_index=True)
    packets = data["packet-rx"]
    packets = packets[packets["imsi"] == user].copy() if not packets.empty else packets
    if packets.empty:
        st.info("Bu UE için paket alım olayı yok.")
    else:
        packets["delay_ms"] = packets["delay_ns"] / 1e6
        st.plotly_chart(series(packets, "delay_ms", "Paket gecikmesi (ms)", "direction",
                               time="rx_time_ns", markers=True), width="stretch")
        pkts = packets[packets["duplicate"] == 0].copy()
        if not pkts.empty:
            pkts["end_ns"] = (pkts["rx_time_ns"] // BIN + 1) * BIN
            rates = pkts.groupby(["end_ns", "direction"], as_index=False)["bytes"].sum()
            rates["mbps"] = rates["bytes"] * 8_000 / BIN
            st.plotly_chart(series(rates, "mbps", "Alınan veri (Mbit/s)", "direction",
                                   time="end_ns", markers=True), width="stretch")
            st.caption("Yalnız paket alımı gözlenen pencereler gösterilir.")


with twin_tab:
    path = run / "twin-evidence.csv"
    if not path.exists():
        st.info("Bu koşuda canlı dijital ikiz karar kaydı yok.")
    else:
        twin = pd.read_csv(path)
        twin = twin[twin["imsi"] == user].copy()
        st.caption("Canlı koşunun kayıtları. Tahminler 200 ms sonrasına aittir.")
        if twin.empty:
            st.info("Bu UE için karar kaydı yok.")
        else:
            observations = twin.dropna(subset=["candidate_cell"]).copy()
            if not observations.empty:
                options = sorted(observations["candidate_cell"].astype(int).unique())
                target = st.selectbox("Aday hücre", options, key=f"twin-{run}-{user}")
                candidate_rows = observations[observations["candidate_cell"] == target]
                differences = candidate_rows.melt(
                    id_vars="time_ns", value_vars=["current_delta_db","predicted_delta_200_db"],
                    var_name="ölçüm", value_name="fark").dropna(subset=["fark"])
                differences["ölçüm"] = differences["ölçüm"].map(
                    {"current_delta_db":"Güncel", "predicted_delta_200_db":"200 ms tahmin"})
                if not differences.empty:
                    st.plotly_chart(series(differences,"fark","Aday − serving RSRP (dB)", "ölçüm"),
                                    width="stretch")
                loads = candidate_rows.melt(
                    id_vars="time_ns", value_vars=["serving_prb","candidate_prb"],
                    var_name="hücre", value_name="oran").dropna(subset=["oran"])
                loads["oran"] *= 100
                if not loads.empty:
                    st.plotly_chart(series(loads,"oran","PRB tahsisi (%)","hücre"),width="stretch")
            st.dataframe(twin[["observation_id","time_ns","source_cell","candidate_cell",
                              "serving_age_ms","candidate_age_ms","reason","selected"]],
                         width="stretch", hide_index=True)
            lifecycle = pd.read_csv(run / "external-handover-events.csv")
            st.subheader("Handover sonuçları")
            st.dataframe(lifecycle[lifecycle["imsi"] == user], width="stretch", hide_index=True)
