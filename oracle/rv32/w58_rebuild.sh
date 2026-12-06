# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
cd "$(dirname "$0")/../.."
rm -f oracle/rv32/wave58_cases.json
python3 -B oracle/rv32/w58_manual.py local/w58manual >/dev/null
python3 -B oracle/rv32/w58_merge.py local/w58fuzz/*.json $(ls local/w58fuzz2/*.json 2>/dev/null) local/w58manual/*.json
uv run -q --no-project --with pyelftools==0.33 --with unicorn==2.1.4 python -B oracle/rv32/w58_filter.py "$@"
