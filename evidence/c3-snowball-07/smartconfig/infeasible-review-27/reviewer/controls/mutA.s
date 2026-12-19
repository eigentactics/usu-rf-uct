# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
	.option nopic
	.text
	.globl bad_set_chan_raw
bad_set_chan_raw:            # planted: raw store of channel into wDevCtrl+44, no range check
	lui a5,%hi(wDevCtrl)
	addi a5,a5,%lo(wDevCtrl)
	sb a0,44(a5)
	ret
	.globl chm_set_current_channel_noguard
chm_set_current_channel_noguard:   # planted: chm_set_current_channel copy with 1..14 guard removed
	addi sp,sp,-16
	sw ra,12(sp)
	call ic_set_current_channel
	lw ra,12(sp)
	addi sp,sp,16
	ret
