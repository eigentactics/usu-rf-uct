/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint32_t coarse;
    uint32_t fine;
} rwip_time_regs_t;

/* Access the firmware objects by their RV32 byte offsets. */
typedef uint32_t __attribute__((__may_alias__)) firmware_word_t;
typedef void (*event_start_fn_t)(void *);

extern unsigned char sch_arb_env[];
extern volatile uint8_t rwip_prog_delay;

extern rwip_time_regs_t r_rwip_time_get(void);
extern void r_ble_log_internal_x3(uint32_t, void *, uint32_t, uint32_t);
extern void *r_co_list_pop_front(void *);
extern void r_co_list_push_back(void *, void *);
extern uint32_t ble_evt_kick_delay_get(void);
extern void ble_evt_kick_delay_update(uint32_t);
extern void r_sch_prog_skip_isr(uint32_t);
extern void r_rwip_sw_int_req(void);

/* Forward the timer routine's a0 result, as the original tail call does. */
extern uint32_t r_sch_arb_prog_timer(void);

static inline uint32_t load_word(const void *base, size_t offset)
{
    return *(const volatile firmware_word_t *)
        ((const unsigned char *)base + offset);
}

static inline void store_word(void *base, size_t offset, uint32_t value)
{
    *(volatile firmware_word_t *)((unsigned char *)base + offset) = value;
}

static inline void *pending_head(void)
{
    return (void *)(uintptr_t)load_word(sch_arb_env, 0);
}

uint32_t r_sch_arb_event_start_isr_hack(void)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint32_t delta_limit = UINT32_C(0x07fffffe);
    void *event = pending_head();
    const rwip_time_regs_t now = r_rwip_time_get();

    while (event != NULL) {
        const uint32_t coarse = load_word(event, 4);
        const uint32_t delay = rwip_prog_delay;
        const uint32_t edge = coarse - delay + UINT32_C(1);

        if (((edge - now.coarse) & clock_mask) <= delta_limit &&
            ((edge & clock_mask) != now.coarse ||
             load_word(event, 8) >= now.fine))
            break;

        r_ble_log_internal_x3(UINT32_C(0x40090226), event, coarse,
                              load_word(event, 8));
        void *removed = r_co_list_pop_front(sch_arb_env);
        r_co_list_push_back(sch_arb_env + 12, removed);
        event = pending_head();
    }

    while (event != NULL) {
        const uint32_t delay = rwip_prog_delay;
        const uint32_t coarse = load_word(event, 4);
        const uint32_t edge = coarse - delay - UINT32_C(1);

        if (((edge - now.coarse) & clock_mask) <= delta_limit &&
            ((edge & clock_mask) != now.coarse ||
             load_word(event, 8) > now.fine))
            break;

        void *started = r_co_list_pop_front(sch_arb_env);
        const uint32_t callback = load_word(started, 24);
        store_word(sch_arb_env, 8, (uint32_t)(uintptr_t)started);
        if (callback != 0)
            ((event_start_fn_t)(uintptr_t)callback)(started);

        if (ble_evt_kick_delay_get() != 0) {
            ble_evt_kick_delay_update(0);
            r_sch_prog_skip_isr(255);
        }

        event = pending_head();
    }

    if (load_word(sch_arb_env, 12) != 0)
        r_rwip_sw_int_req();

    return r_sch_arb_prog_timer();
}
