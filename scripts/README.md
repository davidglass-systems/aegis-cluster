# scripts

Small, dependency-free operator tooling for Linux cluster nodes.

## node_health.py

A read-only, one-shot health check for a Linux node. It uses only the Python 3.10+ standard library, so it can be copied to a node and run without installing anything.

| Subsystem | Source | Flags |
| --- | --- | --- |
| GPU | nvidia-smi query (falls back to the older clocks_throttle_reasons.active field on older drivers) | Temperature at or above the warn/crit thresholds; active thermal throttling (CRIT); active hardware slowdown or power-brake slowdown (WARN). SKIP if nvidia-smi is absent or reports no GPUs. |
| ZFS | zpool list -H -p and zpool status per pool | Pool or vdev not ONLINE (CRIT); capacity at or above warn/crit; read, write or checksum errors (CRIT); last scrub older than the scrub limit, never run or canceled (WARN); scrub finished with errors (CRIT). SKIP if zpool is absent or no pools exist. |
| NIC | /sys/class/net (operstate, carrier, speed, duplex, rx/tx errors and drops) | Link down is CRIT for interfaces named with --ifaces, and reported without failing for auto-discovered ports (an unused port is normally down); error/drop counters at or above warn/crit. |
| Disk | shutil.disk_usage on each path | Usage at or above warn/crit; unreadable path (CRIT). |
| Services (optional) | systemctl is-active | CRIT if a listed unit is not active; WARN if systemctl itself is unavailable. |

By default the NIC check looks at physical interfaces only. It skips lo and names starting with docker, veth, br-, virbr, tailscale or wg, plus any interface with no device link in sysfs (bridges, bonds, tunnels). Use --include-virtual or --ifaces to change that.

### Usage

```bash
# Default: table for GPUs, ZFS pools, physical NICs and /
./scripts/node_health.py

# JSON for cron, CI or a monitoring poller
./scripts/node_health.py --json

# Also require systemd units to be active
./scripts/node_health.py --services ssh,storage-exporter

# Treat specific links as required (a down link becomes CRIT)
./scripts/node_health.py --ifaces enp4s0,enp5s0

# Custom thresholds and extra mount points
./scripts/node_health.py --gpu-temp-warn 75 --gpu-temp-crit 85 \
    --zfs-cap-warn 75 --zfs-cap-crit 85 --scrub-max-days 14 \
    --disk-paths /,/srv/data --disk-warn 80 --disk-crit 90

# Leave subsystems out
./scripts/node_health.py --skip gpu,zfs
```

Run ./scripts/node_health.py --help for every option. A warn threshold higher than its crit threshold is rejected.

### Exit codes

| Code | Overall status | Meaning |
| --- | --- | --- |
| 0 | OK | Every check is OK or SKIP |
| 1 | WARN | At least one WARN, no CRIT |
| 2 | CRIT | At least one CRIT |

The overall status is the worst status of any check.

### JSON output

The JSON document has schema_version, tool, tool_version, timestamp_utc, host, overall_status, exit_code, a summary count per status, and a checks list. Each check has subsystem, target, status, metrics and findings. Example (host shown as a generic name):

```json
{
  "schema_version": 1,
  "tool": "node_health",
  "tool_version": "1.0.0",
  "timestamp_utc": "2026-12-20T08:00:00Z",
  "host": "storage-01",
  "overall_status": "WARN",
  "exit_code": 1,
  "summary": {"OK": 3, "WARN": 1, "CRIT": 0, "SKIP": 0},
  "checks": [
    {
      "subsystem": "zfs",
      "target": "tank",
      "status": "WARN",
      "metrics": {"state": "ONLINE", "cap_pct": 82, "scrub_state": "completed", "scrub_age_days": 3.2},
      "findings": ["capacity 82% >= 80%"]
    }
  ]
}
```

### Sample table output

```text
node_health storage-01 at 2026-12-20T08:00:00Z

STATUS  SUBSYSTEM  TARGET  METRICS                                               FINDINGS
[OK]    gpu        gpu0    47 C, 38 W/450 W, VRAM 0.5/24.0 GiB, PCIe Gen4 x16
[WARN]  zfs        tank    ONLINE, cap 82%, 173.7 TiB, scrub 3.2 d ago           capacity 82% >= 80%
[OK]    nic        enp4s0  up, 10000 Mb/s, full, err/drop 0
[OK]    disk       /       23.4% used, 350.1 GiB free of 457.0 GiB

overall: WARN (exit 1)  ok=3 warn=1 crit=0 skip=0
```

### Tests

```bash
python3 -m unittest discover -s scripts -v
```

The tests feed fixture output from nvidia-smi, zpool list and zpool status to the parsers, build a fake /sys/class/net tree in a temporary directory for the NIC checks, mock systemctl and disk usage, and run the CLI once as a smoke test. They do not need a GPU, ZFS or root.
