<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Documents

Start with the top-level README (what this is, the evidence model, the quickstart).

| Document | About |
|---|---|
| `reconstruction-pipeline.md` | How a body is chosen, prepared, graded and integrated; coverage rules |
| `wifi-architecture.html`, `bt-architecture.html`, `rom-architecture.html` | Maps of the reconstructed Wi-Fi stack, BLE controller and the C3 mask ROM |
| `rom-survey.md` | What the C3 ROM contains and how the survey is generated (the survey output is regenerated, not shipped) |
| `firmware.md` | The radio firmware and its call structure, from the first disassembly walkthrough |
| `beacon-oracle.md`, `scan-beacon-fixture.md`, `guarded-scan-retirement.md` | The scan path: beacon oracle, the shared scan fixture, retiring guarded retail scan sections |
| `refactoring.md` | Rules for refactoring reconstructed C without losing equivalence |
| `ble-workload.md` | The BLE board workload |
| `boardq.md` | The board queue used for hardware A/B runs (lab-specific details removed) |
| `unicorn-xtensa.md` | The (not yet published) Unicorn fork with an Xtensa target: base, licences, what was changed |
| `esp32s3-deployment.md`, `esp32s3-result-policy-01.md`, `esp32s3-libphy-triage.md` | ESP32-S3: what the evidence covers when you ship our `libphy`/`libcoexist` (and why not to ship our S3 Wi-Fi MAC); the result-comparison fail-open and its revocations; the `libphy` bodies that stay retail |
| `c3-rust-safety.md` | The Rust pilot's safety rules, what is enforced, fuzzing and named divergences |
| `efr32mg21-survivor-rules.md` | EFR32MG21: the review rules for mutation survivors and their scope |

These were written during development. Some mention internal work areas ("lane B", campaigns)
and evidence directories under `evidence/` that are not published; see `ledger/README.md`.
