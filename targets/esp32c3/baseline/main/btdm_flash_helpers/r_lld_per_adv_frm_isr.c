/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t halfword_t __attribute__((__may_alias__));

extern volatile uint8_t *lld_per_adv_env[];
extern const volatile uint8_t rwip_priority[];

extern void r_sch_arb_remove(void *element, uint32_t flush);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern void r_ke_msg_send(void *message);
extern void r_lld_per_adv_cleanup(uint32_t activity_id);
extern void r_lld_per_adv_data_set(uint32_t activity_id, uint32_t field38,
                                   uint32_t field36, uint32_t flag1,
                                   uint32_t flag2);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_lld_ch_idx_get_hack(void);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_lld_per_adv_sched_hack(uint32_t activity_id);

/* The listing does not include the string at .LC0. If its exact spelling
 * is needed on assertion paths, define this macro from the object's rodata. */
#ifndef LLD_PER_ADV_ASSERT_FILE
#define LLD_PER_ADV_ASSERT_FILE "lld_per_adv.c"
#endif

static inline volatile halfword_t *halfword_at(uintptr_t address)
{
    return (volatile halfword_t *)address;
}

static inline void emi_update16(uint32_t region, uint32_t offset,
                                uint16_t keep, uint32_t bits)
{
    uintptr_t read_base = r_emi_get_mem_addr_by_offset(region);
    uint16_t old = *halfword_at(read_base + offset);
    uintptr_t write_base = r_emi_get_mem_addr_by_offset(region);
    *halfword_at(write_base + offset) = (uint16_t)((old & keep) | bits);
}

void r_lld_per_adv_frm_isr(uint32_t activity_id, uint32_t timestamp,
                          uint32_t aborted)
{
    volatile uint8_t *env = lld_per_adv_env[activity_id];
    (void)timestamp;

    if (env == 0) {
        r_assert_err(0, LLD_PER_ADV_ASSERT_FILE, 1113);
        return;
    }

    r_sch_arb_remove((void *)env, 1);

    if (env[83] == 2) {
        volatile uint8_t *message = r_ke_msg_alloc(520, 0, 255, 2);
        uint8_t handle = env[82];
        message[1] = 0;
        message[0] = handle;
        r_ke_msg_send((void *)message);
        r_lld_per_adv_cleanup(activity_id);
        return;
    }

    uint32_t first_index = (uint8_t)(9u * env[82]);
    volatile halfword_t *pending = halfword_at((uintptr_t)(env + 36));
    uint16_t pending_value = *pending;
    if (pending_value != 0) {
        r_lld_per_adv_data_set(activity_id, env[38], pending_value, 1, 1);
        *pending = 0;
    }

    uint32_t first_offset = 14u * first_index;
    emi_update16(0x1400, first_offset, 0x7fff, 0);

    uintptr_t status_base = r_emi_get_mem_addr_by_offset(0x1400);
    uint16_t status = *halfword_at(status_base + first_offset + 6u);
    if ((status & 0x1000u) != 0) {
        uint32_t handle = env[82];
        uint32_t channel = r_lld_ch_idx_get_hack();
        env[87] = (uint8_t)channel;
        if ((channel & ~UINT32_C(63)) != 0)
            r_assert_err(0, LLD_PER_ADV_ASSERT_FILE, 746);

        emi_update16(0x1400, first_offset + 8u, 0xffc0, channel);

        uint32_t shifted_channel = (uint32_t)env[87] << 10;
        if ((shifted_channel & 0x30000u) != 0)
            r_assert_err(0, LLD_PER_ADV_ASSERT_FILE, 1589);

        emi_update16(0x400, 90u * handle + 38u, 0x03ff, shifted_channel);

        uint8_t i = 0;
        for (;;) {
            uint32_t index_base = 9u * env[82];
            i = (uint8_t)(i + 1u);
            uint32_t offset = 14u * (uint8_t)(index_base + i);

            emi_update16(0x1400, offset, 0x7fff, 0);
            if ((int)i == (int)env[88] - 1)
                break;

            channel = env[87];
            if ((channel & ~UINT32_C(63)) != 0)
                r_assert_err(0, LLD_PER_ADV_ASSERT_FILE, 746);

            emi_update16(0x1400, offset + 8u, 0xffc0, channel);
        }
    }

    uint8_t increment = rwip_priority[19];
    uint8_t priority;
    if (aborted != 0)
        priority = (uint8_t)(env[22] + increment);
    else
        priority = rwip_priority[18];

    env[22] = priority;
    uint8_t handle = env[82];
    *halfword_at((uintptr_t)(env + 20)) =
        (uint16_t)(0x2000u | (increment & 0x0fu));
    r_lld_per_adv_sched_hack(handle);
}
