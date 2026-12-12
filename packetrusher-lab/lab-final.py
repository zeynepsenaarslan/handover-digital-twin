"""Disposable two-gNB, single-UE PacketRusher/Open5GS experiment."""
import json
import os
import pathlib
import signal
import socket
import statistics
import struct
import subprocess
import sys
import threading
import time

import yaml
from bson import ObjectId
from pymongo import MongoClient

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE / "rootfs"
PACKET = BASE / "packet/packetrusher"
NFS = ("nrf", "scp", "udr", "udm", "ausf", "nssf", "bsf", "pcf", "upf", "smf", "amf")


def checked(*command):
    return subprocess.run(command, check=True, text=True, capture_output=True).stdout


def configure(run):
    cfg = run / "config"
    cfg.mkdir()
    templates = ROOT / "etc/open5gs"
    for nf in NFS:
        data = yaml.safe_load((templates / f"{nf}.yaml").read_text())
        data["logger"]["file"]["path"] = str(run / f"{nf}.log")
        data["global"]["max"]["ue"] = 64
        if nf in ("nrf", "amf"):
            for key in ("serving", "guami", "tai", "plmn_support"):
                for item in data[nf].get(key, []):
                    item["plmn_id"] = {"mcc": "208", "mnc": "93"}
                    for snssai in item.get("s_nssai", []):
                        snssai["sd"] = "000001"
        if nf == "amf":
            data[nf]["ngap"]["server"][0]["address"] = "198.51.100.1"
        if nf == "upf":
            data[nf]["gtpu"]["server"][0]["address"] = "198.51.100.1"
        if nf in ("upf", "smf"):
            data[nf]["session"] = data[nf]["session"][:1]
        if nf == "udr":
            data["db_uri"] = "mongodb://127.0.0.1/open5gs"
        if nf == "smf":
            data[nf]["freeDiameter"] = str(cfg / "freediameter.conf")
            fd = (ROOT / "etc/freeDiameter/smf.conf").read_text()
            (cfg / "freediameter.conf").write_text(fd.replace('"/etc/open5gs/', f'"{templates}/').replace(
                '"/usr/lib/', f'"{ROOT}/usr/lib/'))
        payload = yaml.safe_dump(data).replace("/etc/open5gs/hnet/", str(templates / "hnet")+"/")
        (cfg / f"{nf}.yaml").write_text(payload)
    data = yaml.safe_load((BASE / "packet/config/config.yml").read_text())
    data["gnodeb"]["controlif"]["ip"] = data["gnodeb"]["dataif"]["ip"] = "198.51.100.2"
    data["amfif"][0]["ip"] = "198.51.100.1"
    (cfg / "packet.yaml").write_text(yaml.safe_dump(data))
    return data


def subscriber(data):
    ue = data["ue"]
    imsi = ue["hplmn"]["mcc"] + ue["hplmn"]["mnc"] + ue["msin"]
    rate = {"downlink": {"value": 100, "unit": 2}, "uplink": {"value": 100, "unit": 2}}
    session = {"_id": ObjectId(), "name": "internet", "type": 1, "ambr": rate,
               "qos": {"index": 9, "arp": {"priority_level": 8, "pre_emption_capability": 1,
                                            "pre_emption_vulnerability": 2}}, "pcc_rule": []}
    return {"_id": ObjectId(), "schema_version": 1, "imsi": imsi, "msisdn": [], "imeisv": [],
            "mme_host": [], "mm_realm": [], "purge_flag": [],
            "slice": [{"_id": ObjectId(), "sst": 1, "sd": "000001",
                       "default_indicator": True, "session": [session]}],
            "security": {"k": ue["key"], "opc": ue["opc"], "amf": ue["amf"], "sqn": 0},
            "ambr": rate, "access_restriction_data": 32, "network_access_mode": 0,
            "subscriber_status": 0, "operator_determined_barring": 0, "subscribed_rau_tau_timer": 12}


def echo():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("192.0.2.2", 7779))
        while True:
            payload, peer = sock.recvfrom(2048)
            sock.sendto(payload, peer)


def probes(address, target, rows, stop):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((address, 0))
        sock.setblocking(False)
        next_send = time.monotonic()
        sent = 0
        while not stop.is_set():
            now = time.monotonic()
            if now >= next_send:
                stamp = time.monotonic_ns()
                sock.sendto(struct.pack("!QQ", sent, stamp), (target, 7779))
                rows.append(("tx", sent, stamp, stamp))
                sent += 1
                next_send = now + 0.01
            try:
                payload = sock.recv(2048)
                seq, stamp = struct.unpack("!QQ", payload)
                rows.append(("rx", seq, stamp, time.monotonic_ns()))
            except BlockingIOError:
                time.sleep(0.001)


