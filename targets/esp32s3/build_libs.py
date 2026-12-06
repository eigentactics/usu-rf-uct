#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build 100% pure-C libcore.a, libnet80211.a, and libpp.a for ESP32-S3 (Xtensa LX7).

Uses baseline/ unmodified and prefers targets/esp32s3/overrides/{libnet80211,libpp}/*.c
for the 4 remaining S3-specific replacements (60 of the original 66 were upstreamed to
main in a24b3098 / 0a665ea4; 2 more were dropped in the 2026-12-03 rebase because
baseline already carries an S3 branch for them).

Ledger sources at targets/esp32c3/baseline/main/*.c (scan-queue ownership: check_bss_queue,
clear_bss_queue, scan_record, ...) include ESP-IDF headers; the C3 build compiles them
inside the IDF main component. Pass --idf-build with a configured esp32s3 app build dir
so they get that build's IDF include paths, platform defines and toolchain flags.
"""
import argparse, concurrent.futures, json, os, pathlib, shlex, subprocess, sys

WANTED = ("libcore.a", "libnet80211.a", "libpp.a")
DATA_HELPERS = {
    "libnet80211.a": [
        "ieee80211_action_tables", "cnx_owe_resync_data", "ftm_parse_data", "hostap_deliver_data",
        "ieee80211_action_vendor_data", "ieee80211_api_data", "ieee80211_crypto_cipher_data",
        "ieee80211_debug_data", "ieee80211_deliver_data", "ieee80211_encap_keep_alive_data",
        "ieee80211_encap_null_data", "ieee80211_ftm_data", "ieee80211_hostap_data",
        "ieee80211_ht_data", "ieee80211_ioctl_data", "ieee80211_nvs_data",
        "ieee80211_output_data", "ieee80211_scan_data", "ieee80211_sta_data",
        "ieee80211_supplicant_igtk_data", "ieee80211_timer_data", "misc_nvs_data",
        "sta_get_owe_data", "wl_cnx_data", "wl_offchan_data",
    ],
    "libpp.a": [
        "esf_buf_data", "hal_mac_data", "hal_tsf_data", "if_hwctrl_data", "lmac_data",
        "pm_beacon_offset_data", "pm_data", "pp_data", "pp_debug_data", "pp_timer_data",
        "trc_data", "wdev_data", "wDev_record_ftm_data",
    ],
}


def ledger_sources(repo):
    ledger = json.loads((repo / "ledger/esp32c3.json").read_text())
    default = ledger.get("archive", {}).get("name", "libnet80211.a")
    entries = ledger["entries"] if isinstance(ledger.get("entries"), dict) else {}
    data = ledger.get("data_entries", {})
    out = {a: [] for a in WANTED}
    seen = set()
    for name, e in [*entries.items(), *data.items()]:
        archive = os.path.basename(e.get("archive") or default)
        src = e.get("source") or f"targets/esp32c3/baseline/main/rate_helpers/{name.replace('.', '_')}.c"
        if archive not in out or not src or src in seen:
            continue
        seen.add(src)
        out[archive].append(repo / src)
    for archive, names in DATA_HELPERS.items():
        for name in names:
            src = f"targets/esp32c3/baseline/main/rate_helpers/{name}.c"
            if src not in seen:
                seen.add(src)
                out[archive].append(repo / src)
    return out


def sources_for(repo, archive, ledger_srcs):
    prefix = archive[:-2]
    ovr_dir = repo / "targets/esp32s3/overrides" / prefix
    ovr = {p.name: p for p in ovr_dir.glob("*.c")} if ovr_dir.exists() else {}
    seen, srcs = set(), []
    for p in ledger_srcs:
        if p.name in seen or not p.exists():
            continue
        seen.add(p.name)
        srcs.append(ovr.get(p.name, p))
    data_dir = repo / "targets/esp32c3/gen/data"
    for p in sorted(data_dir.glob("*.c")) if data_dir.exists() else []:
        if p.name.startswith(prefix) or (prefix == "libnet80211" and p.name.startswith("ieee80211_")):
            if p.name not in seen:
                seen.add(p.name)
                srcs.append(p)
    for name, p in sorted(ovr.items()):
        if name not in seen:
            seen.add(name)
            srcs.append(p)
    return srcs


def idf_flags(build_dir):
    """IDF flags of the app's main component, from <build_dir>/compile_commands.json."""
    bdir = pathlib.Path(build_dir).resolve()
    entries = json.loads((bdir / "compile_commands.json").read_text())
    entry = next((e for e in entries if "/main/" in e["file"] and e["file"].endswith(".c")), None)
    if entry is None:
        sys.exit(f"no main-component C entry in {bdir}/compile_commands.json")
    toks = shlex.split(entry["command"]) if "command" in entry else entry["arguments"]
    app_dir = str(bdir.parent)
    flags = []
    for t in toks:
        if t.startswith("@") or t.startswith("-std=") or t == "-fstrict-volatile-bitfields":
            flags.append(t)        # toolchain/cflags response file, C standard
        elif t.startswith("-D") and t[2:].startswith(("ESP_", "IDF_", "SOC_", "_")):
            flags.append(t)        # IDF platform defines only, not the app's own
        elif t.startswith("-I") and not t[2:].startswith(app_dir):
            flags.append(t)        # IDF component include dirs
    flags.append(f"-I{bdir / 'config'}")
    return flags


def main():
    default_repo = pathlib.Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(default_repo / "local/s3-build"))
    ap.add_argument("--repo", default=str(default_repo))
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("--idf-build", help="configured esp32s3 app build dir (after idf.py build)")
    args = ap.parse_args()
    repo = pathlib.Path(args.repo).resolve()
    out = pathlib.Path(args.out).resolve()
    cc = os.environ.get("S3_CC", "xtensa-esp32s3-elf-gcc")
    ar = os.environ.get("S3_AR", "xtensa-esp32s3-elf-ar")
    cflags = [
        "-Os", "-g", "-ffunction-sections", "-fdata-sections", "-mlongcalls",
        f"-I{repo}/targets/esp32c3/baseline/main/include",
        f"-I{repo}/targets/esp32c3/baseline/main/rate_helpers",
    ]
    per_archive = ledger_sources(repo)
    shallow = [p for ps in per_archive.values() for p in ps if p.parent == repo / "targets/esp32c3/baseline/main"]
    if shallow and not args.idf_build:
        sys.exit(f"{len(shallow)} ledger sources under targets/esp32c3/baseline/main/ need ESP-IDF headers: "
                 "pass --idf-build <esp32s3 app build dir>")
    idf_cflags = idf_flags(args.idf_build) if shallow else []
    for archive in WANTED:
        prefix = archive[:-2]
        srcs = sources_for(repo, archive, per_archive[archive])
        obj_dir = out / prefix / "obj"
        obj_dir.mkdir(parents=True, exist_ok=True)

        def compile_one(src):
            obj = obj_dir / f"{prefix}__{src.stem}.o"
            if not obj.exists() or obj.stat().st_mtime < src.stat().st_mtime:
                extra = []
                if src.parent == repo / "targets/esp32c3/baseline/main":
                    extra = [*idf_cflags, f"-I{repo}/targets/esp32c3/baseline/main"]
                subprocess.check_call([cc, *cflags, *extra, "-w", "-c", str(src), "-o", str(obj)])
            return obj

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.j) as ex:
            objs = list(ex.map(compile_one, srcs))
        lib = out / archive
        lib.unlink(missing_ok=True)
        subprocess.check_call([ar, "rcs", str(lib), *map(str, objs)])
        print(f"Built {lib} ({len(objs)} objects)")


if __name__ == "__main__":
    sys.exit(main())
