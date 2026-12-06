/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these three references to the corresponding data in lld_adv.o.
 * If the archive keeps the .LANCHOR symbols local, expose global aliases
 * for them and override these names at compile time. Do not allocate new
 * storage for the anchors.
 */
#ifndef ADV_ECO_ANCHOR0
#define ADV_ECO_ANCHOR0 "w59_lld_adv_LANCHOR0"
#endif
#ifndef ADV_ECO_ANCHOR2
#define ADV_ECO_ANCHOR2 "w59_lld_adv_LANCHOR2"
#endif
#ifndef ADV_ECO_ANCHOR3
#define ADV_ECO_ANCHOR3 "w59_lld_adv_LANCHOR3"
#endif

extern volatile uint8_t eco_anchor0[] __asm__(ADV_ECO_ANCHOR0);
extern volatile uint8_t eco_anchor2[] __asm__(ADV_ECO_ANCHOR2);
extern volatile uint8_t eco_anchor3[] __asm__(ADV_ECO_ANCHOR3);

extern volatile uintptr_t lld_adv_env[];
extern volatile uint8_t g_adv_delay_dis;
extern volatile uintptr_t r_osi_funcs_p;

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg);
extern void r_ble_log_internal_x4(uint32_t tag, uint32_t arg1, uint32_t arg2,
                                  uint32_t arg3, uint32_t arg4);
extern void r_lld_adv_adv_data_set_hack(uint32_t id, uint32_t arg1,
                                       uint32_t arg2, uint32_t arg3,
                                       uint32_t arg4);
extern void r_lld_adv_scan_rsp_data_set_hack(uint32_t id, uint32_t arg1,
                                            uint32_t arg2, uint32_t arg3,
                                            uint32_t arg4);
extern uint32_t r_lld_adv_frm_isr(uint32_t id, uint32_t arg1, uint32_t arg2);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static inline uint32_t load16(uintptr_t addr)
{
    return *(volatile const alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile const alias_u32 *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uint32_t emi_load16(uint32_t base_offset, uint32_t field_offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(base_offset);
    return load16(base + field_offset);
}

uint32_t r_lld_adv_frm_isr_eco(uint32_t id, uint32_t arg1, uint32_t arg2)
{
    uintptr_t env = lld_adv_env[id];
    uint32_t apply_delay = 0;
    uint32_t saved_interval = 0;

    if (env != 0) {
        apply_delay = load32(env + 100) <= 31u && g_adv_delay_dis == 0;

        uint32_t ctl = 90u * load8(env + 135);
        uint32_t ctl_first = emi_load16(0x400u, ctl + 4);
        uint32_t ctl_second = emi_load16(0x400u, ctl + 4);
        uint32_t log_flags = ((ctl_first << 2) & 0x30u) |
                             (ctl_second & 3u);
        uint32_t time_hi = emi_load16(0x400u, ctl + 14);
        uint32_t time_lo = emi_load16(0x400u, ctl + 12);
        uint32_t descriptor_time = (time_hi << 16) | time_lo;

        uint32_t ticks = load32(env + 4);
        uint32_t tick_offset = load32(env + 8);
        uint32_t time = (uint32_t)(((uint64_t)ticks * 625u + tick_offset) >> 1);

        uint32_t count = 1;
        if ((load16(env + 116) & 0x10u) == 0)
            count = load8(env + 146);

        uint32_t channel = 37;
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t ctl_index = load8(env + 135);
            uint32_t log_arg3 = load8(env + 134);
            uint32_t log_arg4 = ctl_index | (arg2 << 8) |
                                (channel << 16) | (log_flags << 24);

            r_ble_log_internal_x4(0x40400000u, descriptor_time, time,
                                  log_arg3, log_arg4);

            if ((load16(env + 116) & 0x10u) != 0 || i != 0)
                break;

            uint32_t slot = (uint8_t)(9u * load8(env + 135));
            uint32_t aux = 14u * slot;
            if ((emi_load16(0x1400u, aux + 6) & 0x1000u) != 0) {
                channel = emi_load16(0x1400u, aux + 8) & 0x3fu;

                uint32_t phy = (emi_load16(0x1400u, aux + 10) >> 5) & 7u;
                log_flags = phy | (phy << 4);

                uint32_t offset_hi = emi_load16(0x1400u, aux + 10);
                uint32_t offset_lo = emi_load16(0x1400u, aux + 8);
                uint32_t offset = ((offset_hi & 31u) << 8) | (offset_lo >> 8);
                uint32_t units =
                    (emi_load16(0x1400u, aux + 8) & 0x80u) != 0 ? 300u : 30u;
                time += (uint16_t)(offset * units);
            }
        }
    }

    uint32_t log_status = emi_load16(0x400u, 90u * id) & 31u;
    r_ble_log_internal_x1(0x404000d6u, (id << 16) | log_status);

    if (env != 0 && arg2 == 0 && eco_anchor0[0] != 0) {
        uintptr_t counter = (uintptr_t)eco_anchor0 + 12u;
        store32(counter, load32(counter) + 1u);
    }

    if (apply_delay) {
        typedef uint32_t (*random_fn)(void);

        g_adv_delay_dis = 1;
        uintptr_t osi = r_osi_funcs_p;
        saved_interval = load32(env + 100);
        random_fn random = (random_fn)(uintptr_t)load32(osi + 136);
        uint32_t delay = (random() % 9u) << 1;

        if (load8(env + 149) != 0) {
            if (delay == 0)
                delay = 1;
            else if (delay == 16)
                delay = 15;
        }

        uint32_t interval = load32(env + 100);
        store32(env + 100, ((interval << 1) + delay) >> 1);
    }

    if (eco_anchor2[id] != 0) {
        uint32_t flags = load16(env + 116);
        if ((flags & 0x10u) == 0 || (flags & 0x14u) == 0x10u) {
            uint32_t data = load16(env + 36);
            uint32_t length = load8(env + 40);
            r_lld_adv_adv_data_set_hack(id, length, data, 1, 1);
            store16(env + 36, 0);
            eco_anchor2[id] = 0;
        }
    }

    if (eco_anchor3[id] != 0) {
        uint32_t flags = load16(env + 116);
        if ((flags & 0x12u) == 2u || (flags & 0x14u) == 0x10u) {
            uint32_t data = load16(env + 38);
            uint32_t length = load8(env + 42);
            r_lld_adv_scan_rsp_data_set_hack(id, length, data, 1, 1);
            store16(env + 38, 0);
            eco_anchor3[id] = 0;
        }
    }

    uint32_t result = r_lld_adv_frm_isr(id, arg1, arg2);
    if (apply_delay) {
        g_adv_delay_dis = 0;
        store32(env + 100, saved_interval);
    }
    return result;
}
