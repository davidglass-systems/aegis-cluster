# Hardware inventory and why each piece was chosen

Status as of the last commissioning record (mid-December 2026). "Live" means in service and verified; "in commissioning" means built but with open acceptance steps. Part numbers are given where they explain a trade-off. Network addresses, hostnames and port maps are intentionally omitted.

![Machines grouped by role with their key specifications (from the inventory below).](../docs/img/03-hardware-topology.png)

*Figure 3. Machines grouped by role with their key specifications (from the inventory below). ([SVG](../docs/img/03-hardware-topology.svg))*

## Nodes

| Node | Role | CPU | GPU / accelerator | Memory | Storage | Network role | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Inference node** (GMKtec EVO-X3) | Trusted core: local model server, model gateway, policy engine, PostgreSQL stores, change-control ledger | AMD Ryzen AI Max+ 395 | Integrated Radeon 8060S (Vulkan) | 128 GB unified (about 122 GiB visible to the OS; about 62 GiB addressable by the GPU) | 4 TB | Trusted-core segment | Live |
| **Edge node** (PELADN WI-6) | Agent edge: agent runtime profiles, task board, dispatcher; disposable by design | Intel N100 | none | 32 GB (about 30 GiB available) | 1 TB SSD | Agent-edge segment | Live |
| **Storage node** (custom build) | Local ZFS storage; future backup target; spare GPU worker | Intel Core i7-14700K (power limits set to 125 W) | NVIDIA RTX 4090 24 GB | 128 GB DDR5 (non-ECC, a documented, accepted trade-off) | 3 NVMe (1 TB OS, 2 TB cache/scratch, 4 TB model store) plus 8 x 24 TB HDD in RAIDZ2 | 10 GbE (Mellanox ConnectX-4 Lx over a DAC) plus 2.5 GbE for wake-on-LAN; storage segment | In commissioning: pool, datasets, quotas and snapshots live; backup service and GPU bring-up open |
| **Workstation** | Operator console where change packages run; opportunistic GPU worker; offsite-backup pusher | AMD Ryzen 7 9800X3D | NVIDIA RTX 5090 32 GB | 64 GB DDR5-6400 | NVMe | 10 GbE on the main LAN | Live |
| **Power supervisor** (Radxa ZERO 3E) | Reads UPS state, coordinates ordered shutdown; holds no agent credentials and runs no AI workload | ARM single-board computer | none | not recorded | not recorded | Management segment | Live |
| **IP-KVM** (PiKVM V4 Plus) | Out-of-band console: boot video, keyboard/mouse, virtual media | n/a | n/a | n/a | n/a | Management segment, own power supply | Live, commissioned |
| **Virtualization host** (Lenovo ThinkCentre M920x) | Isolated utility VMs for the remote-access path | Intel i7-8700T | none | about 31 GiB usable | 1 TB, ZFS root | Gateway segment | Live (Proxmox VE) |
| **Core switch** (TP-Link Omada SG3210X-M2) | 802.1Q segmentation; 8 x 2.5G + 2 x 10G SFP+ | n/a | n/a | n/a | n/a | Standalone management | Live |
| **Edge switch** (second SG3210X-M2) | Gateway-zone switching, uplinked to the core over a 10G DAC | n/a | n/a | n/a | n/a | Standalone management | Live |
| **Router** (GL.iNet Flint 3) | Gateway, DHCP, routed segments, inter-segment policy | n/a | n/a | n/a | n/a | n/a | Live |
| **UPS x 3** (CyberPower CP1500PFCLCD class) | Separate power domains: infrastructure, workstation GPU, storage | n/a | n/a | n/a | n/a | USB to the power supervisor | Live; ordered-shutdown test still open |

## Why these choices

### Unified memory versus discrete GPUs: capacity against bandwidth

The most important hardware decision was putting the always-on inference role on a unified-memory APU instead of a bigger discrete-GPU box.

- **Capacity.** The APU can hand about 62 GiB of its 128 GB to the GPU. A discrete RTX 5090 offers 32 GB and a 4090 offers 24 GB. Capacity decides which models can be served at all, how large a context window is affordable, and whether a model and its cache can stay resident next to other services.
- **Bandwidth.** The APU's nominal memory bandwidth is about 256 GB/s, which is a fraction of what GDDR cards deliver. Token generation is bandwidth-bound: each generated token has to stream the active weights from memory.
- **Why a sparse model fits that trade-off.** The served model is a mixture-of-experts with 35B parameters in total but only 3B active per token. It needs capacity (about 20.75 GiB of weights at 4-bit, plus cache) but streams little per token, so the low bandwidth hurts much less. A dense 27B model reads roughly nine times as many bytes per token; my own back-of-envelope estimate is roughly 7 to 10 tok/s on this node, against 144 to 172 tok/s measured for dense 27B-class models on the RTX 5090. The estimate was not measured on the inference node, and I treat it as a reason to put dense models on the discrete GPUs, not as a benchmark.
- **Always-on versus opportunistic.** The APU node is the always-on serving tier. The discrete GPUs live in the workstation and the storage node and are used opportunistically, only when they are free.

So the cluster divides work by what each device is good at: the unified-memory node for resident, always-on sparse-model serving, the 5090 workstation for dense or latency-sensitive jobs, and the 4090 in the storage node as a planned second-tier worker.

### KV-cache arithmetic that made 64k affordable

The model uses full attention in only every fourth layer (10 of 40 main layers), with 2 key/value heads of dimension 256; the other layers keep a small fixed-size recurrent state. That works out to about 22 KiB of cache per token at 16-bit precision, or about 1.4 GiB at a 65,536-token window and about 2.75 GiB at 131,072. Even the model's native 262,144-token window would need only about 5.5 GiB. Memory was therefore never the limit on window size; prompt-processing time, server timeouts and long-context answer quality were. See [ADR 0003](../docs/decisions/0003-64k-window-plus-cache-layer.md).

### Storage node: reuse, then verify

The storage node reuses the previous workstation's motherboard, CPU and 4090 after the workstation moved to a newer platform. I accepted non-ECC memory knowingly (recorded as a decision) and compensated with checksummed ZFS, RAIDZ2 across eight drives, and a long self-test of every drive before creating the pool. The drives as built differed from the model on the parts list; the build records were corrected rather than the drives forced to match, and package gates now check the actual serial set.

### Management plane on separate hardware

The power supervisor and the IP-KVM are small, separate devices on their own power so that they stay up when a node is down. That independence is the point: recovery of a node must not depend on that node. See [BRING-UP.md](BRING-UP.md).

### Segmented switching

Two managed switches carry the segments. The switches are managed standalone, without a controller. Management of the switches themselves moved to the management segment in a later stage, and the old default-segment management interface was deleted.

TODO(owner): add a rack photo or a hand-drawn rack diagram if you want one on this page (nothing with serial numbers or labels).
