/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esf_buf_statis_dump(void);
extern void dbg_lmac_rxtx_statis_dump(void);
extern void dbg_lmac_hw_statis_dump(void);
extern void dbg_lmac_diag_statis_dump(void);
extern void dbg_lmac_ps_statis_dump(void);

void dbg_lmac_statis_dump(uint32_t mask)
{
    if (mask & 0x01u)
        esf_buf_statis_dump();
    if (mask & 0x02u)
        dbg_lmac_rxtx_statis_dump();
    if (mask & 0x04u)
        dbg_lmac_hw_statis_dump();
    if (mask & 0x08u)
        dbg_lmac_diag_statis_dump();
    if (mask & 0x10u)
        dbg_lmac_ps_statis_dump();
}
