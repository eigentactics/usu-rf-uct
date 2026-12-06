/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *volatile lld_per_adv_env[];
extern uint32_t r_ble_log_internal_x1(uint32_t code, uint32_t arg);
extern uint32_t r_ke_free(void *ptr);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_per_adv_cleanup(uint32_t index)
{
    void *volatile *slot = &lld_per_adv_env[index];
    const unsigned char *env = *slot;

    if (env == 0)
        return r_ble_log_internal_x1(UINT32_C(0x80040130), index);

    uint32_t field = *(const volatile alias_u16 *)(env + 76);
    r_ble_log_internal_x1(UINT32_C(0x4004012f), (index << 16) | field);

    uint32_t result = r_ke_free(*slot);
    *slot = 0;
    return result;
}
