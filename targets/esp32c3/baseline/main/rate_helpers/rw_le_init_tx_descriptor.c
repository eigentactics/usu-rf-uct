/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The supplied eight-argument prototype omits five incoming stack slots.
 * On RV32 ILP32, arg8 through arg12 occupy offsets 0 through 16 from
 * the entry stack pointer. Both paths read the low halfword of arg12.
 */
uint32_t rw_le_init_tx_descriptor(uint32_t arg0, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3,
                                  uint32_t arg4, uint32_t arg5,
                                  uint32_t arg6, uint32_t arg7,
                                  uint32_t arg8, uint32_t arg9,
                                  uint32_t arg10, uint32_t arg11,
                                  uint32_t arg12)
{
    volatile uint32_t *const descriptor =
        (volatile uint32_t *)(uintptr_t)arg1;
    uint32_t word = arg2 & UINT32_C(0x7fff);
    uint32_t result = 0;

    if (arg0 != 0) {
        word |= ((arg3 & 3u) << 16)
              | ((arg4 & 1u) << 18)
              | ((arg5 & 1u) << 19)
              | ((arg6 & 1u) << 20)
              | (arg7 << 24);
        result = UINT32_C(0x00080000);
    } else {
        word |= ((arg8 & 15u) << 16)
              | ((arg9 & 1u) << 22)
              | ((arg10 & 1u) << 23)
              | (arg11 << 24);
    }

    descriptor[0] = word;
    descriptor[1] = 0;
    word = descriptor[1];
    descriptor[1] = (word & UINT32_C(0xffff0000)) | (uint16_t)arg12;

    return result;
}
