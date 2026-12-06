/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * ESP32-C3 RV32IMC, little-endian ILP32.
 * The return value models the word left in a0 by the original routine.
 */
extern unsigned char **lld_init_env;
extern const unsigned char rwip_priority[];
extern const uint16_t lld_init_max_aux_dur_tab[];
extern const unsigned char sdk_cfg_priv_opts[];
extern const unsigned char sch_slice_params[];

extern uint32_t r_lld_read_clock(void);
extern void r_sch_slice_bg_remove(uint32_t);
extern uint32_t r_sch_arb_insert(void *);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern uintptr_t r_assert_err(uint32_t, const char *, uint32_t);

/*
 * Bind this symbol to lld_init.o's .LC0 when linking assertion paths.
 * The disassembly supplies the relocation but not the string bytes.
 */
extern const char r_lld_init_sched_assert_file[] __asm__("w59_lld_init_LC0");

typedef uint16_t sched_u16 __attribute__((__may_alias__));
typedef uint32_t sched_u32 __attribute__((__may_alias__));

#define U8_AT(base, off) \
    (*(volatile unsigned char *)((uintptr_t)(base) + (uintptr_t)(off)))
#define U16_AT(base, off) \
    (*(volatile sched_u16 *)((uintptr_t)(base) + (uintptr_t)(off)))
#define U32_AT(base, off) \
    (*(volatile sched_u32 *)((uintptr_t)(base) + (uintptr_t)(off)))

uintptr_t r_lld_init_sched(uint32_t index, uint32_t reference_clock,
                           uint32_t keep_priority)
{
    uintptr_t slot = (uintptr_t)lld_init_env + (index << 2);
    uintptr_t env = (uintptr_t)U32_AT(slot, 0);
    uint32_t now = r_lld_read_clock();
    uint32_t elapsed = (now - reference_clock) & UINT32_C(0x0fffffff);
    uint32_t state = U8_AT(env, 61);
    uint32_t entry = U8_AT(env, 82);
    elapsed = (elapsed + 1u) >> 1;

    if (state == 1u) {
        r_sch_slice_bg_remove(1u);

        uint32_t start = U32_AT(env, 64);
        uint32_t phy = U8_AT(env, 77);
        U32_AT(env, 4) = start;
        U32_AT(env, 8) = U32_AT(env, 68);

        uint32_t extra = U16_AT(lld_init_max_aux_dur_tab, phy * 2u);
        uint32_t duration = U32_AT(env, 72);
        uint32_t margin = U16_AT(sdk_cfg_priv_opts, 50);
        U32_AT(env, 16) = 2u * (duration + extra) + margin;

        uint32_t old_priority = U8_AT(env, 22);
        uint32_t priority = U8_AT(rwip_priority, 2);
        U8_AT(env, 22) = priority < old_priority ? old_priority : priority;
        U16_AT(env, 20) = (uint16_t)(0x2000u | (U8_AT(rwip_priority, 3) & 15u));

        if (r_sch_arb_insert((void *)env) == 0u) {
            phy = U8_AT(env, 77);
            duration = U32_AT(env, 72);
            uint32_t phy_bits = phy << 4;
            U8_AT(env, 62) = 2u + (phy > 1u);

            if ((phy_bits & ~UINT32_C(0x30)) != 0u)
                (void)r_assert_err(0u, r_lld_init_sched_assert_file, 447u);

            uint32_t record = entry * 90u;
            uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
            uint16_t value = U16_AT(base, record + 4u);
            base = r_emi_get_mem_addr_by_offset(1024u);
            U16_AT(base, record + 4u) =
                (uint16_t)((value & ~UINT32_C(0x30)) | phy_bits);

            extra = U16_AT(lld_init_max_aux_dur_tab, phy * 2u);
            uint32_t rounded = duration + 624u;
            uint32_t slots = (rounded + extra) / 625u;
            base = r_emi_get_mem_addr_by_offset(1024u);
            U16_AT(base, record + 32u) = (uint8_t)slots;

            base = r_emi_get_mem_addr_by_offset(1024u);
            if (duration < 0x4000u)
                U16_AT(base, record + 26u) = (uint16_t)((duration + 1u) >> 1);
            else
                U16_AT(base, record + 26u) =
                    (uint16_t)(0x8000u | (uint8_t)(rounded / 625u));

            uint32_t field = (uint32_t)U8_AT(env, 76) << 10;
            if ((field & 0x30000u) != 0u)
                (void)r_assert_err(0u, r_lld_init_sched_assert_file, 1589u);

            base = r_emi_get_mem_addr_by_offset(1024u);
            value = U16_AT(base, record + 38u);
            base = r_emi_get_mem_addr_by_offset(1024u);
            uintptr_t result = base + record + 38u;
            U16_AT(result, 0) = (uint16_t)((value & 0x03ffu) | field);
            U8_AT(env, 80) = 0u;
            return result;
        }

        U8_AT(env, 61) = 0u;
    }

    uint32_t remaining = U32_AT(env, 36);
    if (elapsed < remaining) {
        remaining -= elapsed;
    } else {
        r_sch_slice_bg_remove(1u);
        uint32_t start = U32_AT(sch_slice_params, 0);
        remaining = U16_AT(env, 46);
        if (start == UINT32_MAX) {
            uint32_t interval = U16_AT(env, 44);
            start = (now + 2u * (interval - remaining)) & UINT32_C(0x0ffffffc);
        }
        U32_AT(env, 4) = start;
        U32_AT(env, 8) = 0u;
    }

    uint32_t duration = remaining * 1250u;
    uint32_t limit = U16_AT(sch_slice_params, 4);
    U32_AT(env, 36) = remaining;
    U32_AT(env, 16) = duration < limit ? duration : limit;

    if (keep_priority == 0u) {
        U8_AT(env, 22) = U8_AT(rwip_priority, 6);
        U32_AT(env, 40) = U32_AT(env, 4);
    }

    U16_AT(env, 20) = (uint16_t)(0x6000u | (U8_AT(rwip_priority, 7) & 15u));
    U8_AT(env, 62) = 1u;

    uint32_t record = entry * 90u;
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    U16_AT(base, record + 32u) = (uint16_t)remaining;

    uint16_t value = (uint16_t)U32_AT(env, 36);
    if ((value & 0x8000u) != 0u)
        (void)r_assert_err(0u, r_lld_init_sched_assert_file, 1195u);

    base = r_emi_get_mem_addr_by_offset(1024u);
    U16_AT(base, record + 26u) = (uint16_t)(value | 0x8000u);
    base = r_emi_get_mem_addr_by_offset(1024u);
    U16_AT(base, record + 70u) = 0u;

    if (r_sch_arb_insert((void *)env) != 0u)
        return r_assert_err(0u, r_lld_init_sched_assert_file, 640u);

    U8_AT(env, 80) = 0u;
    return 0u;
}
