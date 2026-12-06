/*
 * Reconstructed EFR32xG21 RAIL retained sequencer image loading.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#include <stddef.h>

extern const uint32_t sli_rail_9d07dc039c08503d9a4b04a0473a0ca1;
extern const uint32_t sli_rail_6c7715fcf8a536bb641f7a33742a842f[];
extern void sli_rail_9743c96ef075be688881e5d1e5667476(void);
extern void *copy_sequencer(void *destination, const void *source, size_t bytes) __asm__("memcpy");

void sli_rail_7eef505a2ab2bf9ba8257b9a73e538f4(void)
{
    copy_sequencer((void *)UINT32_C(0xb0000000), sli_rail_6c7715fcf8a536bb641f7a33742a842f,
                   (size_t)sli_rail_9d07dc039c08503d9a4b04a0473a0ca1 * sizeof(uint32_t));
    sli_rail_9743c96ef075be688881e5d1e5667476();
}
