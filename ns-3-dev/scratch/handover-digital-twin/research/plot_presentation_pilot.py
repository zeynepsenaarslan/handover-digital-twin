"""Read-only academic plots from completed 30-second policy traces."""
import argparse
from collections import defaultdict
from itertools import zip_longest
import json
import math
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

from long_audit import rows, distribution

NS = 10**9
BLUE, ORANGE = "#13284a", "#e47724"
ARMS = ("a3", "prb", "rf", "rf-prb")
LABELS = ("A3", "PRB", "RF", "RF+PRB")
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.fonttype": "none"})


def save(fig, out, name):
    for extension in ("svg", "png"):
        with (out / f"{name}.{extension}").open("xb") as stream:
            fig.savefig(stream, format=extension, dpi=300, facecolor="white")
    plt.close(fig)


def commands(run):
    return list(rows(run, "twin-commands"))


def inspect(run):
    cfg = dict(line.removeprefix("--").split("=", 1)
               for line in (run/"arguments.txt").read_text().splitlines())
    start = round(float(cfg["evaluationStart"])*NS)
    end = round(float(cfg["duration"])*NS)
    threshold = int(cfg["pingPongMs"])*10**6
    handovers = [r for r in rows(run, "handover-duration") if start <= int(r["end_ns"]) < end]
    paired = []
    last = {}
    for row in handovers:
        prev = last.get(row["imsi"])
        if prev and prev["target_cell"] == row["source_cell"]:
            gap = int(row["end_ns"])-int(prev["end_ns"])
            paired.append((gap, prev["source_cell"] == row["target_cell"]))
        last[row["imsi"]] = row
    short = sum(gap <= threshold for gap, _ in paired)
    reverse = sum(gap <= threshold and rev for gap, rev in paired)
    ping = sum(start <= int(r["outbound_end_ns"]) <= int(r["return_end_ns"]) < end
               for r in rows(run,"ping-pong"))
    assert ping == reverse
    bytes_rx = 0
    delays = []
    for r in rows(run, "packet-rx"):
        if start <= int(r["rx_time_ns"]) < end and r["duplicate"] == "0":
            bytes_rx += int(r["bytes"])
            delays.append(int(r["delay_ns"])/1e6)
    usage = defaultdict(lambda:[0,0])
    for r in rows(run,"prb-slots"):
        if start <= int(r["time_ns"]) < end:
            total = usage[r["cell"]]
            total[0] += int(r["used_prb_symbols"])
            total[1] += int(r["available_prb_symbols"])
    resource = Path(str(run)+".resources").read_text()
    wall = re.search(r"Elapsed .*: ([0-9:.]+)", resource)[1]
    rss = int(re.search(r"Maximum resident set size \(kbytes\): (\d+)",resource)[1])
    return dict(handover=len(handovers), ping=ping, short=short, visits_completed=len(paired),
                visits_last=len(last), goodput=bytes_rx*8e3/(end-start), delay_ms=distribution(delays),
                prb_mean=sum(v[0] for v in usage.values())/sum(v[1] for v in usage.values()),
                prb_cell={k:a/b for k,(a,b) in usage.items() if b},
                wall_s=sum(float(v)*60**i for i,v in enumerate(reversed(wall.split(":")))),
                rss_kib=rss, config=cfg)


def routes(a, b):
    fields = ("x_m","y_m","z_m","vx_mps","vy_mps","vz_mps")
    def points(run):
        for r in rows(run,"grid"):
            if r["measured_cell"] == "1" and r["bwp"] == "0":
                yield (r["time_ns"], r["imsi"]), tuple(float(r[k]) for k in fields)
    keys, maximum = set(), [0.0]*len(fields)
    for x,y in zip_longest(points(a),points(b)):
        assert x and y and x[0] == y[0] and x[0] not in keys
        keys.add(x[0])
        for i,(u,v) in enumerate(zip(x[1],y[1])):
            assert math.isfinite(u) and math.isfinite(v)
            maximum[i] = max(maximum[i],abs(u-v))
    assert len(keys) == 74_950
    return dict(keys=len(keys), tolerance_m_or_mps=1e-7, maxima=dict(zip(fields, maximum)),
                pass_numeric=max(maximum) <= 1e-7)


