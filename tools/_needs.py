#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Explicit test requirements for the public tree (the test tiers in docs/RELEASE.md).

Some tests read data this repository does not ship: private evidence (raw captures, grading
receipts), oracle case pools and tables generated from your own SDK, or SDK-derived retail
data. Each such test is listed in NEEDS below with the files it reads. When a listed file is
missing, the test is SKIPPED with the tier and the reason; when the files are present it runs
unchanged. Nothing here catches exceptions: a test whose data is present and that fails, fails.

Tiers: 2 = ESP-IDF v6.1.1 and its toolchain (and data regenerated from them);
3 = generated oracle pools and tables; 4 = private evidence or hardware (never published).

Each listed test module calls guard_module(__name__) at the top and apply(globals()) at the end;
tools/test_needs_table.py checks that every entry names a real module, class and test.
"""
import glob
from importlib.util import find_spec
import os
import shutil
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

KINDS = {
    "simplicity": (2, "pinned Simplicity SDK (SIMPLICITY_SDK_PATH), Arm GNU tools, pyelftools and Unicorn"),
    "armemu": (2, "Arm GNU tools, pyelftools and Unicorn (no SDK)"),
    "sdk": (2, "ESP-IDF v6.1.1 (IDF_PATH) with riscv32-esp-elf-gcc on PATH"),
    "uv": (2, "uv on PATH (runs a PEP 723 script with pinned pyelftools/unicorn)"),
    "romelf": (2, "the ESP32-C3 ROM ELF from esp-rom-elfs (ESP-IDF's install.sh installs it; ESP_ROM_ELF_DIR)"),
    "clippy": (2, "the pinned Rust toolchain's clippy component (rustup component add clippy --toolchain 1.100.1; "
                  "rust-toolchain.toml keeps the minimal profile because its hash is in every Rust receipt)"),
    "sdkgen": (2, "retail data regenerated from your SDK by targets/esp32c3/gen/regen-data.py"),
    "pools": (3, "generated oracle pools/tables (oracle/regenerate-cases.py and the generators named in "
                 "oracle/README.md)"),
    "private": (4, "unpublished evidence (raw captures, receipts or grading logs)"),
}

CALLEEARGS = ["oracle/rv32/calleeargs_live.json"]
BTDM_ARGS = ["oracle/rv32/calleeargs_btdm.json"]
ROM_EXEC = ["tools/rom-survey/rom_exec.json"]
ROM_TABLES = ["tools/rom-survey/rom_tables.json"]
BLE_MESH_POOL = ["oracle/rv32/ble_mesh_cases/*.json"]
GEN_DATA = ["targets/esp32c3/gen/data/*.c"]

# module -> [(selector, kind, [paths or globs relative to the repository root])]
# selector: "*" (whole module), "Class" or "Class.test_method".
NEEDS = {
    # The libnet80211 plan lists the SDK-regenerated libnet80211 data sources (tools/c3_net80211.py).
    "test_c3_net80211": [(test, "sdkgen", ["targets/esp32c3/gen/data/libnet80211_*.c"]) for test in (
        "Net80211PlanTest.test_real_plan_partitions_all_bodies",
        "Net80211PlanTest.test_c_mode_is_a_complete_c_bridge",
        "Net80211PlanTest.test_cmake_records_hash_bearing_rust_objects")],
    "test_efr32mg21": [("SimplicityParity", "simplicity", []), ("EngineFidelity", "armemu", [])],
    "test_linked_check": [("LinkedFirmware", "armemu", [])],
    "test_ble_flash_altfill": [("FocusedEvidence", "private", ["evidence/blemesh-flash-altfill-01/focused.json"]),
                               ("Exemptions", "romelf", [])],
    "test_btdm_flash_auto_seeds": [("Pass2Choices.test_discovery_refinds_the_hand_seeds", "romelf", [])],
    "test_w59_osi_arity": [("OsiArity", "romelf", [])],
    # tests evidence/search-btapp/mesh_streams.py, which is not published (its case file now is)
    "test_mesh_streams": [("MeshStreams", "private", ["evidence/search-btapp/mesh_streams.py"])],
    "test_btdm_world": [("*", "sdk", []), ("*", "romelf", [])],
    "test_dead_writers": [("*", "sdk", [])],
    "test_amsdu_helper_model": [("*", "sdk", []), ("*", "uv", [])],
    "test_wave49_touch_glob": [("*", "sdk", []), ("*", "uv", [])],
    "test_caller_domain": [("*", "uv", [])],
    "test_regdomain_model": [("AgainstEspIdf", "sdk", [])],
    "test_phy_arg_domain": [("Regenerate", "sdk", [])],
    "test_rom_real": [("*", "pools", ROM_EXEC)],
    "test_archive_out": [("ArchiveTable.test_rows", "private", ["evidence/archive-out-*"])],
    "test_ble_mesh_generic_labels": [("GenericLabels.test_labelled_cases_listed_and_compared", "pools",
                                      BLE_MESH_POOL + CALLEEARGS)],
    "test_case_indep": [("CaseIndependence", "pools", CALLEEARGS)],
    "test_claims_audit": [("RepositoryLedger.test_claims_match_the_committed_evidence", "private",
                           ["evidence/ledger-truth-02/captures.json"])],
    "test_data_verify": [("LedgerTest.test_rows_are_data_rows_with_sources", "sdkgen", GEN_DATA)],
    "test_mutation_sweep": [("MutationSweepTest.test_verifier_fingerprint_closes_over_pass_modules_and_target_cases",
                             "pools", ["oracle/rv32/ble_mesh_cases/is_busy.json"])],
    "test_power_calib": [(f"{t}", "private", p) for t, p in [
        ("Parsing.test_nominal_model_matches_board", ["tools/fixtures/power-trace-02/smoke-k6b-pwr.log"]),
        ("Scoring.test_mesh_run", ["tools/fixtures/power-trace-03"]),
        ("Scoring.test_ours_matches_retail", ["tools/fixtures/power-score-01/runs"]),
        ("Scoring.test_power_save_none_is_worse_than_min_modem", ["tools/fixtures/power-score-01/runs"]),
        ("Scoring.test_pwr_only_fixture_cannot_score", ["tools/fixtures/power-trace-02/smoke-k6b-pwr.log"]),
        ("Scoring.test_throughput_regression_blocks_the_score", ["tools/fixtures/power-score-01/runs"])]],
    "test_progress_metrics": [(f"ProgressMetricsTest.{t}", "private", ["tools/fixtures/getter-model-trial/receipt.json"])
                              for t in ("test_conflicting_request_ids_fail_with_file_and_line",
                                        "test_first_verdict_survives_aliases_retries_and_unscored_spend",
                                        "test_getter_trial_has_one_calibration_body_and_three_model_attempts")],
    "test_reach_receipts": [(f"RepositoryLedger.{t}", "private", ["evidence/candidates-03"]) for t in
                            ("test_every_whole_entry_has_a_valid_reach_receipt",
                             "test_receipts_match_the_committed_evidence")],
    "test_regress_archive": [("EmptySelection.test_pattern_selecting_nothing_fails", "uv", [])],
    # Replays each witness on the pinned retail archive and the rebuilt graded Rust object.
    # The oracle machines also read the generated call-argument table (tier 3), as grading does.
    "test_c3_rust_divergences": [("DivergenceReplay", "sdk", []), ("DivergenceReplay", "uv", []),
                                 ("DivergenceReplay", "pools", CALLEEARGS)],
    # Runs clippy-driver once per Rust port and holds the counts to clippy-baseline.json.
    "test_rust_clippy_audit": [("Sweep", "clippy", [])],
    # Compiles the scan-queue bodies with and without ESP-IDF's OSI header and compares the code.
    "test_scan_queue_abi": [("*", "sdk", [])],
    "test_ret64": [("HighWordMustFail", "pools", CALLEEARGS + BTDM_ARGS)],
    "test_rom_equiv": [("RomEquivTest.test_exact_high_slot_exposes_archive_only_hook", "pools", ROM_TABLES),
                       ("RomEquivTest.test_fixture_matches_the_bodies", "private", ["evidence/rom-equiv-01/pairs.json"])],
    "test_rom_override": [
        ("RomOverrideTest.test_ledger_marks_every_body_a_normal_link_never_runs", "private",
         ["evidence/rom-override-01/reached.json"]),
        ("RomOverrideTest.test_rom_equiv_triage03_accounts_for_every_pair", "private", ["evidence/rom-equiv-01/pairs.json"]),
        ("RomOverrideTest.test_rom_equiv_triage03_is_complete", "private", ["evidence/rom-equiv-triage-04/pairs-read.json"]),
        ("RomOverrideTest.test_rom_equiv_triage04_reads_every_pending_pair", "private",
         ["evidence/rom-equiv-triage-04/pairs-read.json"])],
    "test_rom_tables_net80211": [("Net80211FuncsSlots", "pools", ROM_TABLES)],
    "test_seqdiff": [("InjectedStatefulBug", "pools", CALLEEARGS + ROM_EXEC),
                     ("InjectedStatefulBug.test_canonical_softap_lifecycle_runs_without_skips", "sdkgen", GEN_DATA),
                     ("WapiFragmentState", "pools", CALLEEARGS),
                     ("EspNowLifecycle", "pools", CALLEEARGS),
                     ("CoListTail", "pools", BTDM_ARGS + CALLEEARGS),
                     ("SequenceRegressions", "private", ["tools/seqdiff/results/round3/regressions.json"])],
    "test_verify_allocblk": [("RetailStores38Bytes.test_committed_disassembly", "private", ["evidence/verifier-audit-02/allocblk"]),
                             ("VerifiersAlreadyCompareTheBlock", "private", ["evidence/verifier-audit-02/allocblk"])],
    "test_verify_altfill": [("Evidence", "private", ["evidence/verifier-altfill-01/results"])],
    "test_verify_ble_mesh_strict": [("StrictLogModel", "pools", BLE_MESH_POOL + CALLEEARGS)],
    "test_verify_calleeargs": [("ClassBEvidence", "private", ["evidence/verifier-audit-01/results/calleeargs"]),
                               ("Fresh", "pools", CALLEEARGS + ["oracle/rv32/calleeargs_slots.json"])],
    "test_verify_calleeargs_dropped": [("Evidence", "private", ["evidence/verifier-audit-01/results/calleeargs"]),
                                       ("Fresh", "pools", BTDM_ARGS)],
    "test_verify_callmem": [("ClassAEvidence", "private", ["evidence/verifier-audit-01/results/callmem"])],
    "test_verify_degenerate_btlld": [(c, "private", ["evidence/verifier-audit-02/results-btlld"])
                                     for c in ("Fixtures", "StreamIdentity", "Evidence")],
    "test_verify_degenerate_r1r4": [(c, "private", ["evidence/verifier-audit-02/results-r1r4"])
                                    for c in ("StreamIdentity", "Evidence")],
    "test_verify_flash_reset": [("FlashReset.test_evidence", "private", ["evidence/verifier-audit-02/flash-reset"]),
                                ("FlashReset.test_run_zeroes_wide_region_first", "sdk", [])],
    "test_verify_flash_stack": [("FlashCallerFrame", "sdk", [])],
    "test_verify_gret": [("OffPath.test_sites_return_old_word", "uv", []),
                         ("Verify.test_mutant_evidence", "private", ["evidence/verifier-audit-01/results/g"])],
    "test_verify_hiword": [("ClassHEvidence", "private", ["evidence/verifier-audit-01/results/hiword"])],
    "test_verify_imgref": [("ClassDEvidence", "private", ["evidence/verifier-audit-01/results/imgref"])],
    "test_verify_mmio_loads": [("E1Evidence", "private", ["evidence/verifier-tighten-01/results"]),
                               ("MmioLoadTrace.test_r5_fails_both_modes_and_survives_main", "private",
                                ["evidence/verifier-audit-02/results-r5"])],
    "test_verify_mmiow": [("ClassKEvidence", "private", ["evidence/verifier-audit-01/results/mmiow"])],
    "test_verify_spmem": [("ClassCEvidence", "private", ["evidence/verifier-audit-01/results/spmem"])],
    "test_verify_widemem": [("ClassLEvidence", "private", ["evidence/verifier-audit-01/results/widemem"])],
    "test_wave49_crc8": [("Crc8Model.test_rom_esp_crc8_is_executable", "pools", ROM_EXEC)],
    "test_wave49_domain": [("VerifierAccounting", "pools", CALLEEARGS)],
    "test_wave58_layout": [("ResolverLiteralsReadable", "pools", CALLEEARGS)],
}


def rom_elf(name="esp32c3_rev3_rom.elf"):
    """Where oracle/rv32/btdm_live_args.py looks: ESP_ROM_ELF_DIR, then $IDF_TOOLS_PATH and ~/.espressif."""
    found = [Path(os.environ["ESP_ROM_ELF_DIR"]) / name] if os.environ.get("ESP_ROM_ELF_DIR") else []
    for tools in (os.environ.get("IDF_TOOLS_PATH"), str(Path.home() / ".espressif")):
        if tools:
            found += sorted((Path(tools) / "tools/esp-rom-elfs").glob(f"*/{name}"), reverse=True)
    return next((p for p in found if p.is_file()), None)


def _present(pattern):
    if any(c in pattern for c in "*?["):
        return bool(glob.glob(str(REPO / pattern)))
    return (REPO / pattern).exists()


def missing(kind, paths):
    """What is absent for this requirement, or None if it is satisfied."""
    if kind == "sdk":
        idf = os.environ.get("IDF_PATH")
        if not idf or not Path(idf).is_dir():
            return "IDF_PATH"
        if not shutil.which("riscv32-esp-elf-gcc"):
            return "riscv32-esp-elf-gcc"
        return None
    if kind == "simplicity":
        sdk = os.environ.get("SIMPLICITY_SDK_PATH")
        if not sdk or not Path(sdk).is_dir():
            return "SIMPLICITY_SDK_PATH"
        tools = (tool for tool in ("arm-none-eabi-ar", "arm-none-eabi-gcc", "arm-none-eabi-ld",
                                   "arm-none-eabi-objcopy") if not shutil.which(tool))
        packages = (name for name in ("elftools", "unicorn") if find_spec(name) is None)
        return ", ".join((*tools, *packages)) or None
    if kind == "armemu":
        tools = (tool for tool in ("arm-none-eabi-gcc", "arm-none-eabi-objdump") if not shutil.which(tool))
        packages = (name for name in ("elftools", "unicorn") if find_spec(name) is None)
        return ", ".join((*tools, *packages)) or None
    if kind == "uv":
        return None if shutil.which("uv") else "uv"
    if kind == "romelf":
        return None if rom_elf() else "esp32c3_rev3_rom.elf (esp-rom-elfs)"
    if kind == "clippy":
        # rustup resolves the toolchain from targets/esp32c3/rust/rust-toolchain.toml
        if not shutil.which("rustup"):
            return "rustup"
        found = subprocess.run(["rustup", "which", "clippy-driver"], cwd=REPO / "targets/esp32c3/rust",
                               capture_output=True, text=True)
        return None if found.returncode == 0 else "clippy-driver for the pinned toolchain"
    gone = [p for p in paths if not _present(p)]
    return ", ".join(gone) if gone else None


def reason(kind, what):
    tier, why = KINDS[kind]
    return f"tier {tier}: needs {why}; missing: {what}"


def guard_module(name):
    """Skip the whole module (at import, before it reads anything) when a '*' requirement is unmet."""
    for selector, kind, paths in NEEDS.get(name, ()):
        if selector == "*":
            what = missing(kind, paths)
            if what:
                raise unittest.SkipTest(reason(kind, what))


def apply(namespace):
    """Mark the listed classes and tests of this module skipped when their data is absent."""
    for selector, kind, paths in NEEDS.get(namespace["__name__"], ()):
        if selector == "*":
            continue
        what = missing(kind, paths)
        cls_name, _, test = selector.partition(".")
        cls = namespace[cls_name]               # KeyError here means the table is stale: fail loudly
        if test and not callable(getattr(cls, test)):
            raise TypeError(f"{selector} is not a test")
        if not what:
            continue
        skip = unittest.skip(reason(kind, what))
        if test:
            setattr(cls, test, skip(getattr(cls, test)))
        else:
            namespace[cls_name] = skip(cls)
