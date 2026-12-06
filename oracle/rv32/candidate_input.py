#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Candidate-input helpers shared by the RV32 verifier and its tier-1 tests."""

import hashlib
import json
import struct
from pathlib import Path


ELFCLASS32 = 1
ELFDATA2LSB = 1
ET_REL = 1
EM_RISCV = 243
RUST_SCHEMA = "usu-c3-rust-object/1"
RUST_TARGET = "riscv32imc-unknown-none-elf"
RUST_REQUIRED_INPUTS = frozenset({
    "Cargo.toml", "Cargo.lock", "rust-toolchain.toml",
})


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def c_compile_command(tool, candidate, strict_logs=False):
    """Return the verifier's historical C compile command byte for byte."""
    return [
        tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os",
        "-msmall-data-limit=0", "-ffreestanding", "-fno-common",
        "-ffunction-sections", "-fdata-sections",
        *(["-g"] if strict_logs else []),
        "-c", Path(candidate).resolve(), "-o", "candidate.o",
    ]


def install_relocatable(source, destination):
    """Validate and copy a 32-bit little-endian RISC-V ET_REL candidate."""
    data = Path(source).read_bytes()
    if len(data) < 52 or data[:4] != b"\x7fELF":
        raise ValueError("candidate object is not an ELF file")
    if data[4] != ELFCLASS32 or data[5] != ELFDATA2LSB:
        raise ValueError("candidate object must be 32-bit little-endian ELF")
    elf_type, machine = struct.unpack_from("<HH", data, 16)
    if elf_type != ET_REL:
        raise ValueError("candidate object must be relocatable ELF (ET_REL)")
    if machine != EM_RISCV:
        raise ValueError("candidate object must target RISC-V")
    Path(destination).write_bytes(data)


def validate_rust_manifest(manifest_path, object_path, repo, expected_function=None):
    """Validate and return the complete build binding for a Rust object candidate."""
    manifest_path, object_path, repo = map(Path, (manifest_path, object_path, repo))
    manifest = json.loads(manifest_path.read_text())
    if not isinstance(manifest, dict) or manifest.get("schema") != RUST_SCHEMA:
        raise ValueError(f"candidate manifest schema must be {RUST_SCHEMA}")
    if not isinstance(manifest.get("function"), str) or not manifest["function"]:
        raise ValueError("candidate manifest must name its function")
    if expected_function is not None and manifest["function"] != expected_function:
        raise ValueError("candidate manifest function does not match the graded body")
    if manifest.get("trace") is not False:
        raise ValueError("candidate manifest must describe an untraced oracle object")
    if manifest.get("target") != RUST_TARGET:
        raise ValueError(f"candidate manifest target must be {RUST_TARGET}")
    rustc = manifest.get("rustc_vV")
    if not isinstance(rustc, str) or not rustc.startswith("rustc ") or "\ncommit-hash: " not in rustc:
        raise ValueError("candidate manifest must contain exact rustc -vV output")

    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError("candidate manifest inputs must be a non-empty object")
    names = {Path(name).name for name in inputs}
    if not RUST_REQUIRED_INPUTS <= names or not any(name.endswith(".rs") for name in inputs):
        raise ValueError("candidate manifest must bind Rust source, Cargo files, and rust-toolchain.toml")
    root = repo.resolve()
    for name, digest in inputs.items():
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"candidate manifest input is not a repository-relative path: {name}")
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            raise ValueError(f"candidate manifest input escapes repository: {name}")
        if not isinstance(digest, str) or sha256(resolved) != digest:
            raise ValueError(f"candidate manifest input hash mismatch: {name}")

    obj = manifest.get("object")
    if not isinstance(obj, dict) or set(obj) != {"sha256", "bytes"}:
        raise ValueError("candidate manifest object must contain sha256 and bytes")
    if obj["sha256"] != sha256(object_path) or obj["bytes"] != object_path.stat().st_size:
        raise ValueError("candidate manifest object does not match the graded object")
    return manifest
