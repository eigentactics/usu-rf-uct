#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch import patch
# The reviewer directory (members*/ and controls/ as in REGENERATE.md); was the reviewer's scratch copy.
R = os.environ.get('REVIEW_DIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HI20, LO12_I, LO12_S = 26, 27, 28
# M1: copy of sc_set_state turned into an anchor-only store of 1 to g_change_ap:
#   0x2 mul a1,a1,a4 -> li a0,1 (0x00100513); 0x6 lui a5,%hi(.LANCHOR3); 0xa sb a0,%lo(.LANCHOR3)(a5) (0x00a78023)
patch(f'{R}/members/sc_esptouch_v2.o', f'{R}/controls/M1/sc_esptouch_v2.o', '.text.sc_set_state',
      [(0x2, (0x00100513).to_bytes(4, 'little')), (0xa, (0x00a78023).to_bytes(4, 'little'))],
      [(0x6, HI20, HI20, '.LANCHOR3'), (0xa, LO12_I, LO12_S, '.LANCHOR3')])
# M2: wifi_crypto_init source changed: c.addi a0,4 (0x0511) -> c.addi a0,8 (0x0521): memcpy source = config+8
patch(f'{R}/members-other/net80211/ieee80211_ioctl.o', f'{R}/controls/M2/ieee80211_ioctl.o', '.text.wifi_crypto_init',
      [(0x0, (0x0521).to_bytes(2, 'little'))], [])
# M3: wpa_crypto_funcs_init source changed: c.mv a1,a0 (0x85aa) -> c.mv a1,sp (0x858a): memcpy source = stack
patch(f'{R}/members-other/net80211/ieee80211_ioctl.o', f'{R}/controls/M3/ieee80211_ioctl.o', '.text.wpa_crypto_funcs_init',
      [(0x6, (0x858a).to_bytes(2, 'little'))], [])
# M4: extra writer of wpa_crypto_funcs through an addr register: mt_set_lmk 0x6a lw s3,16(a5) -> sw s3,16(a5)
patch(f'{R}/members-other/espnow/manatick.o', f'{R}/controls/M4/manatick.o', '.text.mt_set_lmk',
      [(0x6a, (((16 >> 5) << 25) | (19 << 20) | (15 << 15) | (2 << 12) | ((16 & 31) << 7) | 0x23).to_bytes(4, 'little'))], [])
print('ok')
