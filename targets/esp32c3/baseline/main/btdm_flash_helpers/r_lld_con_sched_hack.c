/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern volatile unsigned char *volatile lld_con_env[];
extern volatile unsigned char *volatile p_lld_env;
extern volatile unsigned char sdk_cfg_priv_opts[];
extern volatile unsigned char rwip_priority[];

/*
 * Bind this to the original lld_con.o storage, not to a fresh table.
 * If .LANCHOR1 is ELF-local, export an alias at the same address and
 * define LLD_CON_ANCHOR1_SYMBOL to that alias's assembler name.
 */
#ifndef LLD_CON_ANCHOR1_SYMBOL
#define LLD_CON_ANCHOR1_SYMBOL "w59_lld_con_LANCHOR1"
#endif
extern volatile alias_u16 sched_anchor1[] __asm__(LLD_CON_ANCHOR1_SYMBOL);

/*
 * The return declarations for log_x2_raw and cleanup_raw describe the
 * machine-level a0 value: the original forwards it on its exit paths.
 */
extern uint32_t log_x2_raw(uint32_t, uint32_t, uint32_t)
    __asm__("r_ble_log_internal_x2");
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_lld_con_max_lat_calc(uint32_t);
extern uint32_t r_rwip_active_check(void);
extern uint32_t r_sch_arb_insert(volatile unsigned char *);
extern uint32_t cleanup_raw(uint32_t, uint32_t, uint32_t)
    __asm__("r_lld_con_cleanup");

#define U8(off)  (env[(off)])
#define U16(off) (*(volatile alias_u16 *)(env + (off)))
#define U32(off) (*(volatile alias_u32 *)(env + (off)))
#define CLOCK_MASK UINT32_C(0x0fffffff)

static uint32_t rewind_clock(volatile unsigned char *env, uint32_t clock)
{
    uint32_t skipped = U16(126);
    uint32_t counter = U16(124);
    uint32_t instant = U16(68);
    uint16_t count = (uint16_t)(counter + skipped - instant);

    while (count != 0) {
        clock = (clock - U32(100)) & CLOCK_MASK;
        --count;
    }
    return clock;
}

