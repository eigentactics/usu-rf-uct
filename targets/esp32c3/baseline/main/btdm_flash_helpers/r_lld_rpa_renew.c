/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct rpa_renew_event;
typedef void (*rpa_renew_callback)(struct rpa_renew_event *);

struct rpa_renew_event {
    uint32_t untouched_00;
    uint32_t clock;
    uint32_t clock_offset;
    uint32_t untouched_0c;
    uint32_t duration;
    uint16_t control;
    uint8_t  priority;
    uint8_t  flags;
    rpa_renew_callback start;
    rpa_renew_callback intermediate;
    rpa_renew_callback canceled;
    uint8_t untouched_24[12];
};

_Static_assert(sizeof(struct rpa_renew_event) == 48, "event size");
_Static_assert(offsetof(struct rpa_renew_event, clock) == 4, "clock offset");
_Static_assert(offsetof(struct rpa_renew_event, clock_offset) == 8, "clock offset field");
_Static_assert(offsetof(struct rpa_renew_event, duration) == 16, "duration offset");
_Static_assert(offsetof(struct rpa_renew_event, control) == 20, "control offset");
_Static_assert(offsetof(struct rpa_renew_event, priority) == 22, "priority offset");
_Static_assert(offsetof(struct rpa_renew_event, flags) == 23, "flags offset");
_Static_assert(offsetof(struct rpa_renew_event, start) == 24, "start offset");
_Static_assert(offsetof(struct rpa_renew_event, intermediate) == 28, "intermediate offset");
_Static_assert(offsetof(struct rpa_renew_event, canceled) == 32, "canceled offset");

extern struct rpa_renew_event *volatile lld_rpa_renew_env;
extern const volatile uint8_t rwip_priority[];

extern void r_ble_log_internal_x1(uint32_t, uintptr_t);
extern void *r_ke_malloc(uint32_t, uint32_t);
extern void r_lld_rpa_renew_evt_start_cbk(struct rpa_renew_event *);
extern void r_lld_rpa_renew_evt_canceled_cbk(struct rpa_renew_event *);
extern uint32_t r_lld_read_clock(void);
extern uintptr_t r_sch_arb_insert(struct rpa_renew_event *);
extern uintptr_t r_assert_err(uintptr_t, const char *, uint32_t);
extern uintptr_t r_assert_warn(uintptr_t, uintptr_t, const char *, uint32_t);

/*
 * The disassembly identifies .LC0 but does not contain its bytes.
 * Define R_LLD_RPA_RENEW_LC0 as the recovered string literal, or bind
 * r_lld_rpa_renew_lc0 to the original constant in the replacement link.
 */
#ifndef R_LLD_RPA_RENEW_LC0
extern const char r_lld_rpa_renew_lc0[] __asm__("w59_lld_LC0");
#define R_LLD_RPA_RENEW_LC0 r_lld_rpa_renew_lc0
#endif

/* Return the machine-word result left in a0, including on assertion paths. */
uintptr_t r_lld_rpa_renew(void)
{
    struct rpa_renew_event *event;
    volatile struct rpa_renew_event *fields;
    uint8_t priority;

    r_ble_log_internal_x1(UINT32_C(0x202800ce),
                         (uintptr_t)lld_rpa_renew_env);

    if (lld_rpa_renew_env != NULL)
        return r_assert_warn(0, 0, R_LLD_RPA_RENEW_LC0, 1380);

    event = r_ke_malloc(48, 0);
    lld_rpa_renew_env = event;
    if (event == NULL)
        return 0;

    fields = event;
    fields->canceled = r_lld_rpa_renew_evt_canceled_cbk;
    fields->start = r_lld_rpa_renew_evt_start_cbk;
    priority = rwip_priority[20];
    fields->intermediate = 0;
    fields->flags = 0;
    fields->priority = priority;
    fields->duration = 5000;
    fields->control = UINT16_C(0x60a1);
    fields->clock = r_lld_read_clock();
    fields->clock_offset = 0;

    if (r_sch_arb_insert(event) != 0)
        return r_assert_err(0, R_LLD_RPA_RENEW_LC0, 1374);

    return 0;
}
