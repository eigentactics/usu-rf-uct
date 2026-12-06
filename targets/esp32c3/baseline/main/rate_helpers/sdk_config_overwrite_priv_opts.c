/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

extern uint8_t s_rw_use_irq_fifo[];
extern void *sdk_cfg_priv_opts;

/* The original leaves a0 unchanged and writes relative to the symbol's
   address, not the pointer value stored there. */
__attribute__((naked))
uint32_t sdk_config_overwrite_priv_opts(void)
{
    __asm__(
        "lui a4, %hi(s_rw_use_irq_fifo)\n\t"
        "lbu a4, %lo(s_rw_use_irq_fifo)(a4)\n\t"
        "lui a5, %hi(sdk_cfg_priv_opts)\n\t"
        "addi a5, a5, %lo(sdk_cfg_priv_opts)\n\t"
        "sb a4, 69(a5)\n\t"
        "li a4, 741\n\t"
        "sh a4, 52(a5)\n\t"
#if BTDM_FLASH_VARIANT
        /* The flash build also sets option byte 44 to 6. */
        "li a4, 6\n\t"
        "sb a4, 44(a5)\n\t"
#endif
        "ret\n\t"
    );
}
