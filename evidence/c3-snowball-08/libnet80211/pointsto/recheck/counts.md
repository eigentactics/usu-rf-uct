<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# pt-recheck one-pass counts (summarize.py counts; tool sha256 below)

| run | vap +312..+315 | vap +324..+327 | node +0..+3 | ebd +4..+7 | ebd +64..+67 | ebd +76..+79 | g_ic+16..+19 | ESC atoms | ESCAPE lines | first escapes |
|---|---|---|---|---|---|---|---|---|---|---|
| types-hist | 786 (718) | 784 (718) | 723 (718) | 1152 (1150) | 1150 (1149) | 1149 (1149) | 767 (665) | 58 | 28 | ebd.eb: ppTxFragmentProc+0x28e store-through-untracked; g_ic: ieee80211_crypto_decap+0x9e indirect-unresolved; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| types-mut | 786 (718) | 784 (718) | 723 (718) | 1152 (1150) | 1150 (1149) | 1149 (1149) | 767 (665) | 58 | 28 | ebd.eb: ppTxFragmentProc+0x28e store-through-untracked; g_ic: ieee80211_crypto_decap+0x9e indirect-unresolved; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| types-new | 759 (691) | 757 (691) | 696 (691) | 1128 (1126) | 1126 (1125) | 1125 (1125) | 747 (644) | 55 | 28 | ebd.eb: ppTxFragmentProc+0x28e store-through-untracked; g_ic: ieee80211_crypto_decap+0x9e indirect-unresolved; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| index-hist | 711 (642) | 709 (642) | 647 (642) | 898 (896) | 897 (895) | 895 (895) | 523 (470) | 50 | 25 | ebd.eb: pp_attach+0xe6 store-through-untracked; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| index-mut | 711 (642) | 709 (642) | 647 (642) | 898 (896) | 897 (895) | 895 (895) | 523 (470) | 50 | 25 | ebd.eb: pp_attach+0xe6 store-through-untracked; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| index-new | 684 (615) | 682 (615) | 620 (615) | 873 (871) | 872 (870) | 870 (870) | 500 (446) | 47 | 25 | ebd.eb: pp_attach+0xe6 store-through-untracked; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| ppb-mut | 709 (640) | 707 (640) | 645 (640) | 58 (56) | 58 (55) | 55 (55) | 522 (469) | 50 | 25 | ebd.eb: lmacRxDone+0x4003dc52 indirect-unresolved; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| ppb-new | 680 (611) | 678 (611) | 616 (611) | 24 (21) | 23 (20) | 20 (20) | 496 (442) | 47 | 25 | ebd.eb: ppEnqueueRxq+0x400414a0 global-content-escaped; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |
| ppb-new-h0 | 680 (611) | 678 (611) | 616 (611) | 24 (21) | 23 (20) | 20 (20) | 496 (442) | 47 | 25 | ebd.eb: ppEnqueueRxq+0x400414a0 global-content-escaped; g_ic: hostap_input+0x64 spill-to-escaped-stack; node: wifi_create_softap+0x6c field-of-escaped; vap: wifi_create_softap+0x4c global-content-escaped |

e443dde98d05d503c4a1f3d5a0f792350ad5475eed692077593bbc1feee34660  work/hist/ptsto.py
1a86094630bc17627f7db43fd59c7562ab235a685ea254312906db80db25525b  work/new/ptsto.py
39ab319430f6b5115a0f2c9b0855c7a68d85ab173e578da77a16c7271f0fa7ff  work/mut/ptsto.py
