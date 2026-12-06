/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct osi_slots {
    uint32_t reserved[5];
    uint32_t (*enter)(void);
    uint32_t (*leave)(uint32_t);
};

_Static_assert(offsetof(struct osi_slots, enter) == 20, "OSI enter slot");
_Static_assert(offsetof(struct osi_slots, leave) == 24, "OSI leave slot");

extern const struct osi_slots *volatile r_osi_funcs_p;
extern const volatile uint8_t *volatile lld_per_adv_env[];

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_lld_per_adv_data_update(uint32_t activity_id, uint32_t length,
                                      uint32_t buffer);

/*
 * This must resolve to the original storage, not a private copy. If the
 * anchor is object-local, export an alias at that address and define
 * LLD_PER_ADV_FLAGS_SYMBOL to the alias's assembler name.
 */
#ifndef LLD_PER_ADV_FLAGS_SYMBOL
#define LLD_PER_ADV_FLAGS_SYMBOL "w59_lld_per_adv_LANCHOR0"
#endif
extern volatile uint8_t per_adv_flags[] __asm__(LLD_PER_ADV_FLAGS_SYMBOL);

uint32_t r_lld_per_adv_data_update_hack(uint32_t activity_id, uint32_t length,
                                      uint32_t buffer)
{
    r_ble_log_internal_x1(UINT32_C(0x4004012e),
                          (length << 24) | (activity_id << 16) | buffer);
    r_lld_per_adv_data_update(activity_id, length, buffer);

    uint32_t state = r_osi_funcs_p->enter();
    const volatile uint8_t *env = lld_per_adv_env[activity_id];

    if (env != NULL && env[83] != 0 && length == 0)
        per_adv_flags[activity_id] = 1;

    /* Reload the table and forward the final call's a0 result. */
    return r_osi_funcs_p->leave(state);
}
