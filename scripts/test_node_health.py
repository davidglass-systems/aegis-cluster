#!/usr/bin/env python3
"""Unit tests for node_health.py. Run: python3 -m unittest discover -s scripts -v"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import namedtuple
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import node_health as nh  # noqa: E402

TH = nh.Thresholds()
Usage = namedtuple("Usage", "total used free")


class FakeRunner:
    """Maps a command prefix to (rc, stdout, stderr) and records calls."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[list[str]] = []

    def __call__(self, argv):
        self.calls.append(list(argv))
        joined = " ".join(argv)
        for prefix, resp in self.responses.items():
            if joined.startswith(prefix):
                return resp
        return 127, "", f"{argv[0]}: not found"


# ---------------------------------------------------------------- GPU

def gpu_row(index=0, temp=55, reasons="0x0000000000000000", name="NVIDIA Example GPU"):
    return f"{index}, {name}, {temp}, 120.50, 450.00, 4096, 24576, 4, 16, {reasons}"


class GpuTests(unittest.TestCase):
    def test_parse_csv(self):
        gpus = nh.parse_gpu_csv(gpu_row() + "\n" + gpu_row(index=1, temp=61))
        self.assertEqual(len(gpus), 2)
        g = gpus[0]
        self.assertEqual(g["name"], "NVIDIA Example GPU")
        self.assertEqual(g["temp_c"], 55.0)
        self.assertEqual(g["mem_total_mib"], 24576.0)
        self.assertEqual((g["pcie_gen"], g["pcie_width"]), (4, 16))
        self.assertEqual(g["throttle"], [])

    def test_healthy_gpu(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(temp=72))[0], TH)
        self.assertEqual(chk.status, nh.OK)
        self.assertEqual(chk.findings, [])

    def test_warm_gpu_warns(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(temp=82))[0], TH)
        self.assertEqual(chk.status, nh.WARN)

    def test_hot_gpu_crit(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(temp=88))[0], TH)
        self.assertEqual(chk.status, nh.CRIT)

    def test_thermal_throttle_is_crit(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(reasons="0x0000000000000020"))[0], TH)
        self.assertEqual(chk.status, nh.CRIT)
        self.assertIn("sw_thermal_slowdown", chk.findings[0])

    def test_hw_slowdown_is_warn(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(reasons="0x0000000000000008"))[0], TH)
        self.assertEqual(chk.status, nh.WARN)

    def test_idle_and_power_cap_bits_ignored(self):
        self.assertEqual(nh.parse_throttle_reasons("0x0000000000000001"), [])
        self.assertEqual(nh.parse_throttle_reasons("0x5"), [])
        self.assertIsNone(nh.parse_throttle_reasons("[N/A]"))
        self.assertEqual(nh.parse_throttle_reasons("HW Thermal Slowdown"), ["hw_thermal_slowdown"])

    def test_unreadable_temp_warns(self):
        chk = nh.evaluate_gpu(nh.parse_gpu_csv(gpu_row(temp="[N/A]"))[0], TH)
        self.assertEqual(chk.status, nh.WARN)

    def test_missing_nvidia_smi_skips(self):
        checks = nh.check_gpus(TH, FakeRunner({}))
        self.assertEqual(checks[0].status, nh.SKIP)

    def test_falls_back_to_legacy_throttle_field(self):
        runner = FakeRunner({
            "nvidia-smi --query-gpu=index,name,temperature.gpu,power.draw,power.limit,memory.used,"
            "memory.total,pcie.link.gen.current,pcie.link.width.current,clocks_event_reasons.active":
                (2, "", 'Field "clocks_event_reasons.active" is not a valid field to query.'),
            "nvidia-smi --query-gpu=index,name,temperature.gpu,power.draw,power.limit,memory.used,"
            "memory.total,pcie.link.gen.current,pcie.link.width.current,clocks_throttle_reasons.active":
                (0, gpu_row(temp=60, reasons="0x0"), ""),
        })
        checks = nh.check_gpus(TH, runner)
        self.assertEqual(len(runner.calls), 2)
        self.assertEqual(checks[0].status, nh.OK)

    def test_driver_error_warns(self):
        runner = FakeRunner({"nvidia-smi": (9, "", "NVIDIA-SMI has failed because it couldn't communicate with the driver.")})
        checks = nh.check_gpus(TH, runner)
        self.assertEqual(checks[0].status, nh.WARN)


# ---------------------------------------------------------------- ZFS

NOW = datetime(2026, 12, 20, 12, 0, 0)


def zpool_list(name="tank", cap=41, health="ONLINE"):
    return f"{name}\t190000000000000\t78000000000000\t112000000000000\t{cap}\t{health}\n"


