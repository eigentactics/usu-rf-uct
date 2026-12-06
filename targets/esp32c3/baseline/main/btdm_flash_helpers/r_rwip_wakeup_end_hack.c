/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    unsigned char reserved[164];
    void (*wakeup_callback)(void);
} rwip_osi_table_t;

extern const rwip_osi_table_t *r_osi_funcs_p;
extern volatile uint32_t rwip_env[];
extern volatile uint32_t btdm_pwr_state;

extern uint64_t r_rwip_time_get(void);
extern void r_rwble_sleep_wakeup_end(void);
extern void r_rwip_timer_hs_handler(void);
extern void r_rwip_timer_hus_handler_hack(void);
extern void r_rwip_timer_10ms_handler(void);
extern const volatile unsigned char *r_sdk_config_get_opts(void);
extern void r_vhci_flow_on(void);
extern void r_h4tl_start(void);
extern void r_rwip_prevent_sleep_clear_hack(uint32_t mask);
extern void r_btdm_task_post_from_isr_hack(uint32_t event);
extern uint32_t r_ble_log_internal_x3(uint32_t tag, uint32_t clock,
                                     uint32_t deadline, uint32_t power_state);

static int rwip_deadline_due(uint32_t now, uint32_t deadline)
{
    return ((now - deadline) & UINT32_C(0x0fffffff)) <= UINT32_C(0x07fffffe);
}

uint32_t r_rwip_wakeup_end_hack(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6003100c);
    volatile const uint32_t *const clock_reg =
        (volatile const uint32_t *)(uintptr_t)UINT32_C(0x60042000);

    void (*callback)(void) = r_osi_funcs_p->wakeup_callback;
    if (callback != 0)
        callback();

    const uint32_t now = (uint32_t)r_rwip_time_get();
    *control &= ~UINT32_C(1);
    r_rwble_sleep_wakeup_end();
    *control |= UINT32_C(0x1188);

    uint32_t deadline = rwip_env[0];
    if (deadline != UINT32_MAX) {
        if (rwip_deadline_due(now, deadline))
            r_rwip_timer_hs_handler();
        else
            *control |= UINT32_C(0x400);
    }

    deadline = rwip_env[1];
    if (deadline != UINT32_MAX) {
        if (rwip_deadline_due(now, deadline))
            r_rwip_timer_hus_handler_hack();
        else
            *control = (*control & ~UINT32_C(0x800)) | UINT32_C(0x800);
    }

    deadline = rwip_env[2];
    if (deadline != UINT32_MAX) {
        if (rwip_deadline_due(now, deadline))
            r_rwip_timer_10ms_handler();
        else
            *control |= UINT32_C(0x200);
    }

    if (r_sdk_config_get_opts()[23] == 1)
        r_vhci_flow_on();
    else if (r_sdk_config_get_opts()[23] == 0)
        r_h4tl_start();

    r_rwip_prevent_sleep_clear_hack(1);
    btdm_pwr_state = 4;
    r_btdm_task_post_from_isr_hack(3);

    const uint32_t power_state = btdm_pwr_state;
    const uint32_t hus_deadline = rwip_env[1];
    const uint32_t clock = *clock_reg;
    return r_ble_log_internal_x3(UINT32_C(0x200b023f), clock, hus_deadline,
                                 power_state);
}
