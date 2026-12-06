/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint32_t deadline_0;
    uint32_t deadline_4;
    uint32_t deadline_8;
    uint8_t reserved_12[4];
    uint32_t wakeup_cycles;
    uint16_t time_margin;
    uint16_t prevent_sleep;
    uint8_t skip_sleep_bit;
} rwip_env_layout;

typedef struct {
    uint8_t reserved_0[36];
    int32_t max_sleep_slots;
    int32_t min_sleep_slots;
} sdk_priv_opts_layout;

typedef struct {
    uint32_t half_slot;
    uint32_t fine_time;
} rwip_time_result;

typedef struct {
    uint8_t reserved_0[148];
    uint32_t (*sleep_check)(int32_t *);
    void (*sleep_enter)(uint32_t);
} osi_funcs_layout;

typedef struct {
    uint8_t reserved_0[44];
    void (*sleep)(void);
} rwip_rf_layout;

_Static_assert(sizeof(void *) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(offsetof(rwip_env_layout, wakeup_cycles) == 16, "rwip_env layout");
_Static_assert(offsetof(rwip_env_layout, time_margin) == 20, "rwip_env layout");
_Static_assert(offsetof(rwip_env_layout, prevent_sleep) == 22, "rwip_env layout");
_Static_assert(offsetof(rwip_env_layout, skip_sleep_bit) == 24, "rwip_env layout");
_Static_assert(offsetof(sdk_priv_opts_layout, min_sleep_slots) == 40, "SDK layout");
_Static_assert(offsetof(osi_funcs_layout, sleep_check) == 148, "OSI layout");
_Static_assert(offsetof(osi_funcs_layout, sleep_enter) == 152, "OSI layout");
_Static_assert(offsetof(rwip_rf_layout, sleep) == 44, "RF layout");

extern volatile rwip_env_layout rwip_env;
extern volatile sdk_priv_opts_layout sdk_cfg_priv_opts;
extern volatile uint32_t btdm_slp_err;
extern volatile uint32_t btdm_pwr_state;
extern const volatile osi_funcs_layout *volatile r_osi_funcs_p;
extern const volatile rwip_rf_layout rwip_rf;

extern uint32_t r_ke_sleep_check(void);
extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_sdk_config_get_bt_sleep_enable(void);
extern rwip_time_result r_rwip_time_get(void);
extern uint32_t r_rwip_half_slot_2_lpcycles(uint32_t half_slots);
extern uint32_t r_vhci_flow_off(void);
extern uint32_t r_h4tl_stop(void);
extern void r_rwble_sleep_enter(void);
extern void r_rwip_prevent_sleep_set_hack(uint16_t mask);
extern void r_ble_log_internal_x3(uint32_t code, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define CLOCK_MASK UINT32_C(0x0fffffff)
#define CLOCK_HALF_RANGE UINT32_C(0x08000000)

static int32_t cap_sleep_slots(int32_t slots, uint32_t deadline, uint32_t now)
{
    if (deadline != UINT32_MAX) {
        uint32_t forward = (deadline - now) & CLOCK_MASK;
        int32_t delta = forward <= CLOCK_HALF_RANGE
                      ? (int32_t)forward
                      : -(int32_t)((now - deadline) & CLOCK_MASK);
        if (delta < slots)
            slots = delta;
    }
    return slots;
}

uint32_t r_rwip_sleep(void)
{
    uint32_t error;

    if ((rwip_env.prevent_sleep & 1u) == 0 && r_ke_sleep_check() == 0) {
        error = 2;
        goto fail;
    }

    if (r_sdk_config_get_opts()[14] != 1 ||
        r_sdk_config_get_bt_sleep_enable() == 0) {
        error = 1;
        goto fail;
    }

    if (btdm_pwr_state != 0) {
        error = 3;
        goto fail;
    }

    if (rwip_env.prevent_sleep != 0) {
        error = 4;
        goto fail;
    }

    rwip_time_result time = r_rwip_time_get();
    uint32_t margin = rwip_env.time_margin;
    uint32_t now = (time.half_slot +
                    (UINT32_C(624) - time.fine_time < margin ? 3u : 2u))
                 & CLOCK_MASK;

    int32_t slots = sdk_cfg_priv_opts.max_sleep_slots;
    slots = cap_sleep_slots(slots, rwip_env.deadline_8, now);
    slots = cap_sleep_slots(slots, rwip_env.deadline_0, now);
    slots = cap_sleep_slots(slots, rwip_env.deadline_4, now);

    error = 6;
    if (slots <= sdk_cfg_priv_opts.min_sleep_slots)
        goto fail;

    if (r_osi_funcs_p->sleep_check(&slots) == 0)
        goto fail;

    uint32_t cycles = r_rwip_half_slot_2_lpcycles((uint32_t)slots) - 1u;
    if (cycles < rwip_env.wakeup_cycles + 1u)
        goto fail;

    error = 5;
    if (r_sdk_config_get_opts()[23] == 1 && r_vhci_flow_off() == 0)
        goto fail;

    if (r_sdk_config_get_opts()[23] == 0 && r_h4tl_stop() == 0)
        goto fail;

    btdm_pwr_state = 1;
    btdm_slp_err = 0;
    r_rwble_sleep_enter();

    MMIO32(0x60042004u) = cycles;
    MMIO32(0x6003100cu) = 8;
    if (rwip_env.skip_sleep_bit == 0)
        MMIO32(0x60042000u) |= UINT32_C(0x80000000);

    r_rwip_prevent_sleep_set_hack(16);
    rwip_rf.sleep();

    void (*sleep_enter)(uint32_t) = r_osi_funcs_p->sleep_enter;
    if (sleep_enter != NULL)
        sleep_enter(cycles);

    uint32_t sleep_control = MMIO32(0x60042000u);
    uint32_t power_state = btdm_pwr_state;
    r_ble_log_internal_x3(UINT32_C(0x200b0240), sleep_control,
                          (uint32_t)slots, power_state);
    return 2;

fail:
    btdm_slp_err = error;
    return 0;
}