def zpool_status(name="tank", state="ONLINE", scan=None, rows=None, errors="No known data errors"):
    scan = scan or "scrub repaired 0B in 03:12:44 with 0 errors on Sun Dec 13 03:24:02 2026"
    rows = rows or [
        f"\t{name:<12} {state:<8}     0     0     0",
        "\t  raidz2-0    ONLINE       0     0     0",
        "\t    sd-a      ONLINE       0     0     0",
        "\t    sd-b      ONLINE       0     0     0",
    ]
    return "\n".join([
        f"  pool: {name}", f" state: {state}", f"  scan: {scan}", "config:", "",
        "\tNAME        STATE     READ WRITE CKSUM", *rows, "", f"errors: {errors}", "",
    ])


class ZfsTests(unittest.TestCase):
    def evaluate(self, lst, status, th=TH):
        pool = nh.parse_zpool_list(lst)[0]
        return nh.evaluate_pool(pool, nh.parse_zpool_status(status) if status else None, th, NOW)

    def test_parse_list(self):
        pools = nh.parse_zpool_list(zpool_list() + zpool_list("backup", 12))
        self.assertEqual([p["name"] for p in pools], ["tank", "backup"])
        self.assertEqual(pools[0]["cap_pct"], 41.0)
        self.assertEqual(pools[0]["health"], "ONLINE")

    def test_parse_status_scrub(self):
        st = nh.parse_zpool_status(zpool_status())
        self.assertEqual(st["state"], "ONLINE")
        self.assertEqual(st["scrub_state"], "completed")
        self.assertEqual(st["scrub_errors"], 0)
        self.assertEqual(st["scrub_time"], datetime(2026, 12, 13, 3, 24, 2))
        self.assertEqual((st["read_errors"], st["write_errors"], st["cksum_errors"]), (0, 0, 0))

    def test_healthy_pool_fresh_scrub(self):
        chk = self.evaluate(zpool_list(), zpool_status())
        self.assertEqual(chk.status, nh.OK, chk.findings)
        self.assertEqual(chk.metrics["scrub_age_days"], 7.4)

    def test_capacity_warn_and_crit(self):
        self.assertEqual(self.evaluate(zpool_list(cap=83), zpool_status()).status, nh.WARN)
        self.assertEqual(self.evaluate(zpool_list(cap=91), zpool_status()).status, nh.CRIT)

    def test_degraded_pool_is_crit(self):
        rows = ["\ttank         DEGRADED     0     0     0",
                "\t  raidz2-0    DEGRADED     0     0     0",
                "\t    sd-a      ONLINE       0     0     0",
                "\t    sd-b      FAULTED      0     0     0"]
        chk = self.evaluate(zpool_list(health="DEGRADED"), zpool_status(state="DEGRADED", rows=rows))
        self.assertEqual(chk.status, nh.CRIT)
        self.assertTrue(any("DEGRADED" in f for f in chk.findings))
        self.assertTrue(any("sd-b=FAULTED" in f for f in chk.findings))

    def test_checksum_errors_are_crit(self):
        rows = ["\ttank         ONLINE       0     0     3",
                "\t  raidz2-0    ONLINE       0     0     3",
                "\t    sd-a      ONLINE       0     0     3"]
        chk = self.evaluate(zpool_list(), zpool_status(rows=rows))
        self.assertEqual(chk.status, nh.CRIT)
        self.assertEqual(chk.metrics["cksum_errors"], 3)

    def test_stale_scrub_warns(self):
        scan = "scrub repaired 0B in 03:12:44 with 0 errors on Sun Nov  1 03:24:02 2026"
        chk = self.evaluate(zpool_list(), zpool_status(scan=scan))
        self.assertEqual(chk.status, nh.WARN)
        self.assertGreater(chk.metrics["scrub_age_days"], 35)

    def test_scrub_with_errors_is_crit(self):
        scan = "scrub repaired 4K in 03:12:44 with 2 errors on Sun Dec 13 03:24:02 2026"
        self.assertEqual(self.evaluate(zpool_list(), zpool_status(scan=scan)).status, nh.CRIT)

    def test_never_scrubbed_warns(self):
        chk = self.evaluate(zpool_list(), zpool_status(scan="none requested"))
        self.assertEqual(chk.status, nh.WARN)

    def test_scrub_in_progress_not_penalised(self):
        chk = self.evaluate(zpool_list(), zpool_status(scan="scrub in progress since Sun Dec 20 01:00:00 2026"))
        self.assertEqual(chk.status, nh.OK, chk.findings)

    def test_missing_zpool_skips(self):
        self.assertEqual(nh.check_zfs(TH, FakeRunner({}))[0].status, nh.SKIP)

    def test_no_pools_skips(self):
        runner = FakeRunner({"zpool list": (0, "no pools available\n", "")})
        self.assertEqual(nh.check_zfs(TH, runner)[0].status, nh.SKIP)

    def test_collector_runs_status_per_pool(self):
        runner = FakeRunner({"zpool list": (0, zpool_list(), ""), "zpool status tank": (0, zpool_status(), "")})
        checks = nh.check_zfs(TH, runner, now=NOW)
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0].status, nh.OK, checks[0].findings)