def slide(run):
    # Pick the earliest executed command with a positive recorded raw margin
    # whose fixed pair is nonpositive at the exact 200 ms PHY horizon.
    chosen = { (r["time_ns"],r["imsi"],r["candidate_cell"]):r
               for r in rows(run,"twin-evidence") if r["selected"]=="1" }
    selected = commands(run)
    indices = defaultdict(set)
    for r in selected:
        t=int(r["time_ns"])
        for c in (r["source_cell"],r["target_cell"]):
            indices[r["imsi"],c].update(range(t-100_000_000,t+201_000_000,20_000_000))
    phy = {}
    for r in rows(run,"measurements"):
        key=(r["imsi"],r["measured_cell"])
        t=int(r["time_ns"])
        if t in indices.get(key,()) and r["bwp"]=="0":
            assert (*key,t) not in phy
            phy[*key,t]=float(r["rsrp_dbm"])
    events=defaultdict(dict)
    for r in rows(run,"external-handover-events"):
        events[r["decision_id"]][r["event"]]=int(r["event_time_ns"])
    for r in selected:
        assert int(r["apply_time_ns"]) == int(r["time_ns"]) == events[r["decision_id"]]["applied"]
    for r in selected:
        t=int(r["time_ns"]); imsi=r["imsi"]; s=r["source_cell"]; c=r["target_cell"]
        e=chosen[r["time_ns"],imsi,c]
        if not e["current_delta_db"] or float(e["current_delta_db"]) <= 0:
            continue
        future=t+200_000_000
        pair = [(k,phy[imsi,s,k],phy[imsi,c,k]) for k in range(t-100_000_000,future+1,20_000_000)
                if (imsi,s,k) in phy and (imsi,c,k) in phy]
        if not pair or pair[-1][0]!=future or pair[-1][2]>pair[-1][1]:
            continue
        seen_s=t-round(float(e["serving_age_ms"])*1e6)
        seen_c=t-round(float(e["candidate_age_ms"])*1e6)
        assert math.isclose(phy[imsi,c,seen_c]-phy[imsi,s,seen_s],float(e["current_delta_db"]),
                            rel_tol=0,abs_tol=1e-9)
        return dict(command=r,evidence=e,events=events[r["decision_id"]],phy=pair,
                    serving_sample_ns=seen_s,candidate_sample_ns=seen_c)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    out=args.output
    runs={a:args.root/f"30s-{a}" for a in ARMS}
    audits={a:inspect(run) for a,run in runs.items()}
    for run in runs.values():
        event_times = {r["decision_id"]: int(r["event_time_ns"])
                       for r in rows(run,"external-handover-events") if r["event"] == "applied"}
        assert all(int(r["time_ns"]) == int(r["apply_time_ns"]) == event_times[r["decision_id"]]
                   for r in commands(run))
    audits_route={a:routes(runs["a3"],runs[a]) for a in ARMS[1:]}
    assert all(v["pass_numeric"] for v in audits_route.values())
    sample=slide(runs["a3"])
    assert sample is not None
    cmd=sample["command"]
    origin=int(cmd["time_ns"])
    figure,axis=plt.subplots(figsize=(11,5.3),layout="constrained")
    t=[(x-origin)/1e6 for x,_,_ in sample["phy"]]
    axis.plot(t,[x[1] for x in sample["phy"]],"-o",ms=3,color=BLUE,label=f"Kaynak hücre {cmd['source_cell']}")
    axis.plot(t,[x[2] for x in sample["phy"]],"-o",ms=3,color=ORANGE,label=f"Aday hücre {cmd['target_cell']}")
    axis.axvline(0,color="#555",ls="--",label="Karar ve uygulama")
    axis.axvline((sample["events"]["completed"]-origin)/1e6,color="#888",ls=":",label="UE tamamlanması")
    axis.axvline(200,color="#888",ls="-.",label="+200 ms")
    axis.set(xlabel="Karara göre simülasyon zamanı (ms)",ylabel="Ham PHY RSRP (dBm)",
             title=f"Sabit kaynak–aday çiftinde RSRP değişimi  ·  IMSI {cmd['imsi']}")
    axis.grid(axis="y",alpha=.2)
    axis.legend(ncol=2,loc="best",frameon=True,facecolor="white",framealpha=.95)
    save(figure,out,"slayt-02-rsrp")
    values=list(audits.values())
    figures = (
      ("handover", [("Tamamlanan handover",[v["handover"] for v in values]),
                   ("Ping-pong / tamamlanan HO (%)",[100*v["ping"]/v["handover"] for v in values]),
                   ("Kısa / gözlenen tamamlanmış ziyaret (%)",
                    [100*v["short"]/v["visits_completed"] for v in values])]),
      ("hizmet", [("Goodput (Mbit/s)",[v["goodput"] for v in values]),
                ("Paket gecikmesi medyanı (ms)",[v["delay_ms"]["median"] for v in values]),
                ("Paket gecikmesi p95 (ms)",[v["delay_ms"]["p95"] for v in values])]),
      ("kaynak", [("Ağ PRB-sembol tahsisi (%)",[100*v["prb_mean"] for v in values]),
                  ("Duvar saati (dk)",[v["wall_s"]/60 for v in values]),
                  ("Azami süreç RSS’i (MiB)",[v["rss_kib"]/1024 for v in values])]))
    for name,panels in figures:
        fig, axes=plt.subplots(1,3,figsize=(12.5,4.1),layout="constrained")
        for ax,(title,series) in zip(axes,panels):
            bars=ax.bar(LABELS,series,color=[BLUE,BLUE,ORANGE,ORANGE])
            ax.bar_label(bars,labels=[f"{v:.1f}".removesuffix(".0").replace(".",",") for v in series],padding=3)
            ax.set_title(title,fontsize=10)
            ax.set_ylim(0,max(series)*1.17)
            ax.grid(axis="y",alpha=.2)
        save(fig,out,f"politikalar-{name}")
    with (out/"plot-evidence.json").open("x") as stream:
        json.dump(dict(source=str(args.root),arms=audits,routes=audits_route,slide=sample),stream,indent=2)


if __name__ == "__main__":
    main()
