/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_assert_err(const char *condition, const char *file, int line);
extern uint32_t r_sch_arb_insert(void *event);
extern void r_lld_adv_end_hack(uint8_t activity_id, uint8_t flag,
                              uint8_t status);

extern const uint8_t rwip_priority[];
extern uint8_t g_adv_delay_dis;

struct adv_osi_table {
    uint8_t reserved[136];
    uint32_t (*random_word)(void);
};

extern const struct adv_osi_table *r_osi_funcs_p;

/*
 * Bind this symbol to the original .LC0 assertion string. Its bytes are
 * not included in the supplied section disassembly.
 */
extern const char r_lld_adv_evt_canceled_cbk_lc0[] __asm__("w59_lld_adv_LC0");

typedef uint16_t adv_u16_alias __attribute__((__may_alias__));
typedef uint32_t adv_u32_alias __attribute__((__may_alias__));

static inline uint16_t adv_load16(const volatile unsigned char *p)
{
    return *(const volatile adv_u16_alias *)p;
}

static inline uint32_t adv_load32(const volatile unsigned char *p)
{
    return *(const volatile adv_u32_alias *)p;
}

static inline void adv_store32(volatile unsigned char *p, uint32_t value)
{
    *(volatile adv_u32_alias *)p = value;
}

void r_lld_adv_evt_canceled_cbk(void *event)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    volatile unsigned char *p = event;

    if (p == 0) {
        r_assert_err(0, r_lld_adv_evt_canceled_cbk_lc0, 0xa42);
        return;
    }

    uint32_t log_high = p[137];
    uint32_t log_low = p[135];
    r_ble_log_internal_x1(UINT32_C(0x404000ec), log_low | (log_high << 8));

    if (p[137] != 0)
        r_assert_err(0, r_lld_adv_evt_canceled_cbk_lc0, 0xa10);

    if ((adv_load16(p + 116) & 8u) != 0) {
        uint32_t priority = p[22];
        uint32_t increment = rwip_priority[15];
        p[22] = (uint8_t)(priority + increment);
    } else {
        uint32_t clock = adv_load32(p + 4);
        uint32_t last = adv_load32(p + 92);
        uint32_t interval = adv_load32(p + 100);

        if (((clock - last) & clock_mask) >= (interval << 1)) {
            uint32_t priority = p[22];
            uint32_t increment = rwip_priority[13];
            adv_store32(p + 92, clock);
            p[22] = (uint8_t)(priority + increment);

            uint32_t delay = (r_osi_funcs_p->random_word() % 17u) * 2u;
            if (p[149] != 0) {
                if (delay == 0)
                    delay = 1;
                else if (delay == 32)
                    delay = 31;
            }

            uint8_t delay_disabled = g_adv_delay_dis;
            uint32_t current = adv_load32(p + 4);
            adv_store32(p + 4,
                        (current + (delay_disabled ? 0u : delay)) & clock_mask);
        }
    }

    if (r_sch_arb_insert(event) == 0 || p[149] != 0)
        return;

    if (adv_load32(p + 88) == UINT32_MAX) {
        r_assert_err(0, r_lld_adv_evt_canceled_cbk_lc0, 0xa3b);
        return;
    }

    r_lld_adv_end_hack(p[135], 1, 60);
}