# ---------------------------------------------------------------- NIC

def make_iface(root, name, operstate="up", carrier="1", speed="10000", duplex="full",
               physical=True, **counters):
    base = os.path.join(root, name)
    os.makedirs(os.path.join(base, "statistics"))
    if physical:
        os.symlink("../../devices/pci0000:00/0000:00:04.0", os.path.join(base, "device"))
    values = {"operstate": operstate, "carrier": carrier, "speed": speed, "duplex": duplex}
    for k, v in values.items():
        if v is not None:
            with open(os.path.join(base, k), "w") as fh:
                fh.write(v + "\n")
    for k in ("rx_errors", "tx_errors", "rx_dropped", "tx_dropped"):
        with open(os.path.join(base, "statistics", k), "w") as fh:
            fh.write(str(counters.get(k, 0)) + "\n")


class NicTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        make_iface(self.root, "enp4s0")
        make_iface(self.root, "lo", physical=False)
        make_iface(self.root, "docker0", operstate="down", carrier="0", physical=False)
        make_iface(self.root, "veth1a2b", physical=False)
        make_iface(self.root, "br-9f8e", physical=False)
        make_iface(self.root, "tailscale0", physical=False)

    def tearDown(self):
        self.tmp.cleanup()

    def test_healthy_10gbe(self):
        checks = nh.check_nics(TH, self.root)
        self.assertEqual([c.target for c in checks], ["enp4s0"])
        self.assertEqual(checks[0].status, nh.OK)
        self.assertEqual(checks[0].metrics["speed_mbps"], 10000)

    def test_virtual_filtering(self):
        self.assertEqual(nh.list_ifaces(self.root, None, include_virtual=False), ["enp4s0"])
        virtual = nh.list_ifaces(self.root, None, include_virtual=True)
        self.assertNotIn("lo", virtual)
        self.assertIn("docker0", virtual)
        self.assertEqual(nh.list_ifaces(self.root, ["docker0"], False), ["docker0"])

    def test_explicit_down_link_is_crit(self):
        make_iface(self.root, "enp5s0", operstate="down", carrier=None, speed="-1", duplex=None)
        checks = nh.check_nics(TH, self.root, requested=["enp5s0"])
        self.assertEqual(checks[0].status, nh.CRIT)

    def test_default_down_link_is_reported_not_failed(self):
        make_iface(self.root, "enp5s0", operstate="down", carrier="0", speed="-1")
        checks = {c.target: c for c in nh.check_nics(TH, self.root)}
        self.assertEqual(checks["enp5s0"].status, nh.OK)
        self.assertTrue(checks["enp5s0"].findings)

    def test_missing_explicit_iface_is_crit(self):
        self.assertEqual(nh.check_nics(TH, self.root, requested=["eth9"])[0].status, nh.CRIT)

    def test_error_counters_warn_and_crit(self):
        make_iface(self.root, "enp6s0", rx_errors=2, tx_dropped=1)
        make_iface(self.root, "enp7s0", tx_errors=150)
        checks = {c.target: c for c in nh.check_nics(TH, self.root)}
        self.assertEqual(checks["enp6s0"].status, nh.WARN)
        self.assertEqual(checks["enp6s0"].metrics["err_drop_total"], 3)
        self.assertEqual(checks["enp7s0"].status, nh.CRIT)

    def test_custom_error_thresholds(self):
        make_iface(self.root, "enp6s0", rx_errors=2)
        th = nh.Thresholds(nic_err_warn=5, nic_err_crit=50)
        checks = {c.target: c for c in nh.check_nics(th, self.root)}
        self.assertEqual(checks["enp6s0"].status, nh.OK)

    def test_missing_sysfs_skips(self):
        self.assertEqual(nh.check_nics(TH, os.path.join(self.root, "nope"))[0].status, nh.SKIP)


# ---------------------------------------------------------------- disk, services, aggregation

