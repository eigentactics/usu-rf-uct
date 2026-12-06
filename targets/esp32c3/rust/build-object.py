#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build and hash the relocatable object graded by the RV32 oracle."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUTS = (HERE / "src/lib.rs", HERE / "Cargo.toml", HERE / "Cargo.lock",
          HERE / "rust-toolchain.toml")
FUNCTIONS = (
    "cipher_map_net80211_to_public_cipher",
    "cipher_type_map_public_to_internal",
    "ieee80211_get_cipher_mic_len",
    "chm_get_band_from_chan",
    "wifi_ant_to_ant_type",
    "ftm_burst_dur_to_usec",
    "ieee80211_parse_action",
    "rsn_cipher",
    "is_non_esp_oui",
    "is_esp_manufacturer_oui",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("function", choices=FUNCTIONS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--trace", action="store_true",
                        help="call the firmware probe at entry (not for oracle grading)")
    args = parser.parse_args()
    if args.output is None:
        args.output = ROOT / f"local/c3-rust/{args.function}.o"
    if args.manifest is None:
        args.manifest = ROOT / f"local/c3-rust/{args.function}.build.json"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "rustc", "--crate-name", f"usu_c3_radio_{args.function}", "--edition=2024",
        "--crate-type=lib", "--target=riscv32imc-unknown-none-elf",
        "--cfg", f'port_name="{args.function}"',
        *(["--cfg", "rust_trace"] if args.trace else []),
        "-C", "opt-level=s", "-C", "panic=abort", "-C", "codegen-units=1",
        "-C", "overflow-checks=on", "--emit", f"obj={args.output.resolve()}",
        str((HERE / "src/lib.rs").resolve()),
    ]
    subprocess.run(command, cwd=HERE, check=True)
    rustc = subprocess.check_output(["rustc", "-vV"], cwd=HERE, text=True)
    manifest = {
        "schema": "usu-c3-rust-object/1",
        "function": args.function,
        "trace": args.trace,
        "target": "riscv32imc-unknown-none-elf",
        "rustc_vV": rustc,
        "inputs": {str(path.relative_to(ROOT)): sha256(path) for path in INPUTS},
        "object": {"sha256": sha256(args.output), "bytes": args.output.stat().st_size},
    }
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{args.output}: {manifest['object']['bytes']} bytes {manifest['object']['sha256']}")
    print(args.manifest)


if __name__ == "__main__":
    main()
