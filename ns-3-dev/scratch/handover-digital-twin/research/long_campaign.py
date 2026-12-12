"""Run matched live policy arms serially, validating each before advancing."""
import argparse
import json
import os
import shlex
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from long_audit import rows
from protocol_correlation import correlate

PROJECT = Path(__file__).resolve().parents[1]
POLICIES = ("a3", "prb", "rf", "rf-prb")
PROFILE = (
    "--sites=7 --sectors=3 --ues=50 --evaluationStart=2 --trafficStart=0.15 "
    "--packetSize=1200 --packetIntervalMs=75 --directional=1 --downtilt=6 "
    "--srs=0 --gnbRows=2 --gnbColumns=2 --seed=1 --minSpeed=10 --maxSpeed=20 "
    f"--condition=Buildings --buildingsFile={PROJECT}/validation-buildings.csv "
    f"--trafficDemandFile={PROJECT}/results/pilot-prep.0RSRSf/uneven-demand.csv"
)


def replay_pilot(root, pilot, name="protocol-pilot"):
    request = root / "protocol-replay-request.json"
    if not request.is_file() or (root / f"{name}.json").is_file():
        return
    lab = Path(json.loads(request.read_text())["lab"]).resolve()
    decision = next(row["decision_id"] for row in rows(pilot, "external-handover-events")
                    if row["event"] == "completed")
    output = root / name
    env = dict(os.environ, PYTHONPATH=str(lab / "pydeps"))
    if output.exists():
        raise FileExistsError(f"Preserving existing laboratory output at {output}")
    # Keep the socket path short without placing MongoDB data in /tmp.
    with TemporaryDirectory(prefix="hdt-n2-", dir="/tmp") as temporary:
        alias = Path(temporary) / "archive"
        alias.symlink_to(root, target_is_directory=True)
        subprocess.run(["unshare", "-Urn", "/usr/bin/python3",
                        str(Path(__file__).with_name("replay_protocol.py")),
                        str(lab), str(pilot), str(alias / output.name), decision],
                       cwd=lab, env=env, check=True)
    with (output / "analysis.json").open("x") as stream:
        subprocess.run(["/usr/bin/python3", str(lab / "analyze.py"), str(output)],
                       cwd=lab, env=env, stdout=stream, check=True)
    with (root / f"{name}.json").open("x") as stream:
        json.dump(correlate(pilot, output), stream, indent=2)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--durations", nargs="+", type=int, choices=(10, 30, 60, 120, 300),
                        default=[30, 60])
    parser.add_argument("--tdd-pattern", choices=("flexible", "dl4-ul1"), default="flexible")
    args = parser.parse_args()
    pattern = ("DL|DL|DL|DL|UL|" if args.tdd_pattern == "dl4-ul1" else "F|" * 10)
    pattern_arg = shlex.quote("--tddPattern=" + pattern)
    root = args.output.resolve()
    root.mkdir(exist_ok=True)
    descriptor = os.open(root / "campaign.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write(f"{os.getpid()}\n")
    try:
        pilot = root / "10s-a3"
        if 10 not in args.durations and not (pilot / "validated.json").is_file():
            parser.error("A validated 10-second pilot is required for longer runs")
        if (pilot / "validated.json").is_file():
            pilot_settings = json.loads((pilot / "twin-run.json").read_text())
            pilot_pattern = next((token.split("=", 1)[1] for token in
                                  shlex.split(pilot_settings["scenario"])
                                  if token.startswith("--tddPattern=")), "F|" * 10)
            if pilot_pattern != pattern:
                parser.error("Campaign TDD pattern differs from the validated pilot")
            try:
                replay_pilot(root, pilot)
            except (OSError, ValueError, StopIteration, AssertionError,
                    subprocess.CalledProcessError) as exc:
                print(f"Protocol replay requires separate investigation: {exc}", file=sys.stderr)
        for duration in args.durations:
            for policy in (("a3",) if duration == 10 else POLICIES):
                run = root / f"{duration}s-{policy}"
                if (run / "validated.json").is_file():
                    continue
                if run.exists():
                    raise FileExistsError(f"Preserving partial output at {run}")
                print(f"Starting {run.name}", flush=True)
                scenario = f"{PROFILE} --duration={duration} {pattern_arg}"
                subprocess.run(["/usr/bin/time", "-v", "-o", str(run) + ".resources",
                                sys.executable, str(PROJECT / "twin/run.py"), str(run),
                                "--policy", policy, "--scenario", scenario], check=True)
                if duration == 10:
                    subprocess.run([sys.executable, str(PROJECT / "verify-output.py"),
                                    "--disk-index", str(run)], check=True)
                subprocess.run([sys.executable, str(Path(__file__).with_name("long_audit.py")),
                                str(run)], check=True)
            if duration == 10:
                try:
                    replay_pilot(root, pilot)
                except (OSError, ValueError, StopIteration, AssertionError,
                        subprocess.CalledProcessError) as exc:
                    print(f"Protocol replay requires separate investigation: {exc}", file=sys.stderr)
            elif not (root / f"paired-{duration}s.json").is_file():
                subprocess.run([sys.executable, str(Path(__file__).with_name("paired_live.py")),
                                str(root), str(duration)], check=True)
    finally:
        (root / "campaign.lock").unlink()


if __name__ == "__main__":
    main()