class DiskTests(unittest.TestCase):
    def usage_at(self, pct):
        return lambda path: Usage(1000, int(pct * 10), 1000 - int(pct * 10))

    def test_disk_levels(self):
        self.assertEqual(nh.check_disks(["/"], TH, self.usage_at(50))[0].status, nh.OK)
        self.assertEqual(nh.check_disks(["/"], TH, self.usage_at(86))[0].status, nh.WARN)
        self.assertEqual(nh.check_disks(["/"], TH, self.usage_at(96))[0].status, nh.CRIT)

    def test_missing_path_is_crit(self):
        chk = nh.check_disks(["/definitely/not/here"], TH)[0]
        self.assertEqual(chk.status, nh.CRIT)

    def test_real_root(self):
        chk = nh.check_disks(["/"], TH)[0]
        self.assertIn(chk.status, (nh.OK, nh.WARN, nh.CRIT))
        self.assertGreater(chk.metrics["total_bytes"], 0)


class ServiceTests(unittest.TestCase):
    def test_active_ok_inactive_crit(self):
        runner = FakeRunner({"systemctl is-active svc-a": (0, "active\n", ""),
                             "systemctl is-active svc-b": (3, "inactive\n", ""),
                             "systemctl is-active svc-c": (3, "failed\n", "")})
        checks = nh.check_services(["svc-a", "svc-b", "svc-c"], runner)
        self.assertEqual([c.status for c in checks], [nh.OK, nh.CRIT, nh.CRIT])

    def test_no_systemd_warns(self):
        runner = FakeRunner({"systemctl": (1, "", "System has not been booted with systemd as init system (PID 1). Can't operate.")})
        self.assertEqual(nh.check_services(["svc-a"], runner)[0].status, nh.WARN)


class AggregationTests(unittest.TestCase):
    def report(self, *statuses):
        return nh.build_report([nh.Check("x", str(i), s) for i, s in enumerate(statuses)],
                               now=datetime(2026, 12, 20, 8, 0, 0), hostname="compute-01")

    def test_exit_codes(self):
        self.assertEqual(self.report(nh.OK, nh.SKIP)["exit_code"], 0)
        self.assertEqual(self.report(nh.OK, nh.WARN, nh.SKIP)["exit_code"], 1)
        self.assertEqual(self.report(nh.WARN, nh.CRIT)["exit_code"], 2)
        self.assertEqual(self.report()["overall_status"], nh.OK)

    def test_report_shape(self):
        rep = self.report(nh.OK, nh.WARN, nh.SKIP)
        for key in ("schema_version", "timestamp_utc", "overall_status", "exit_code", "checks", "summary"):
            self.assertIn(key, rep)
        self.assertEqual(rep["timestamp_utc"], "2026-12-20T08:00:00Z")
        self.assertEqual(rep["summary"], {"OK": 1, "WARN": 1, "CRIT": 0, "SKIP": 1})

    def test_table_renders(self):
        text = nh.render_table(self.report(nh.OK, nh.CRIT))
        self.assertIn("[CRIT]", text)
        self.assertIn("overall: CRIT (exit 2)", text)


class CliTests(unittest.TestCase):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "node_health.py")

    def run_cli(self, *args):
        p = subprocess.run([sys.executable, self.script, *args], capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout, p.stderr

    def test_json_smoke(self):
        rc, out, err = self.run_cli("--json")
        doc = json.loads(out)
        self.assertEqual(rc, doc["exit_code"])
        self.assertIn(doc["overall_status"], (nh.OK, nh.WARN, nh.CRIT))
        self.assertEqual({c["subsystem"] for c in doc["checks"]} >= {"gpu", "zfs", "nic", "disk"}, True)
        self.assertEqual(err, "")

    def test_table_smoke(self):
        rc, out, _ = self.run_cli()
        self.assertIn(rc, (0, 1, 2))
        self.assertIn("SUBSYSTEM", out)

    def test_explicit_missing_iface_exits_2(self):
        rc, out, _ = self.run_cli("--json", "--ifaces", "no-such-nic0", "--skip", "gpu,zfs,disk")
        self.assertEqual(rc, 2)
        self.assertEqual(json.loads(out)["overall_status"], nh.CRIT)

    def test_bad_thresholds_rejected(self):
        rc, _, err = self.run_cli("--gpu-temp-warn", "95", "--gpu-temp-crit", "90")
        self.assertEqual(rc, 2)
        self.assertIn("must not exceed", err)

    def test_main_in_process(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = nh.main(["--json", "--skip", "gpu,zfs,nic"])
        self.assertIn(rc, (0, 1, 2))
        self.assertEqual(json.loads(buf.getvalue())["checks"][0]["subsystem"], "disk")


if __name__ == "__main__":
    unittest.main()
