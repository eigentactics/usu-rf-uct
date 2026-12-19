# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
	.option nopic
	.text
	.globl sc_bad_timer_cb
sc_bad_timer_cb:             # planted: clears list head from a timer callback (non-IPC)
	lui a5,%hi(pAPListHead)
	sw zero,%lo(pAPListHead)(a5)
	ret
	.globl sc_arm_bad_timer
sc_arm_bad_timer:            # registers the callback with the osi timer (setfn), not via IPC
	lui a5,%hi(g_osi_funcs_p)
	lw a5,%lo(g_osi_funcs_p)(a5)
	lw a5,236(a5)
	lui a1,%hi(sc_bad_timer_cb)
	addi a1,a1,%lo(sc_bad_timer_cb)
	jr a5
	.globl esp_smartconfig_get_type_bad
esp_smartconfig_get_type_bad: # planted: public-style API storing 0 to pCHListHead via held address
	lui a4,%hi(pCHListHead)
	addi a4,a4,%lo(pCHListHead)
	sw zero,0(a4)
	ret
