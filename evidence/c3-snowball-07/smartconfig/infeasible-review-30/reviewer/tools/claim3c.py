# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claim3 import check, mutate, text
check(mutate(text, 0x39c, 'lbu\ta5,52(s3)'), 'CONTROL-c off-by-one reload of ssid[1] at 0x39c only')
check(mutate(text, 0x4d2, 'lbu\ta4,52(s0)'), 'CONTROL-d off-by-one reload of ssid[1] at 0x4d2 only')
