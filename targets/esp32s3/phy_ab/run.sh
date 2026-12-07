#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Run bench/app-ab/run_ab.py on one S3 rig of this host, with the rig's settings from
# ~/.local/share/c3-boardq/rigs.json (port, AP interface, channel, SSID, BSSID, python, AP power)
# and its PSK from rigs/<rig>/psk.env (environment only, never the command line).
#
#   run.sh RIG OUT_DIR [run_ab.py arguments ...]
#
# e.g. run.sh s3-board-a ~/scratch/phy-ab/smoke --image retail=IMG/retail.bin --rounds 1 --hello 20 --blob 2 --echo 5
set -euo pipefail
rig=$1; out=$2; shift 2
home=${BOARDQ_HOME:-$HOME/.local/share/c3-boardq}
repo=$(cd "$(dirname "$0")/../../.." && pwd)
eval "$(python3 - "$home/rigs.json" "$rig" <<'EOF'
import json, shlex, sys
rigs = {r["name"]: r for r in json.load(open(sys.argv[1]))["rigs"]}
r = rigs[sys.argv[2]]
if r.get("chip") != "esp32s3" or r["channel"] == 11:
    sys.exit(f"{sys.argv[2]}: not an S3 rig off channel 11")
for key in ("port", "interface", "channel", "ssid", "bssid", "python"):
    print(f"{key}={shlex.quote(str(r[key]))}")
EOF
)"
set +x
source "$home/rigs/$rig/psk.env"
export C3_AP_PSK
exec "$python" -B "$repo/bench/app-ab/run_ab.py" --chip esp32s3 --port "$port" --interface "$interface" \
    --channel "$channel" --ssid "$ssid" --bssid "$bssid" --security wpa2 --output "$out" "$@"
