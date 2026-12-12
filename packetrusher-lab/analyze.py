"""Measure N2 milestones, tunnel changes and application delivery from saved lab records."""
import csv
import json
import os
import statistics
import subprocess
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

base = Path(__file__).resolve().parent
run = Path(sys.argv[1]).resolve()
result = json.loads((run/"result.json").read_text())
env = dict(os.environ, LD_LIBRARY_PATH=str(base/"rootfs/usr/lib/x86_64-linux-gnu"))

def frames(filt, *fields):
    command = [str(base/"rootfs/usr/bin/tshark"), "-n", "-r", str(run/"n2-n3.pcap"),
               "-Y", filt, "-T", "fields", "-E", "occurrence=f"]
    for field in fields:
        command += ["-e", field]
    return [line.split("\t") for line in subprocess.run(
        command, env=env, check=True, text=True, capture_output=True).stdout.splitlines()]

markers = {}
for name in ("HandoverRequired","HandoverRequest","HandoverRequestAcknowledge",
             "HandoverCommand","HandoverNotify"):
    row, = frames(f"ngap.{name}_element", "frame.time_epoch", "ip.src", "ip.dst")
    markers[name] = (Decimal(row[0]), row[1], row[2])

paths = defaultdict(list)
for stamp, src, dst, teid in frames("gtp && gtp.message == 255", "frame.time_epoch", "ip.src",
                                    "ip.dst", "gtp.teid"):
    paths[src,dst,teid].append(Decimal(stamp))
old_dl, = [key for key in paths if key[:2] == ("198.51.100.1","198.51.100.2")]
new_dl, = [key for key in paths if key[:2] == ("198.51.100.1","198.51.100.3")]
old_ul, = [key for key in paths if key[:2] == ("198.51.100.2","198.51.100.1")]
new_ul, = [key for key in paths if key[:2] == ("198.51.100.3","198.51.100.1")]

def elapsed(end, start):
    return float((end-start)*1000)

def n2(end,start):
    return elapsed(markers[end][0],markers[start][0])

rows = list(csv.DictReader((run/"udp-live.tsv").open(), delimiter="\t"))
tx = {int(r["sequence"]): int(r["event_ns"]) for r in rows if r["event"]=="tx"}
rx = {int(r["sequence"]): int(r["event_ns"]) for r in rows if r["event"]=="rx"}
wall_offset = result["wall_start_ns"]-result["command_start_ns"]
switch_ns = int(paths[new_dl][0]*10**9)-wall_offset
gaps = [(b-a)/1e6 for a,b in zip(sorted(rx.values()), sorted(rx.values())[1:])]
border = [v for v in rx.values() if v < switch_ns]
after = [v for v in rx.values() if v >= switch_ns]
cpu = defaultdict(list)
for row in csv.DictReader((run/"cpu-rss.tsv").open(),delimiter="\t"):
    cpu[row["process"]].append(tuple(int(row[k]) for k in ("monotonic_ns","cpu_ticks","rss_bytes")))
active = {}
for proc, samples in cpu.items():
    a, b = samples[0], samples[-1]
    active[proc] = {"peak_sampled_rss_mib": round(max(x[2] for x in samples)/2**20,2),
                    "cpu_seconds":(b[1]-a[1])/os.sysconf("SC_CLK_TCK")}
bins = defaultdict(dict)
t0 = min(s[0][0] for s in cpu.values())
for proc, samples in cpu.items():
    for t, _, rss in samples:
        bins[round((t-t0)/200_000_000)][proc] = rss
cores = {"nrf","scp","udr","udm","ausf","nssf","bsf","pcf","upf","smf","amf"}
total_peak = max(sum(v for k,v in bin.items() if k in cores|{"mongo","packet"})
                 for bin in bins.values())/2**20

report = dict(ngap={k:[str(x) for x in v] for k,v in markers.items()},
              n2_preparation_ms=n2("HandoverCommand","HandoverRequired"),
              n2_resource_allocation_ms=n2("HandoverRequestAcknowledge","HandoverRequest"),
              n2_emulated_execution_ms=n2("HandoverNotify","HandoverCommand"),
              notify_to_first_target_dl_ms=elapsed(paths[new_dl][0],markers["HandoverNotify"][0]),
              between_last_source_dl_first_target_dl_ms=elapsed(paths[new_dl][0],paths[old_dl][-1]),
              between_last_source_ul_first_target_ul_ms=elapsed(paths[new_ul][0],paths[old_ul][-1]),
              command_rtt_ms=(result["command_end_ns"]-result["command_start_ns"])/1e6,
              n3_paths=[dict(src=s,dst=d,teid=t,packets=len(v)) for (s,d,t),v in paths.items()],
              udp_sent=len(tx), udp_replies=len(rx), udp_missing_sequences=sorted(tx.keys()-rx.keys()),
              udp_median_rtt_ms=statistics.median((rx[k]-tx[k])/1e6 for k in rx),
              udp_max_gap_ms=max(gaps), udp_gap_at_dl_switch_ms=(min(after)-max(border))/1e6,
              udp_replies_after_switch=len(after), sampled_total_peak_rss_mib=total_peak,
              process_usage=active)
print(json.dumps(report,indent=2))
