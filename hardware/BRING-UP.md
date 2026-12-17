# Bring-up and commissioning approach

How each machine went from parts to a node I would trust to run unattended. The method is the same for every node: establish a baseline, change one thing at a time, capture before-state, record a machine-readable result, and prove recovery before declaring victory. Credentials, addresses and exact access rules are omitted on purpose.

![Bring-up timeline, October 18 to December 14, 2026, with what was still open at the data date.](../docs/img/04-bring-up-timeline.png)

*Figure 4. Bring-up timeline, October 18 to December 14, 2026, with what was still open at the data date. ([SVG](../docs/img/04-bring-up-timeline.svg))*

## 1. Firmware and BIOS baselines

Baselines are recorded as facts on a per-node "host facts" page that the builders must read before building anything for that node (OS version, filesystem, boot mode, bridge state, host identity). I added this rule after a package for the virtualization host stopped because the root filesystem I had chosen at install time was not the one the package assumed.

| Node | Baseline state recorded |
| --- | --- |
| Virtualization host | BIOS password: **set**. Intel AMT: **off**. With AMT off, a management-engine password is not required (a recorded decision). Secure Boot: on. |
| Inference node | Boot-time service start and the BIOS "power on after AC loss" setting are part of the recovery ladder. A full BIOS/DMI baseline and the memory-ladder and overnight burn-in acceptance plan are **not yet run** (see "Still open"). |
| Storage node | Base OS, hardening and network done; all 8 drives long-tested before the pool was created; wake-on-LAN configured on the 2.5 GbE port. |
| Workstation | Rebuilt onto a new platform; Wake-on-LAN enabled and Fast Startup disabled; the 10 GbE link verified at full speed after a driver fix. |

I record BIOS and management-engine passwords only as "set" or "not set", never as values.

## 2. Out-of-band management

An IP-KVM provides an independent console to the inference node: boot video, keyboard and mouse, and virtual media. It runs on its own power supply and stays up while the node is off or rebooting. The acceptance ladder, with each stage proven before the next:

1. Bring-up, web UI and video.
2. Baseline hardening and web-login two-factor authentication.
3. Keyboard and mouse path into the node.
4. Remote reach over the private overlay network, tested from outside the home network over mobile hotspots.
5. Independent power and continuity, observed during an already-gated reboot of the node.
6. Firmware and boot-screen video.
7. **Virtual-media boot:** a recovery image mounted from the KVM boots the node to its menu, then the node returns to its normal disk. Proven 2026-10-29.
8. **Recovery without SSH:** console steps performed through the KVM when SSH was not available (used for real during the network-segmentation stage).

Design decisions: the KVM does not control the node's power (no ATX wiring, rejected as invasive for the first version), its login is human-only with two-factor authentication, and no bot or script holds a login to it.

![Network zones and trust boundaries, shown as principles with role names only.](../docs/img/02-network-segmentation.png)

*Figure 2. Network zones and trust boundaries, shown as principles with role names only. ([SVG](../docs/img/02-network-segmentation.svg))*

## 3. Network segmentation (generic)

Segmentation went in as a staged migration, each stage with a defined rollback and a read-back check:

| Stage | What moved | Result |
| --- | --- | --- |
| 0 to 1 | Preparation; segments and a single trunk to the router | Done |
| 2 | IP-KVM into the management segment | Done |
| 3 | Power supervisor into the management segment | Done |
| 4 | Edge node into the agent-edge segment | Done |
| 5 | Inference node into the trusted-core segment | Done after **two clean rollbacks**, which found problems before the final pass |
| 6 | Switch management moved into the management segment, old interface deleted | Done; a **switch reboot test passed** |
| 7 | Close-out and isolation acceptance | Partly done; the isolation matrix is still open |

Principles applied: one trunk between router and switch (never two parallel links), physical membership of a segment grants no authority, and every segment crossing is an explicit, narrow allow. Detailed rules are intentionally not published.

## 4. UPS and ordered shutdown chain

- Three UPS units form three power domains: infrastructure (inference node, router, switch, KVM, power supervisor), the workstation's GPU, and the storage node.
- All three report over USB to the power supervisor, which runs the Network UPS Tools (NUT) server, serves read-only status to other hosts, and coordinates graceful shutdown over a restricted channel.
- **Sequencing rule:** the power supervisor shuts down last and boots first. Power-up order is UPS units, router, switch, power supervisor, KVM, inference node, edge node, workstation.
- A safety-driven shutdown is always automatic; "unexplained power loss" alerts to me are held unless a core host stays down.
- **Proven:** the storage node's NUT client was installed and armed with a pass line from the operator-run package, and the third UPS's alarm beeper was silenced and read back.
- **Still open:** the coordinated ordering test across all three domains, the final outlet map, and the end-to-end test of the workstation's shutdown path after its rebuild.

## 5. Wake-on-LAN and the recovery ladder

For the inference node, recovery escalates one rung at a time and stops at a fence if the state is unsafe or unknown:

1. Bounded service recovery (restart a process, retry a job).
2. Controlled reboot over an authenticated remote shell, human-run.
3. Wake-on-LAN, intended as the primary remote power-on path once qualified.
4. KVM console and virtual media.
5. A human-controlled hard AC cycle through a smart plug, with the BIOS set to restore power after AC loss.
6. **Fence:** stop and keep evidence.

Wake-on-LAN is configured on the storage node and enabled on the workstation. **Qualification on the inference node is still open**, and so is the real end-to-end wake test on the workstation.

## 6. Reboot-proof testing

"It works" is not accepted until it survives a reboot:

- The inference service starts at boot and was reboot-proven on 2026-10-29, then again on 2026-10-31 after adding a wait for the overlay network to be ready before the model gateway starts.
- The core switch passed a reboot test during stage 6.
- A KVM-booted recovery image returning the node to its own disk was demonstrated (stage 7 of the KVM ladder above).
- A recovery supervisor on the inference node (observe-only at first, then acting) is itself change-controlled and proven by operator-run checks.

## Still open (as of the data date)

- Inference-node hardware acceptance: BIOS/DMI baseline, memory ladder, overnight burn-in.
- Wake-on-LAN qualification on the inference node; real wake test on the workstation.
- UPS ordering test across all domains; outlet map.
- Storage node: backup service, client onboarding and GPU bring-up.
