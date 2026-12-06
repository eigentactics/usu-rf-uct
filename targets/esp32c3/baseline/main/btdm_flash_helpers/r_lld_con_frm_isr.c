/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern uint8_t *volatile lld_con_env[];
extern volatile uint8_t sdk_cfg_priv_opts[];
extern volatile uint8_t g_event_empty[];
extern const volatile uint8_t rwip_priority[];

extern void r_sch_arb_remove(void *env, uint32_t flag);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t bit, uint32_t link_id);
extern uint32_t r_lld_read_clock(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);

/* Model the RV32 a0 result of each tail-called routine. */
extern uint32_t r_lld_con_cleanup(uint32_t link_id, uint32_t flag,
                                  uint32_t reason);
extern uint32_t r_lld_con_sched_hack(uint32_t link_id, uint32_t clock,
                                     uint32_t flag);
extern uint32_t r_assert_err(uint32_t condition, const char *file,
                             uint32_t line);

/*
 * Bind this reference to lld_con.o's original assertion string at link time.
 * The listing gives its local label, not its contents. If .LC0 is local in
 * the original object, it must be exposed to resolve this reference.
 */
extern const char assert_file[] __asm__("w59_lld_con_LC0");

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile u16_alias *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile u16_alias *)addr = value;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile u32_alias *)addr;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile u32_alias *)addr = value;
}

uint32_t r_lld_con_frm_isr(uint32_t link_id, uint32_t unused,
                           uint32_t advance_priority)
{
    (void)unused;

    uint8_t *env = lld_con_env[link_id];
    if (env == 0)
        return r_assert_err(0, assert_file, 0xd7c);

    uintptr_t addr = (uintptr_t)env;
    volatile uint8_t *bytes = env;

    r_sch_arb_remove(env, 1);

    if (bytes[143] == 2) {
        uint16_t flags = load16(addr + 132);
        r_ble_log_internal_x2(0x40030111u, (flags >> 7) & 1u, link_id);
        flags = load16(addr + 132);
        return r_lld_con_cleanup(link_id, 1, (flags & 0x80u) ? 61u : 22u);
    }

    uint32_t clock = r_lld_read_clock();

    if (sdk_cfg_priv_opts[64] != 0) {
        uint32_t slot = link_id * 90u;
        uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
        uint16_t status = load16(base + slot + 86u);

        base = r_emi_get_mem_addr_by_offset(1024);
        uint16_t control = load16(base + slot + 24u);
        uint8_t was_empty = g_event_empty[link_id];
        uint8_t empty = (uint8_t)((control >> 14) & 1u);

        if (was_empty == 1 && (status >> 8) == 0 && empty == 0) {
            base = r_emi_get_mem_addr_by_offset(1024);
            uint16_t current = load16(base + slot + 24u);
            base = r_emi_get_mem_addr_by_offset(1024);
            store16(base + slot + 24u, (uint16_t)(current | 0x4000u));
        } else {
            g_event_empty[link_id] = empty;
        }
    }

    uint16_t flags = load16(addr + 132);
    unsigned priority_offset = 10;
    if ((flags & 6u) == 2u && (flags & 8u) == 0 && bytes[70] != 1)
        priority_offset = 8;

    uint32_t event_time = load32(addr + 72);
    uint32_t interval = load32(addr + 100);
    store32(addr + 72, (event_time + interval) & 0x0fffffffu);

    uint16_t event_count = load16(addr + 126);
    store16(addr + 126, (uint16_t)(event_count + 1u));

    uint8_t priority;
    if (advance_priority != 0) {
        uint8_t previous = bytes[22];
        uint8_t step = rwip_priority[priority_offset + 1];
        priority = (uint8_t)(previous + step);
    } else {
        priority = rwip_priority[priority_offset];
    }
    bytes[22] = priority;

    return r_lld_con_sched_hack(link_id, clock, (flags >> 8) & 1u);
}
