#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the RV32 verifier accepts objects without changing its C build."""

import importlib.util
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "oracle/rv32/candidate_input.py"
SPEC = importlib.util.spec_from_file_location("rv32_candidate_input", MODULE)
candidate_input = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(candidate_input)


def relocatable(machine=candidate_input.EM_RISCV, elf_type=candidate_input.ET_REL):
    data = bytearray(52)
    data[:6] = b"\x7fELF\x01\x01"
    data[6] = 1
    struct.pack_into("<HHI", data, 16, elf_type, machine, 1)
    return bytes(data)


class ObjectCandidate(unittest.TestCase):
    def test_c_command_is_the_historical_command_byte_for_byte(self):
        source = ROOT / "candidate.c"
        actual = candidate_input.c_compile_command(
            lambda name: f"riscv32-esp-elf-{name}", source, strict_logs=True)
        self.assertEqual(actual, [
            "riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-Os",
            "-msmall-data-limit=0", "-ffreestanding", "-fno-common",
            "-ffunction-sections", "-fdata-sections", "-g",
            "-c", source.resolve(), "-o", "candidate.o",
        ])

    def test_riscv_relocatable_is_copied_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.o"
            destination = Path(tmp) / "candidate.o"
            source.write_bytes(relocatable())
            candidate_input.install_relocatable(source, destination)
            self.assertEqual(destination.read_bytes(), source.read_bytes())

    def test_non_relocatable_and_wrong_machine_are_refused(self):
        for data, message in (
            (relocatable(elf_type=2), "relocatable"),
            (relocatable(machine=40), "RISC-V"),
            (b"not an elf", "ELF"),
        ):
            with self.subTest(message=message), tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "input.o"
                source.write_bytes(data)
                with self.assertRaisesRegex(ValueError, message):
                    candidate_input.install_relocatable(source, Path(tmp) / "candidate.o")

    def test_rust_manifest_binds_every_input_and_the_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "port/src/lib.rs": b"#![no_std]\n",
                "port/Cargo.toml": b"[package]\n",
                "port/Cargo.lock": b"version = 4\n",
                "port/rust-toolchain.toml": b"[toolchain]\n",
            }
            for name, data in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            obj = root / "candidate.o"
            obj.write_bytes(relocatable())
            manifest = root / "build.json"
            content = {
                "schema": candidate_input.RUST_SCHEMA,
                "function": "example",
                "trace": False,
                "target": candidate_input.RUST_TARGET,
                "rustc_vV": "rustc 1.100.1 (example 2026-01-01)\ncommit-hash: example\n",
                "inputs": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
                "object": {"sha256": hashlib.sha256(obj.read_bytes()).hexdigest(),
                           "bytes": obj.stat().st_size},
            }
            manifest.write_text(json.dumps(content))
            self.assertEqual(candidate_input.validate_rust_manifest(manifest, obj, root, "example"), content)

            (root / "port/src/lib.rs").write_bytes(b"changed\n")
            with self.assertRaisesRegex(ValueError, "input hash mismatch"):
                candidate_input.validate_rust_manifest(manifest, obj, root)

            (root / "port/src/lib.rs").write_bytes(files["port/src/lib.rs"])
            content["trace"] = True
            manifest.write_text(json.dumps(content))
            with self.assertRaisesRegex(ValueError, "untraced oracle object"):
                candidate_input.validate_rust_manifest(manifest, obj, root)

    def test_rust_manifest_rejects_an_unbound_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            obj = root / "candidate.o"
            obj.write_bytes(relocatable())
            manifest = root / "build.json"
            manifest.write_text(json.dumps({
                "schema": candidate_input.RUST_SCHEMA,
                "function": "example",
                "trace": False,
                "target": candidate_input.RUST_TARGET,
                "rustc_vV": "rustc 1.100.1\ncommit-hash: example\n",
                "inputs": {},
                "object": {"sha256": "0" * 64, "bytes": 0},
            }))
            with self.assertRaisesRegex(ValueError, "inputs"):
                candidate_input.validate_rust_manifest(manifest, obj, root)


if __name__ == "__main__":
    unittest.main()
