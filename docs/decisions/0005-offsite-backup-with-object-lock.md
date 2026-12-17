# ADR 0005: Offsite backup with immutable object lock

- **Status:** accepted; live since 2026-12-02; sample restore passed 2026-12-03
- **Reversibility:** easy

## Context
Two copies on the same NVMe are not redundancy, and a backup never restored is unproven. I classify data as Tier A (irreplaceable or authoritative: databases, decisions, evidence, config), Tier B (expensive to recreate) and Tier C (replaceable: models, caches). Tier A needs several independent copies and the strongest restore verification. A second-site storage replica is planned but not ready.

## Options considered
1. **Cold USB copies.** Cheap, but manual and easy to forget.
2. **Second-site NAS replica.** The right long-term answer; not available yet.
3. **Interim immutable cloud copy.** Available now; immutability protects against my own mistakes and against a compromised pusher.

## Decision
Option 3 as an interim, until the second-site replica exists. Encrypted archives are pushed daily from the operator workstation to object storage with **governance-mode object lock for 30 days** and server-side encryption. The push credential cannot delete objects or shorten retention. The decryption identity is kept on removable media, not on the pushing host. The Tier A feed will move to flow from the storage node once it becomes the primary backup target.

## Consequences
- A restore needs the offline identity: safe, but a drill has to prove I can find and use it.
- Provider-side spending caps can stop an upload midway. The push is designed to resume by uploading only missing or mismatched archives.

## Evidence
- Daily push live from 2026-12-02; a sample restore (download, decrypt, archive integrity test) passed 2026-12-03.
- Earlier drills: an age-encrypted node backup restored (10,666 files, 2026-11-03), the edge node's backups pulled off-host nightly with a tested restore, and a board export restored into a scratch instance with identical state and audit log (270 cards).
- **Not yet proven:** a full restore of the databases into a separate PostgreSQL instance, and the storage node as a backup target (service built and reviewed, not yet run).
