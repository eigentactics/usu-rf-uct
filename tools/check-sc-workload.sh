#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build and audit the smartconfig-station images of C3 snowball 06 (libsmartconfig.a reach,
# evidence/c3-snowball-06).
#
#   tools/check-sc-workload.sh OUT_DIR
#
# Four images of bench/app-ab/apps/smartconfig-station from the same sdkconfig layers:
#   retail   the pinned archives
#   ours     the reconstructed C with libsmartconfig.a left out of the link (C3_ARCHIVE_OUT, until
#            tools/archive-out/archives.json marks it out)
#   cov      ours + C3_COVERAGE over libsmartconfig.a (rom-override/app_coverage.c prints COVER lines)
#   traced   ours + tools/wrap_trace.py trampolines (--first-caller, control phy_11p_set) over
#            TRACE_STEMS: the bodies -finstrument-functions cannot see (naked, top-level asm) and the
#            ones coverage has not caught
# Every image carries the app's radio guard (country 1-6, esp_wifi_set_channel refuses >6, passive
# promiscuous scan on channels 1-6), since it is linked from main/.
#
# Environment: C3_APP_SDKCONFIG (required): SSID, throwaway PSK, CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10,
# CONFIG_APP_SC_PLAN. Run with ESP-IDF sourced, from the repository root.
#
# Each ours image gets link_owners, blob_bytes --require-no-code and --require-out (the archive-out
# list plus libsmartconfig.a), placement_audit and data_verify against the retail ELF; then
# graded_built_audit over both. Writes OUT_DIR/<image>/ and OUT_DIR/image-hashes.txt. Exit 1 on any
# failure.
set -uo pipefail
if [[ $# -ne 1 || -z ${C3_APP_SDKCONFIG:-} ]]; then
    echo "Usage: C3_APP_SDKCONFIG=rig.sdkconfig $0 OUT_DIR" >&2
    exit 2
fi
out=$(realpath -m "$1")
app=bench/app-ab/apps/smartconfig-station
mkdir -p "$out"
failed=()
export C3_ARCHIVE_OUT="${C3_ARCHIVE_OUT:+$C3_ARCHIVE_OUT;}libsmartconfig.a"

build() {  # build DIR ROLES [DEFINES]
    C3_APP_ROLES=$2 C3_APP_DEFINES=${3:-} bench/app-ab/build.sh "$app" "$1" > "$1.log" 2>&1 ||
        { failed+=("build $1"); tail -20 "$1.log" >&2; return 1; }
}

audit() {  # audit OURS_DIR RETAIL_DIR
    local dir=$1 retail=$2
    python3 -B tools/link_owners.py "$dir" --json "$dir/link-owners.json" > "$dir/audit.log" || failed+=("$dir link_owners")
    python3 -B bench/app-ab/blob_bytes.py "$dir" --json "$dir/blob-bytes.json" --require-no-code >> "$dir/audit.log" ||
        failed+=("$dir blob_bytes")
    mapfile -t out_list < <( (python3 -B tools/archive-out/archives.py out-list | tr ';' '\n'; echo libsmartconfig.a) |
        sed '/^$/d' | sort -u)
    python3 -B bench/app-ab/blob_bytes.py "$dir" --require-out "${out_list[@]}" --json "$dir/archive-out.json" \
        >> "$dir/audit.log" || failed+=("$dir archive-out")
    python3 -B tools/placement_audit.py "$dir" --json "$dir/placement.json" >> "$dir/audit.log" || failed+=("$dir placement")
    python3 -B tools/data_verify.py "$dir" --quiet --json "$dir/data-verify.json" --retail "$retail" >> "$dir/audit.log" ||
        failed+=("$dir data_verify")
    audited+=("$dir")
}

trace_stems="KISS_Init_Glob_Diret KISS_Init_Glob_Trans KISS_Init_guide_glob TOUCH_Find_sync_ht40 TOUCH_Init_glob
TOUCH_Init_guide_glob esp_smartconfig_get_rvd_data sc_aes_crypt_init sc_cmp_bssid_crc sc_decode_data sc_get_data_len
sc_get_key sc_init_sniffer_glob sc_restart_switch_channel sc_set_dst_chan sc_set_key sc_system_init_done
sc_try_to_replace_same_pos sc_try_to_sync_pos"

audited=()
if build "$out/s" "retail ours" &&
   build "$out/s-cov" ours "C3_COVERAGE=ON C3_COVERAGE_ARCHIVES=libsmartconfig.a"; then
    audit "$out/s/ours" "$out/s/retail"
    audit "$out/s-cov/ours" "$out/s/retail"
    tr ' ' '\n' <<< "$trace_stems" | sed '/^$/d' > "$out/trace-stems.txt"
    if python3 -B tools/wrap_trace.py --elf "$out/s/ours/c3_diagnostic.elf" --archive libsmartconfig.a \
            --stems "$out/trace-stems.txt" --control phy_11p_set --first-caller --out "$out/s-wrap" > "$out/s-wrap.log" 2>&1; then
        build "$out/s-traced" ours "C3_WRAP_TRACE_DIR=$out/s-wrap" && audit "$out/s-traced/ours" "$out/s/retail"
    else
        failed+=("wrap_trace")
    fi
fi
if [[ ${#audited[@]} != 0 ]]; then
    python3 -B tools/graded_built_audit.py "${audited[@]}" --json "$out/graded-built.json" > "$out/graded-built.txt" 2>&1 ||
        failed+=("graded_built")
fi
: > "$out/image-hashes.txt"
for bin in "$out"/*/*/c3_diagnostic.bin; do
    sha256sum "$bin" "${bin%.bin}.elf" | sed "s#$out/##" >> "$out/image-hashes.txt"
done
if [[ ${#failed[@]} != 0 ]]; then
    printf 'FAIL %s\n' "${failed[@]}" >&2
    exit 1
fi
echo "smartconfig workload images: all audits passed ($out)"
