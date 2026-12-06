/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_arb_env[];
extern uint8_t rwip_prog_delay[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t ble_evt_kick_delay_get(void);
extern void ble_evt_kick_delay_update(uint32_t);

typedef uint32_t arb_word __attribute__((__may_alias__));

typedef struct {
    uint32_t coarse;
    uint32_t fine;
} arb_time;

typedef arb_time (*arb_read_time_fn)(void);
typedef void *(*arb_pop_fn)(void *);
typedef void (*arb_append_fn)(void *, void *);
typedef void (*arb_start_fn)(void *);
typedef void (*arb_deferred_fn)(void);
typedef void (*arb_set_fn)(uint32_t);
typedef uint32_t (*arb_finish_fn)(void);

static inline __attribute__((__always_inline__))
uint32_t arb_load_word(const void *address)
{
    return *(const volatile arb_word *)address;
}

static inline __attribute__((__always_inline__))
void arb_store_word(void *address, uint32_t value)
{
    *(volatile arb_word *)address = value;
}

static inline __attribute__((__always_inline__))
void *arb_table_entry(void ***table_symbol, unsigned byte_offset)
{
    void **table = *(void **volatile *)table_symbol;
    return ((void *volatile *)table)[byte_offset / 4u];
}

uint32_t __attribute__((__section__(".iram1.2")))
r_sch_arb_event_start_isr_hack(void)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint32_t delta_limit = UINT32_C(0x07fffffe);
    uint8_t *elt = (uint8_t *)(uintptr_t)arb_load_word(sch_arb_env);
    const arb_time now =
        ((arb_read_time_fn)arb_table_entry(&r_modules_funcs_p, 708u))();

    while (elt != 0) {
        const uint32_t delay = *(const volatile uint8_t *)rwip_prog_delay;
        const uint32_t adjusted = arb_load_word(elt + 4) - delay;
        const uint32_t edge = adjusted + 1u;

        if (((edge - now.coarse) & clock_mask) <= delta_limit &&
            ((edge & clock_mask) != now.coarse ||
             arb_load_word(elt + 8) >= now.fine)) {
            break;
        }

        void *removed =
            ((arb_pop_fn)arb_table_entry(&r_modules_funcs_p, 64u))(sch_arb_env);
        ((arb_append_fn)arb_table_entry(&r_modules_funcs_p, 68u))(
            sch_arb_env + 12, removed);
        elt = (uint8_t *)(uintptr_t)arb_load_word(sch_arb_env);
    }

    while (elt != 0) {
        const uint32_t delay = *(const volatile uint8_t *)rwip_prog_delay;
        const uint32_t adjusted = arb_load_word(elt + 4) - delay;
        const uint32_t edge = adjusted - 1u;

        if (((edge - now.coarse) & clock_mask) <= delta_limit &&
            ((edge & clock_mask) != now.coarse ||
             arb_load_word(elt + 8) > now.fine)) {
            break;
        }

        uint8_t *started =
            ((arb_pop_fn)arb_table_entry(&r_modules_funcs_p, 64u))(sch_arb_env);
        const uint32_t callback_word = arb_load_word(started + 24);
        arb_store_word(sch_arb_env + 8, (uint32_t)(uintptr_t)started);

        if (callback_word != 0)
            ((arb_start_fn)(uintptr_t)callback_word)(started);

        if (ble_evt_kick_delay_get() != 0) {
            ble_evt_kick_delay_update(0);
            ((arb_set_fn)arb_table_entry(&r_ip_funcs_p, 1744u))(255u);
        }

        elt = (uint8_t *)(uintptr_t)arb_load_word(sch_arb_env);
    }

    if (arb_load_word(sch_arb_env + 12) != 0)
        ((arb_deferred_fn)arb_table_entry(&r_modules_funcs_p, 704u))();

    return ((arb_finish_fn)arb_table_entry(&r_ip_funcs_p, 1716u))();
}