def control(sock, action="inspect", target=None, ue=None):
    request = {"action": action, "timeout_ms": 10000}
    if ue is not None:
        request["ue"] = ue
    if target:
        request["target"] = target
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(15)
        connection.connect(str(sock))
        connection.sendall(json.dumps(request).encode()+b"\n")
        result = json.loads(connection.makefile("rb").readline())
    if result.get("error"):
        raise RuntimeError(result)
    return result


def experiment(run):
    run.mkdir()
    data = configure(run)
    env = dict(os.environ, LD_LIBRARY_PATH=str(ROOT / "usr/lib/x86_64-linux-gnu"))
    children = {}
    done = threading.Event()
    timings, packets = [], []
    probe_thread = None

    def spawn(name, *cmd):
        with (run / (name+".out")).open("wb") as out:
            child = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT)
        children[name] = child
        return child

    def sample():
        while not done.wait(0.2):
            for name, child in list(children.items()):
                try:
                    stat = pathlib.Path(f"/proc/{child.pid}/stat").read_text().rsplit(")", 1)[1].split()
                    rss = int(stat[21]) * os.sysconf("SC_PAGE_SIZE")
                    timings.append((time.monotonic_ns(), name, int(stat[11])+int(stat[12]), rss))
                except (FileNotFoundError, ProcessLookupError):
                    pass

    sampler = threading.Thread(target=sample)
    sampler.start()
    try:
        checked("ip", "link", "set", "lo", "up")
        checked("ip", "tuntap", "add", "dev", "ogstun", "mode", "tun")
        checked("ip", "addr", "add", "10.45.0.1/16", "dev", "ogstun")
        checked("ip", "link", "set", "ogstun", "up")
        checked("sysctl", "-w", "net.ipv4.ip_forward=1")
        dn = spawn("dn-namespace", "unshare", "-n", "sleep", "120")
        original = os.readlink("/proc/self/ns/net")
        for _ in range(50):
            if os.readlink(f"/proc/{dn.pid}/ns/net") != original:
                break
            time.sleep(0.02)
        else:
            raise RuntimeError("DN namespace was not created")
        checked("ip", "link", "add", "labupf", "type", "veth", "peer", "name", "labdn")
        checked("ip", "link", "set", "labdn", "netns", str(dn.pid))
        ns = ("nsenter", "-t", str(dn.pid), "-n")
        checked("ip", "addr", "add", "192.0.2.1/24", "dev", "labupf")
        checked("ip", "link", "set", "labupf", "up")
        checked(*ns, "ip", "addr", "add", "192.0.2.2/24", "dev", "labdn")
        checked(*ns, "ip", "link", "set", "labdn", "up")
        checked(*ns, "ip", "route", "add", "10.45.0.0/16", "via", "192.0.2.1")
        spawn("echo", *ns, sys.executable, str(__file__), "--echo")
        ran = spawn("ran-namespace", "unshare", "-n", "sleep", "120")
        for _ in range(50):
            if os.readlink(f"/proc/{ran.pid}/ns/net") != original:
                break
            time.sleep(0.02)
        else:
            raise RuntimeError("RAN namespace was not created")
        ran_ns = ("nsenter", "-t", str(ran.pid), "-n")
        checked("ip", "link", "add", "labcore", "type", "veth", "peer", "name", "labran")
        checked("ip", "link", "set", "labran", "netns", str(ran.pid))
        checked("ip", "addr", "add", "198.51.100.1/24", "dev", "labcore")
        checked("ip", "link", "set", "labcore", "up")
        checked(*ran_ns, "ip", "link", "set", "lo", "up")
        checked(*ran_ns, "ip", "addr", "add", "198.51.100.2/24", "dev", "labran")
        checked(*ran_ns, "ip", "addr", "add", "198.51.100.3/24", "dev", "labran")
        checked(*ran_ns, "ip", "link", "set", "labran", "up")
        (run/"db").mkdir()
        spawn("mongo", str(ROOT/"usr/bin/mongod"), "--dbpath", str(run/"db"),
              "--bind_ip", "127.0.0.1", "--wiredTigerCacheSizeGB", "0.25")
        mongo = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=300)
        for _ in range(50):
            try:
                mongo.admin.command("ping")
                break
            except Exception:
                time.sleep(0.1)
        mongo.open5gs.subscribers.insert_one(subscriber(data))
        mongo.close()
        for nf in NFS:
            spawn(nf, str(ROOT/f"usr/bin/open5gs-{nf}d"), "-c", str(run/f"config/{nf}.yaml"))
            time.sleep(0.15)
        time.sleep(1)
        failed = [k for k in (*NFS, "echo") if children[k].poll() is not None]
        if failed:
            raise RuntimeError(f"Components failed: {failed}")
        spawn("pcap", sys.executable, str(__file__), "--capture", str(run/"n2-n3.pcap"))
        time.sleep(0.3)
        sock = run/"control.sock"
        packet = spawn("packet", *ran_ns, str(PACKET), "--config", str(run/"config/packet.yaml"),
                       "--tunnel-backend", "userspace", "--report-json", str(run/"procedures.json"),
                       "multi-ue", "-n", "1", "--number-of-gnbs", "2", "--tunnel",
                       "--tunnel-vrf=false", "--control-socket", str(sock))
        for _ in range(80):
            if sock.exists() or packet.poll() is not None:
                break
            time.sleep(0.1)
        state = control(sock, "wait", ue=1)
        (run/"initial.json").write_text(json.dumps(state, indent=2))
        if len(state["gnbs"]) != 2 or not all(g["ready"] for g in state["gnbs"]):
            raise RuntimeError("Two gNB associations did not become ready")
        links = json.loads(checked(*ran_ns, "ip", "-j", "-4", "addr"))
        address, = [a["local"] for link in links if link["ifname"].startswith("val")
                    for a in link.get("addr_info", []) if a["local"].startswith("10.45.")]
        probe = spawn("probe", *ran_ns, sys.executable, str(__file__), "--probe", address,
                      str(run/"udp-live.tsv"))
        time.sleep(1)
        if "\nrx\t" not in (run/"udp-live.tsv").read_text():
            raise RuntimeError("No traffic through PDU tunnel before handover")
        source = state["ues"][0]["gnb"]
        target, = [g["id"] for g in state["gnbs"] if g["id"] != source]
        bridge = None
        if len(sys.argv) > 2:
            from twin_bridge import read_command
            bridge = read_command(pathlib.Path(sys.argv[2]), state)
            target = bridge["target"]
        start = time.monotonic_ns()
        wall_start = time.time_ns()
        result = control(sock, "ng-handover", target, ue=1)
        end = time.monotonic_ns()
        wall_end = time.time_ns()
        time.sleep(1.5)
        (run/"result.json").write_text(json.dumps({"source": source, "target": target,
            "ue_ip":address, "command_start_ns":start, "command_end_ns":end,
            "wall_start_ns":wall_start, "wall_end_ns":wall_end,
            "twin_replay":bridge, "response":result, "post":control(sock)}, indent=2))
    finally:
        done.set()
        sampler.join()
        if probe_thread:
            probe_thread.join()
        (run/"cpu-rss.tsv").write_text("monotonic_ns\tprocess\tcpu_ticks\trss_bytes\n"+
                                      "".join("\t".join(map(str,r))+"\n" for r in timings))
        (run/"udp-probes.tsv").write_text("event\tsequence\tsend_ns\tevent_ns\n"+
                                        "".join("\t".join(map(str,r))+"\n" for r in packets))
        for name, child in reversed(list(children.items())):
            if child.poll() is None:
                child.send_signal(signal.SIGINT if name in ("packet","pcap") else signal.SIGTERM)
                try:
                    child.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


