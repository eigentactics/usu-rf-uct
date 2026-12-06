/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * .LANCHOR0 is local to lld_adv.o. Assemble this replacement in the
 * assembly unit that defines it, or expose a link-visible alias for that
 * same address and use the alias here. A separate object cannot resolve
 * the original local symbol.
 */
extern volatile uint32_t lld_adv_state_words[] __asm__("w59_lld_adv_LANCHOR0");

uint32_t lld_adv_aux_offset_set(uint32_t offset)
{
    if (offset != UINT32_MAX &&
        (offset > 0x0ff0u || (offset - 1u) <= 298u)) {
        return 18u;
    }

    lld_adv_state_words[7] = offset;
    return 0u;
}
