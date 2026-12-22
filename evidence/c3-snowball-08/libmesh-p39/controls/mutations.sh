#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Retail-listing mutation controls for the P-39 census: LST is the listing directory used for the real run
# (run.sh). Each mutant must change the PUSH line in the stated way; M4 (moving the killed store off the
# word) must leave it unchanged.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); LST=$1
P=$HERE/..; EXT=$P/../libnet80211/pointsto/ext/ext_table.json
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fail=0
run() { python3 -B "$P/p39flow.py" --lst "$LST" --osi-arity "$P/osi_arity.json" --ext-table "$EXT" --watch 616:4 \
        --osi-write _queue_recv:1:184 --osi-read _queue_send_to_back:1:184 --osi-read _queue_send_to_front:1:184 "$@" 2>/dev/null | grep '^PUSH'; }
base=$(run); echo "base: $base"
for m in M1 M2 M3 M4; do
    grep "^$m|" "$HERE/mutations.txt" | cut -d'|' -f2- > "$D/$m"
    out=$(run --mutate "$D/$m"); echo "$m: $out"
    case $m in
        M1) [[ $out == *'39,'* ]] && echo "ok   M1 (reselect stores 39): 39 reaches the push" || { echo "FAIL M1"; fail=1; } ;;
        M2|M3) [[ $out == *'X'* ]] && echo "ok   $m: a non-constant value reaches the push" || { echo "FAIL $m"; fail=1; } ;;
        M4) [[ $out == "$base" ]] && echo "ok   M4: unchanged" || { echo "FAIL M4"; fail=1; } ;;
    esac
done
exit $fail
