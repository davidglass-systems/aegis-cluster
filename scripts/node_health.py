#!/usr/bin/env python3
"""node_health.py - one-shot Linux node health check (Python 3.10+ stdlib only).

Checks NVIDIA GPUs, ZFS pools, NIC links and error counters, mounted disk
usage and optional systemd services, then prints a summary table or JSON and
exits 0 (OK), 1 (WARN) or 2 (CRIT). Everything is read-only.

Parsers are pure functions over command output or a sysfs path; collectors
only run commands or read files and hand the text to the parsers.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Sequence

__version__ = "1.0.0"
SCHEMA_VERSION = 1

OK, WARN, CRIT, SKIP = "OK", "WARN", "CRIT", "SKIP"
SEVERITY = {OK: 0, SKIP: 0, WARN: 1, CRIT: 2}

Runner = Callable[[Sequence[str]], "tuple[int, str, str]"]


@dataclass
class Check:
    subsystem: str
    target: str
    status: str
    metrics: dict = field(default_factory=dict)
    findings: list[str] = field(default_factory=list)

    def raise_to(self, status: str, finding: str | None = None) -> None:
        if SEVERITY[status] > SEVERITY[self.status]:
            self.status = status
        if finding:
            self.findings.append(finding)

    def to_dict(self) -> dict:
        return {
            "subsystem": self.subsystem,
            "target": self.target,
            "status": self.status,
            "metrics": self.metrics,
            "findings": self.findings,
        }


@dataclass
class Thresholds:
    gpu_temp_warn: float = 80.0
    gpu_temp_crit: float = 88.0
    zfs_cap_warn: float = 80.0
    zfs_cap_crit: float = 90.0
    scrub_max_days: float = 35.0
    nic_err_warn: int = 1
    nic_err_crit: int = 100
    disk_warn: float = 85.0
    disk_crit: float = 95.0


# ---------------------------------------------------------------- helpers

def run_cmd(argv: Sequence[str], timeout: float = 30.0) -> tuple[int, str, str]:
    """Run a command; rc 127 means the binary is missing, 124 means timeout."""
    try:
        p = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout, check=False)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", f"{argv[0]}: not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"{argv[0]}: timed out after {timeout:g}s"
    except OSError as exc:
        return 126, "", f"{argv[0]}: {exc.strerror or exc}"


def split_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value.strip().rstrip("%"))
    except ValueError:
        return None  # "[N/A]", "[Not Supported]", "-"


def to_int(value: str | None) -> int | None:
    f = to_float(value)
    return None if f is None else int(f)


def worst(checks: Sequence[Check]) -> str:
    level = max((SEVERITY[c.status] for c in checks), default=0)
    return {0: OK, 1: WARN, 2: CRIT}[level]


def human_bytes(n: float | None) -> str:
    if n is None:
        return "?"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if abs(n) < 1024 or unit == "PiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PiB"


def read_sysfs(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return None


def first_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[0] if lines else "no output"


# ---------------------------------------------------------------- GPU

GPU_FIELDS = ("index", "name", "temperature.gpu", "power.draw", "power.limit",
              "memory.used", "memory.total", "pcie.link.gen.current", "pcie.link.width.current")
GPU_QUERY_NEW = ",".join(GPU_FIELDS + ("clocks_event_reasons.active",))
GPU_QUERY_OLD = ",".join(GPU_FIELDS + ("clocks_throttle_reasons.active",))

# Bits of clocks_event_reasons.active / clocks_throttle_reasons.active.
THROTTLE_BITS = {
    0x0000000000000008: "hw_slowdown",
    0x0000000000000020: "sw_thermal_slowdown",
    0x0000000000000040: "hw_thermal_slowdown",
    0x0000000000000080: "hw_power_brake_slowdown",
}
# Idle (0x1), application clocks (0x2), SW power cap (0x4), sync boost (0x10)
# and display clock setting (0x100) are normal and not flagged.
THROTTLE_THERMAL = {"sw_thermal_slowdown", "hw_thermal_slowdown"}
THROTTLE_NAMES = {
    "hw slowdown": "hw_slowdown",
    "sw thermal slowdown": "sw_thermal_slowdown",
    "hw thermal slowdown": "hw_thermal_slowdown",
    "hw power brake slowdown": "hw_power_brake_slowdown",
}


def parse_throttle_reasons(value: str | None) -> list[str] | None:
    """Return active problem throttle reasons, or None if the field is unreadable."""
    if value is None:
        return None
    v = value.strip()
    if not v or v.startswith("[") or v.lower() in ("n/a", "not supported"):
        return None
    if re.fullmatch(r"0[xX][0-9a-fA-F]+|\d+", v):
        mask = int(v, 16) if v.lower().startswith("0x") else int(v)
        return [name for bit, name in THROTTLE_BITS.items() if mask & bit]
    lowered = v.lower()
    if lowered in ("not active", "none", "active"):
        return []
    return [norm for text, norm in THROTTLE_NAMES.items() if text in lowered]


def parse_gpu_csv(text: str) -> list[dict]:
    gpus = []
    for row in csv.reader(text.splitlines()):
        if len(row) < 10:
            continue
        c = [x.strip() for x in row]
        gpus.append({
            "index": c[0],
            "name": c[1],
            "temp_c": to_float(c[2]),
            "power_w": to_float(c[3]),
            "power_limit_w": to_float(c[4]),
            "mem_used_mib": to_float(c[5]),
            "mem_total_mib": to_float(c[6]),
            "pcie_gen": to_int(c[7]),
            "pcie_width": to_int(c[8]),
            "throttle": parse_throttle_reasons(c[9]),
        })
    return gpus


def evaluate_gpu(gpu: dict, th: Thresholds) -> Check:
    chk = Check("gpu", f"gpu{gpu['index']}", OK)
    chk.metrics = {k: v for k, v in gpu.items() if k != "index"}
    temp = gpu["temp_c"]
    if temp is None:
        chk.raise_to(WARN, "temperature unreadable")
    elif temp >= th.gpu_temp_crit:
        chk.raise_to(CRIT, f"temperature {temp:g} C >= {th.gpu_temp_crit:g} C")
    elif temp >= th.gpu_temp_warn:
        chk.raise_to(WARN, f"temperature {temp:g} C >= {th.gpu_temp_warn:g} C")
    for reason in gpu["throttle"] or []:
        if reason in THROTTLE_THERMAL:
            chk.raise_to(CRIT, f"thermal throttling active ({reason})")
        else:
            chk.raise_to(WARN, f"hardware slowdown active ({reason})")
    return chk


def check_gpus(th: Thresholds, runner: Runner = run_cmd) -> list[Check]:
    rc, out, err = runner(["nvidia-smi", f"--query-gpu={GPU_QUERY_NEW}", "--format=csv,noheader,nounits"])
    if rc == 127:
        return [Check("gpu", "nvidia-smi", SKIP, findings=["nvidia-smi not installed"])]
    if rc != 0 and "field" in (err + out).lower() and "not" in (err + out).lower():
        rc, out, err = runner(["nvidia-smi", f"--query-gpu={GPU_QUERY_OLD}", "--format=csv,noheader,nounits"])
    if rc != 0:
        return [Check("gpu", "nvidia-smi", WARN, findings=[f"nvidia-smi failed (rc={rc}): {first_line(err or out)}"])]
    gpus = parse_gpu_csv(out)
    if not gpus:
        return [Check("gpu", "nvidia-smi", SKIP, findings=["no NVIDIA GPUs reported"])]
    return [evaluate_gpu(g, th) for g in gpus]


# ---------------------------------------------------------------- ZFS

ZFS_BAD_STATES = {"DEGRADED", "FAULTED", "UNAVAIL", "OFFLINE", "REMOVED", "SUSPENDED"}


def parse_zpool_list(text: str) -> list[dict]:
    """Parse the output of: zpool list -H -p -o name,size,alloc,free,cap,health"""
    pools = []
    for line in text.splitlines():
        cols = line.split("\t") if "\t" in line else line.split()
        if len(cols) < 6:
            continue
        pools.append({
            "name": cols[0],
            "size_bytes": to_float(cols[1]),
            "alloc_bytes": to_float(cols[2]),
            "free_bytes": to_float(cols[3]),
            "cap_pct": to_float(cols[4]),
            "health": cols[5].strip().upper(),
        })
    return pools


_SCAN_DATE = re.compile(r"\bon\s+(\w{3}\s+\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4})\s*$")
_VDEV_ROW = re.compile(r"^(\S+)\s+(ONLINE|DEGRADED|FAULTED|OFFLINE|UNAVAIL|REMOVED|AVAIL|INUSE)\s+(\S+)\s+(\S+)\s+(\S+)")


def parse_zpool_status(text: str) -> dict:
    """Parse 'zpool status <pool>' into state, scan info and error counters."""
    info: dict = {
        "state": None, "scan": None, "scrub_state": None, "scrub_errors": None,
        "scrub_time": None, "read_errors": 0, "write_errors": 0, "cksum_errors": 0,
        "vdev_not_online": [], "data_errors": False,
    }
    in_config = False
    pool_name = None
    pool_row_seen = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("pool:"):
            pool_name = line.split(":", 1)[1].strip()
        elif line.startswith("state:"):
            info["state"] = line.split(":", 1)[1].strip().upper()
        elif line.startswith("scan:"):
            scan = line.split(":", 1)[1].strip()
            info["scan"] = scan
            low = scan.lower()
            if "in progress" in low:
                info["scrub_state"] = "in_progress"
            elif low.startswith("none requested"):
                info["scrub_state"] = "never"
            elif low.startswith("scrub"):
                info["scrub_state"] = "canceled" if "cancel" in low else "completed"
                m = re.search(r"with (\d+) errors", scan)
                if m:
                    info["scrub_errors"] = int(m.group(1))
                d = _SCAN_DATE.search(scan)
                if d:
                    try:
                        info["scrub_time"] = datetime.strptime(" ".join(d.group(1).split()), "%a %b %d %H:%M:%S %Y")
                    except ValueError:
                        pass
            else:
                info["scrub_state"] = "other"  # e.g. the last scan was a resilver
        elif line.startswith("config:"):
            in_config = True
        elif line.startswith("errors:"):
            in_config = False
            info["data_errors"] = "no known data errors" not in line.lower()
        elif in_config:
            m = _VDEV_ROW.match(line)
            if not m or m.group(1) == "NAME":
                continue
            name, state = m.group(1), m.group(2)
            r, w, c = (to_int(x) or 0 for x in m.group(3, 4, 5))
            # The pool row already totals its vdevs; fall back to summing rows
            # only if the pool row is missing.
            if name == pool_name:
                pool_row_seen = True
                info["read_errors"], info["write_errors"], info["cksum_errors"] = r, w, c
            elif not pool_row_seen:
                info["read_errors"] += r
                info["write_errors"] += w
                info["cksum_errors"] += c
            if name != pool_name and state != "ONLINE":
                info["vdev_not_online"].append(f"{name}={state}")
    return info


def evaluate_pool(pool: dict, status: dict | None, th: Thresholds, now: datetime) -> Check:
    chk = Check("zfs", pool["name"], OK)
    state = (status or {}).get("state") or pool["health"]
    chk.metrics = {
        "state": state,
        "cap_pct": pool["cap_pct"],
        "size_bytes": pool["size_bytes"],
        "alloc_bytes": pool["alloc_bytes"],
    }
    if state != "ONLINE":
        chk.raise_to(CRIT, f"pool state {state}")
    cap = pool["cap_pct"]
    if cap is not None:
        if cap >= th.zfs_cap_crit:
            chk.raise_to(CRIT, f"capacity {cap:g}% >= {th.zfs_cap_crit:g}%")
        elif cap >= th.zfs_cap_warn:
            chk.raise_to(WARN, f"capacity {cap:g}% >= {th.zfs_cap_warn:g}%")
    if status is None:
        chk.raise_to(WARN, "zpool status unavailable")
        return chk

    for key, label in (("read_errors", "read"), ("write_errors", "write"), ("cksum_errors", "checksum")):
        if status[key] > 0:
            chk.raise_to(CRIT, f"{status[key]} {label} errors")
        chk.metrics[key] = status[key]
    if status["vdev_not_online"]:
        chk.raise_to(CRIT, "vdevs not online: " + ", ".join(status["vdev_not_online"]))
    if status["data_errors"]:
        chk.raise_to(CRIT, "pool reports data errors")

    chk.metrics["scrub_state"] = status["scrub_state"]
    if status["scrub_errors"]:
        chk.metrics["scrub_errors"] = status["scrub_errors"]
        chk.raise_to(CRIT, f"last scrub finished with {status['scrub_errors']} errors")
    elif status["scrub_errors"] is not None:
        chk.metrics["scrub_errors"] = 0
    if status["scrub_state"] == "never":
        chk.raise_to(WARN, "no scrub recorded")
    elif status["scrub_state"] == "canceled":
        chk.raise_to(WARN, "last scrub was canceled")
    if status["scrub_time"] is not None:
        age_days = (now - status["scrub_time"]).total_seconds() / 86400
        chk.metrics["scrub_age_days"] = round(age_days, 1)
        if age_days > th.scrub_max_days:
            chk.raise_to(WARN, f"last scrub {age_days:.0f} days ago > {th.scrub_max_days:g} days")
    elif status["scrub_state"] in ("completed", "other"):
        chk.raise_to(WARN, "could not determine last scrub time")
    return chk


def check_zfs(th: Thresholds, runner: Runner = run_cmd, now: datetime | None = None) -> list[Check]:
    now = now or datetime.now()
    rc, out, err = runner(["zpool", "list", "-H", "-p", "-o", "name,size,alloc,free,cap,health"])
    if rc == 127:
        return [Check("zfs", "zpool", SKIP, findings=["zpool not installed"])]
    if rc != 0:
        return [Check("zfs", "zpool", WARN, findings=[f"zpool list failed (rc={rc}): {first_line(err or out)}"])]
    pools = parse_zpool_list(out)
    if not pools:
        return [Check("zfs", "zpool", SKIP, findings=["no ZFS pools"])]
    checks = []
    for pool in pools:
        src, sout, _ = runner(["zpool", "status", pool["name"]])
        status = parse_zpool_status(sout) if (src == 0 or sout.strip()) else None
        checks.append(evaluate_pool(pool, status, th, now))
    return checks


# ---------------------------------------------------------------- NIC

VIRTUAL_PREFIXES = ("docker", "veth", "br-", "virbr", "tailscale", "wg")


def is_virtual(iface: str, sysfs_root: str = "/sys/class/net") -> bool:
    if iface == "lo" or iface.startswith(VIRTUAL_PREFIXES):
        return True
    # Physical NICs have a 'device' link into the device tree; bridges, bonds
    # and tunnels created in software do not.
    return not os.path.lexists(os.path.join(sysfs_root, iface, "device"))


def list_ifaces(sysfs_root: str, requested: Sequence[str] | None, include_virtual: bool) -> list[str]:
    if requested:
        return list(requested)
    try:
        names = sorted(os.listdir(sysfs_root))
    except OSError:
        return []
    if include_virtual:
        return [n for n in names if n != "lo"]
    return [n for n in names if not is_virtual(n, sysfs_root)]


def read_nic(iface: str, sysfs_root: str = "/sys/class/net") -> dict | None:
    base = os.path.join(sysfs_root, iface)
    if not os.path.isdir(base):
        return None
    stats = os.path.join(base, "statistics")
    nic = {
        "operstate": read_sysfs(os.path.join(base, "operstate")),
        "carrier": to_int(read_sysfs(os.path.join(base, "carrier"))),
        "speed_mbps": to_int(read_sysfs(os.path.join(base, "speed"))),
        "duplex": read_sysfs(os.path.join(base, "duplex")),
    }
    for key in ("rx_errors", "tx_errors", "rx_dropped", "tx_dropped"):
        nic[key] = to_int(read_sysfs(os.path.join(stats, key))) or 0
    return nic


def evaluate_nic(iface: str, nic: dict | None, th: Thresholds, explicit: bool) -> Check:
    chk = Check("nic", iface, OK)
    if nic is None:
        chk.raise_to(CRIT if explicit else WARN, "interface not found")
        return chk
    chk.metrics = dict(nic)
    state = nic["operstate"]
    if state != "up" or nic["carrier"] == 0:
        if explicit:
            chk.raise_to(CRIT, f"link down (operstate={state}, carrier={nic['carrier']})")
        else:
            # An unused port is normally down; report it without failing the node.
            chk.findings.append(f"link down (operstate={state}); list it in --ifaces to treat as failure")
    keys = ("rx_errors", "tx_errors", "rx_dropped", "tx_dropped")
    total = sum(nic[k] for k in keys)
    chk.metrics["err_drop_total"] = total
    detail = ", ".join(f"{k}={nic[k]}" for k in keys if nic[k])
    if total >= th.nic_err_crit:
        chk.raise_to(CRIT, f"{total} errors/drops >= {th.nic_err_crit} ({detail})")
    elif total >= th.nic_err_warn:
        chk.raise_to(WARN, f"{total} errors/drops >= {th.nic_err_warn} ({detail})")
    return chk


def check_nics(th: Thresholds, sysfs_root: str = "/sys/class/net", requested: Sequence[str] | None = None,
               include_virtual: bool = False) -> list[Check]:
    if not os.path.isdir(sysfs_root):
        return [Check("nic", sysfs_root, SKIP, findings=["sysfs network class not available"])]
    ifaces = list_ifaces(sysfs_root, requested, include_virtual)
    if not ifaces:
        return [Check("nic", "interfaces", SKIP, findings=["no matching interfaces"])]
    return [evaluate_nic(i, read_nic(i, sysfs_root), th, explicit=bool(requested)) for i in ifaces]


# ---------------------------------------------------------------- disk

def check_disks(paths: Sequence[str], th: Thresholds, usage: Callable = shutil.disk_usage) -> list[Check]:
    checks = []
    for path in paths:
        chk = Check("disk", path, OK)
        try:
            u = usage(path)
        except OSError as exc:
            chk.raise_to(CRIT, f"cannot stat: {exc.strerror or exc}")
            checks.append(chk)
            continue
        pct = (u.used / u.total * 100) if u.total else 0.0
        chk.metrics = {"used_pct": round(pct, 1), "used_bytes": u.used, "total_bytes": u.total, "free_bytes": u.free}
        if pct >= th.disk_crit:
            chk.raise_to(CRIT, f"{pct:.1f}% used >= {th.disk_crit:g}%")
        elif pct >= th.disk_warn:
            chk.raise_to(WARN, f"{pct:.1f}% used >= {th.disk_warn:g}%")
        checks.append(chk)
    return checks


# ---------------------------------------------------------------- systemd

def check_services(services: Sequence[str], runner: Runner = run_cmd) -> list[Check]:
    checks = []
    for svc in services:
        rc, out, err = runner(["systemctl", "is-active", svc])
        state = out.strip()
        chk = Check("service", svc, OK, metrics={"state": state or "unknown"})
        if rc == 127:
            chk.raise_to(WARN, "systemctl not available")
        elif not state or "not been booted with systemd" in err or "Failed to connect to bus" in err:
            chk.raise_to(WARN, f"systemctl unavailable: {first_line(err)}")
        elif state != "active":
            chk.raise_to(CRIT, f"service is {state}")
        checks.append(chk)
    return checks


# ---------------------------------------------------------------- output

def summarize(checks: Sequence[Check]) -> dict:
    counts = {s: 0 for s in (OK, WARN, CRIT, SKIP)}
    for c in checks:
        counts[c.status] += 1
    return counts


def build_report(checks: Sequence[Check], now: datetime | None = None, hostname: str | None = None) -> dict:
    overall = worst(checks)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "node_health",
        "tool_version": __version__,
        "timestamp_utc": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host": hostname if hostname is not None else socket.gethostname(),
        "overall_status": overall,
        "exit_code": SEVERITY[overall],
        "summary": summarize(checks),
        "checks": [c.to_dict() for c in checks],
    }


def metrics_brief(c: Check) -> str:
    m = c.metrics
    if not m:
        return ""
    if c.subsystem == "gpu":
        parts = []
        if m.get("temp_c") is not None:
            parts.append(f"{m['temp_c']:g} C")
        if m.get("power_w") is not None:
            pw = f"{m['power_w']:.0f} W"
            if m.get("power_limit_w"):
                pw += f"/{m['power_limit_w']:.0f} W"
            parts.append(pw)
        if m.get("mem_used_mib") is not None and m.get("mem_total_mib"):
            parts.append(f"VRAM {m['mem_used_mib'] / 1024:.1f}/{m['mem_total_mib'] / 1024:.1f} GiB")
        if m.get("pcie_gen") and m.get("pcie_width"):
            parts.append(f"PCIe Gen{m['pcie_gen']} x{m['pcie_width']}")
        return ", ".join(parts)
    if c.subsystem == "zfs":
        parts = [str(m.get("state"))]
        if m.get("cap_pct") is not None:
            parts.append(f"cap {m['cap_pct']:g}%")
        if m.get("size_bytes"):
            parts.append(human_bytes(m["size_bytes"]))
        if "scrub_age_days" in m:
            parts.append(f"scrub {m['scrub_age_days']:g} d ago")
        elif m.get("scrub_state"):
            parts.append(f"scrub {m['scrub_state']}")
        return ", ".join(parts)
    if c.subsystem == "nic":
        parts = [str(m.get("operstate"))]
        speed = m.get("speed_mbps")
        if speed and speed > 0:
            parts.append(f"{speed} Mb/s")
        if m.get("duplex") and m["duplex"] != "unknown":
            parts.append(str(m["duplex"]))
        parts.append(f"err/drop {m.get('err_drop_total', 0)}")
        return ", ".join(parts)
    if c.subsystem == "disk":
        return f"{m['used_pct']:.1f}% used, {human_bytes(m['free_bytes'])} free of {human_bytes(m['total_bytes'])}"
    if c.subsystem == "service":
        return str(m.get("state"))
    return ""


def render_table(report: dict) -> str:
    rows = [("STATUS", "SUBSYSTEM", "TARGET", "METRICS", "FINDINGS")]
    for c in report["checks"]:
        chk = Check(c["subsystem"], c["target"], c["status"], c["metrics"], c["findings"])
        rows.append((f"[{c['status']}]", c["subsystem"], c["target"], metrics_brief(chk), "; ".join(c["findings"])))
    widths = [max(len(r[i]) for r in rows) for i in range(4)]
    lines = [f"node_health {report['host']} at {report['timestamp_utc']}", ""]
    for r in rows:
        lines.append("  ".join(r[i].ljust(widths[i]) for i in range(4)) + "  " + r[4])
    s = report["summary"]
    lines += ["", f"overall: {report['overall_status']} (exit {report['exit_code']})  "
              f"ok={s[OK]} warn={s[WARN]} crit={s[CRIT]} skip={s[SKIP]}"]
    return "\n".join(ln.rstrip() for ln in lines)


# ---------------------------------------------------------------- CLI

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="node_health.py",
        description="Read-only Linux node health check: GPUs, ZFS pools, NIC links, disk usage, systemd services.",
        epilog="Exit codes: 0 OK (or only SKIP), 1 WARN, 2 CRIT.",
    )
    p.add_argument("--json", action="store_true", help="emit a JSON report instead of the table")
    p.add_argument("--services", metavar="LIST", help="comma-separated systemd units that must be active")
    p.add_argument("--ifaces", metavar="LIST", help="comma-separated interfaces to check (a down link is CRIT)")
    p.add_argument("--include-virtual", action="store_true", help="also check virtual interfaces (except lo)")
    p.add_argument("--disk-paths", metavar="LIST", default="/", help="comma-separated mount points (default: /)")
    p.add_argument("--skip", metavar="LIST", help="comma-separated subsystems to skip: gpu,zfs,nic,disk")
    p.add_argument("--sysfs-net", default="/sys/class/net", help=argparse.SUPPRESS)
    g = p.add_argument_group("thresholds")
    d = Thresholds()
    g.add_argument("--gpu-temp-warn", type=float, default=d.gpu_temp_warn, metavar="C")
    g.add_argument("--gpu-temp-crit", type=float, default=d.gpu_temp_crit, metavar="C")
    g.add_argument("--zfs-cap-warn", type=float, default=d.zfs_cap_warn, metavar="PCT")
    g.add_argument("--zfs-cap-crit", type=float, default=d.zfs_cap_crit, metavar="PCT")
    g.add_argument("--scrub-max-days", type=float, default=d.scrub_max_days, metavar="DAYS")
    g.add_argument("--nic-err-warn", type=int, default=d.nic_err_warn, metavar="N")
    g.add_argument("--nic-err-crit", type=int, default=d.nic_err_crit, metavar="N")
    g.add_argument("--disk-warn", type=float, default=d.disk_warn, metavar="PCT")
    g.add_argument("--disk-crit", type=float, default=d.disk_crit, metavar="PCT")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def collect(args: argparse.Namespace, runner: Runner = run_cmd) -> list[Check]:
    th = Thresholds(
        gpu_temp_warn=args.gpu_temp_warn, gpu_temp_crit=args.gpu_temp_crit,
        zfs_cap_warn=args.zfs_cap_warn, zfs_cap_crit=args.zfs_cap_crit,
        scrub_max_days=args.scrub_max_days,
        nic_err_warn=args.nic_err_warn, nic_err_crit=args.nic_err_crit,
        disk_warn=args.disk_warn, disk_crit=args.disk_crit,
    )
    skip = set(split_list(args.skip))
    checks: list[Check] = []
    if "gpu" not in skip:
        checks += check_gpus(th, runner)
    if "zfs" not in skip:
        checks += check_zfs(th, runner)
    if "nic" not in skip:
        checks += check_nics(th, args.sysfs_net, split_list(args.ifaces) or None, args.include_virtual)
    if "disk" not in skip:
        checks += check_disks(split_list(args.disk_paths) or ["/"], th)
    checks += check_services(split_list(args.services), runner)
    return checks


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    pairs = ((args.gpu_temp_warn, args.gpu_temp_crit, "gpu-temp"),
             (args.zfs_cap_warn, args.zfs_cap_crit, "zfs-cap"),
             (args.nic_err_warn, args.nic_err_crit, "nic-err"),
             (args.disk_warn, args.disk_crit, "disk"))
    for warn, crit, name in pairs:
        if warn > crit:
            parser.error(f"--{name}-warn must not exceed --{name}-crit")
    report = build_report(collect(args))
    print(json.dumps(report, indent=2) if args.json else render_table(report))
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