def capture(path):
    """Capture only IPv4 N2 and N3 on the lab veth, as Ethernet PCAP."""
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as sock:
        sock.bind(("labcore", 0))
        sock.setsockopt(socket.SOL_SOCKET, 35, 1)  # Linux SO_TIMESTAMPNS
        with open(path, "xb", buffering=0) as out:
            out.write(struct.pack("<IHHIIII", 0xA1B23C4D, 2, 4, 0, 0, 65535, 1))
            while True:
                data, ancillary, _, _ = sock.recvmsg(65535, 128)
                if len(data) < 38 or data[12:14] != b"\x08\x00":
                    continue
                protocol = data[23]
                off = 14 + 4*(data[14] & 15)
                ports = struct.unpack_from("!HH", data, off)
                if not ((protocol == 132 and 38412 in ports) or
                        (protocol == 17 and 2152 in ports)):
                    continue
                stamp = next((struct.unpack("@ll", value) for level, kind, value in ancillary
                              if level == socket.SOL_SOCKET and kind == 35), None)
                seconds, nanos = stamp if stamp is not None else divmod(time.time_ns(), 10**9)
                out.write(struct.pack("<IIII", seconds,nanos,len(data),len(data))+data)


if __name__ == "__main__":
    if sys.argv[1]=="--echo":
        echo()
    elif sys.argv[1]=="--capture":
        capture(sys.argv[2])
    elif sys.argv[1]=="--probe":
        class Rows:
            def __init__(self, file):
                self.file = file
            def append(self, row):
                self.file.write("\t".join(map(str,row))+"\n")
        with open(sys.argv[3], "w", buffering=1) as file:
            file.write("event\tsequence\tsend_ns\tevent_ns\n")
            probes(sys.argv[2], "192.0.2.2", Rows(file), threading.Event())
    else:
        experiment(pathlib.Path(sys.argv[1]).resolve())
