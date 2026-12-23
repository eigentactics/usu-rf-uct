#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# report extract: run lines, leaky counts, FESC first-site groups, CTX diagnostics
n=$1; o=out.$n.txt; e=err.$n.txt
grep -E "^# (ROM|rom-init|rom-lui-flow)" $e; grep -v "^\s" $e | grep "^# pass" | tail -n 1; grep -E "Elapsed|Maximum resident" $e | sed "s/^\s*//"
grep -E "^(DISPATCH|GUARD)\s" $o
grep -E "^## (leaky|ONLY|CTXNOLEAK)" $o
echo "## FESC atoms: $(grep -c "^FESC" $o)"
echo "# FESC first-site groups:"
awk -F"\t" "\$1==\"FESC\"{print \$3 \"\t\" \$4}" $o | sed "s/, .0x[0-9a-f]*.)//" | sort | uniq -c | sort -rn
grep -E "^(CTXWHY|CTXNOLEAK)\s" $o