uint32_t r_lld_con_sched_hack(uint32_t link_id, uint32_t target,
                             uint32_t reschedule)
{
    volatile unsigned char *env = lld_con_env[link_id];
    uint32_t flags = U16(132);
    uint32_t adjustment = (uint32_t)sdk_cfg_priv_opts[26] << 1;
    uint32_t clock = U32(72);
    uint32_t remainder = 0;

    if ((flags & 2u) == 0)
        U8(22) = 31;

    if ((flags & 3u) == 3u) {
        U8(150) = 0;
        uint32_t pending = U8(70);

        if (reschedule != 0 && (flags & 0x4000u) != 0) {
            uint32_t latency = U16(114);
            if (latency != 0 && (flags & 0x404u) == 0x400u &&
                (flags & 8u) == 0 && pending == 0) {
                uint32_t interval = U32(100);
                uint32_t counter = U16(124);
                clock = (clock + latency * interval) & CLOCK_MASK;
                uint32_t skipped = (uint16_t)(latency + U16(126));
                U16(126) = (uint16_t)skipped;
                U8(150) = 1;
                (void)log_x2_raw(0x404300f4u, counter | (skipped << 16),
                                 link_id);
            }
        }
    }

    while (((target - clock) & CLOCK_MASK) <= 0x07fffffeu) {
        clock = (clock + U32(100)) & CLOCK_MASK;
        U16(126) = (uint16_t)(U16(126) + 1u);
    }

    uint32_t pending = U8(70);
    uint32_t reference = U32(88);
    if (pending == 1 && U8(67) == 0) {
        uint32_t skipped = U16(126);
        uint32_t counter = (uint16_t)(U16(124) + skipped);
        uint32_t instant = U16(68);
        if ((uint16_t)(counter - instant) <= 0x7ffeu) {
            if (U8(66) == 0) {
                uint32_t offset = U16(60);
                flags = U16(132);
                clock = (clock + offset) & CLOCK_MASK;
                if ((flags & 1u) != 0)
                    clock = (clock + (U16(64) >> 1)) & CLOCK_MASK;

                uint32_t new_limit = U32(56);
                uint32_t new_latency = U16(62);
                uint32_t new_interval = U32(52);
                U8(66) = 1;
                U16(114) = (uint16_t)new_latency;
                U32(104) = new_limit;
                U32(100) = new_interval;
                r_ble_log_internal_x3(
                    0x40a300f5u, instant | (counter << 16),
                    new_interval | (new_latency << 16),
                    (link_id << 16) | new_limit | ((flags & 1u) << 24));

                flags = U16(132);
                if ((flags & 1u) != 0) {
                    r_lld_con_max_lat_calc(U8(142));
                    flags = U16(132);
                }
                if ((flags & 1u) == 0)
                    U8(67) = 1;
            }
            reference = rewind_clock(env, clock);
        }
    }

    uint32_t limit;
    if ((U16(132) & 2u) != 0)
        limit = U32(104);
    else
        limit = 6u * U32(100);

    volatile alias_u16 *attempt = &sched_anchor1[link_id + 20u];
    uint32_t success = 0;

    while (((clock - reference) & CLOCK_MASK) <= limit) {
        uint32_t start = clock;
        if ((U16(132) & 1u) != 0) {
            uint32_t elapsed = (clock - U32(80)) & CLOCK_MASK;
            uint32_t phase = ((uint32_t)U16(110) ^ 0x8000u) - 0x8000u;
            uint32_t accuracy = 20;
            if (r_rwip_active_check() == 0) {
                volatile unsigned char *radio = p_lld_env;
                accuracy = *(volatile alias_u16 *)(radio + 212);
            }

            uint32_t drift = ((U16(122) + accuracy) * elapsed) / 1600u + 64u;
            uint32_t window = drift << 1;
            uint32_t extended = 0;

            if (reschedule != 0)
                *attempt = 0;

            if ((U16(132) & 2u) == 0) {
                window += U16(112) * 625u;
                extended = 1;
            } else {
                uint32_t counter = U16(124);
                if (counter <= 6u &&
                    (reschedule == 0 ||
                     (counter == 0 && U16(152) == 0xffffu))) {
                    uint32_t span = U16(112);
                    uint32_t index = *attempt;
                    uint32_t product = index * span * 625u;
                    uint32_t half = (product >> 1) | (product & 0x80000000u);
                    window += half + span * 625u;

                    uint32_t cap = U32(100) * 625u;
                    if (window > cap)
                        window = cap;
                    *attempt = (uint16_t)(index + 1u);
                    extended = 1;
                }
            }

            if (U8(70) == 1 && U8(66) != 0 && U8(67) == 0) {
                window += U16(64) * 625u;
            } else if (extended == 0) {
                uint32_t interval = U32(100);
                if (drift >= ((interval * 625u) >> 1) - 300u) {
                    r_ble_log_internal_x3(0x404300f6u, interval, drift,
                                          (link_id << 16) | U16(124));
                }
            }

            adjustment = window;
            uint32_t half_window = window >> 1;
            uint32_t slots = half_window / 625u;
            start = (clock - slots) & CLOCK_MASK;
            remainder = slots * 625u + phase - half_window;
            if ((remainder & 0x80000000u) != 0) {
                start = (start - 1u) & CLOCK_MASK;
                remainder += 625u;
            }

            uint32_t duration = U32(92);
            U32(8) = remainder;
            U32(16) = duration + window;
        }

        U32(4) = start;
        if (r_sch_arb_insert(env) == 0) {
            success = 1;
            break;
        }

        U8(22) = (uint8_t)(U8(22) + rwip_priority[9]);
        uint32_t interval = U32(100);
        pending = U8(70);
        clock = (clock + interval) & CLOCK_MASK;
        uint32_t skipped = (uint16_t)(U16(126) + 1u);
        U16(126) = (uint16_t)skipped;

        if (pending != 1 || U8(67) != 0)
            continue;
        uint32_t instant = U16(68);
        if ((uint16_t)(skipped - instant + U16(124)) > 0x7ffeu)
            continue;

        if (U8(66) == 0) {
            uint32_t offset = U16(60);
            flags = U16(132);
            clock = (clock + offset) & CLOCK_MASK;
            if ((flags & 1u) != 0)
                clock = (clock + (U16(64) >> 1)) & CLOCK_MASK;

            U32(100) = U32(52);
            U16(114) = U16(62);
            U32(104) = U32(56);
            if ((flags & 1u) != 0)
                r_lld_con_max_lat_calc(U8(142));

            flags = U16(132);
            U8(66) = 1;
            limit = U32(104);
            if ((flags & 1u) == 0)
                U8(67) = 1;
        }
        reference = rewind_clock(env, clock);
    }

    uint32_t result = log_x2_raw(0x404300f7u, U32(124),
                                 (success << 8) | link_id);
    flags = U16(132);
    if (success != 0) {
        U8(143) = 0;
        U32(72) = clock;
        if ((flags & 1u) != 0) {
            uint32_t bias = (uint32_t)sdk_cfg_priv_opts[26] << 1;
            U16(108) = (uint16_t)remainder;
            U32(76) = adjustment + bias;
        }
        return result;
    }

    uint32_t priority = U8(22);
    uint32_t counters = U32(124);
    r_ble_log_internal_x3(0x804300f8u, (flags >> 1) & 1u,
                          counters, (priority << 8) | link_id);
    return cleanup_raw(link_id, 1u, (U16(132) & 2u) != 0 ? 8u : 62u);
}
