/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef uint16_t halfword_alias __attribute__((__may_alias__));
typedef uint8_t *byte_pointer_alias __attribute__((__may_alias__));

extern uint8_t *volatile p_llm_env;
extern const uint8_t sdk_cfg_priv_opts[];
extern const uint8_t co_null_bdaddr[];

struct coex_hooks {
    void (*scan)(uint32_t activity, uint32_t event, uint32_t enabled);
};

extern const volatile struct coex_hooks *volatile bt_rf_coex_hooks_p;

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_lld_scan_stop(void);
extern void r_lld_scan_params_update(uint32_t duration, uint32_t period,
                                     const uint8_t *address);
extern uint32_t r_lld_res_list_is_empty(void);
extern uint32_t r_co_bdaddr_compare(const uint8_t *lhs, const uint8_t *rhs);
extern void r_llm_env_adv_dup_filt_init_eco(void);
extern void r_llm_env_adv_dup_filt_deinit_eco(void);
extern uint32_t r_llm_activity_free_get(uint8_t *activity);
extern uint8_t *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                               uint32_t size);
extern void r_ke_timer_clear(uint32_t id, uint32_t task);
extern void r_llm_scan_start_eco(uint32_t activity, uint32_t extended);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4, "requires ILP32");

static inline uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline void store8(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline uint16_t load16(const uint8_t *p)
{
    return *(const volatile halfword_alias *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(volatile halfword_alias *)p = value;
}

static inline uint8_t *load_pointer(const uint8_t *p)
{
    return *(const volatile byte_pointer_alias *)p;
}

static inline void store_pointer(uint8_t *p, uint8_t *value)
{
    *(volatile byte_pointer_alias *)p = value;
}

static inline uint8_t *activity_at(uint8_t *env, uint8_t activity)
{
    return load_pointer(env + 8) + 68u * activity;
}

static void notify_coex(const uint8_t *activity, uint32_t enabled)
{
    const volatile struct coex_hooks *hooks = bt_rf_coex_hooks_p;

    if (hooks != NULL) {
        void (*scan)(uint32_t, uint32_t, uint32_t) = hooks->scan;
        if (scan != NULL)
            scan(*activity, 3, enabled);
    }
}

int f_hci_le_set_ext_scan_en_cmd_handler(const uint8_t *cmd, uint32_t opcode)
{
    uint8_t *env = p_llm_env;
    uint8_t activity = 0;
    uint32_t status;
    uint8_t enable;
    uint8_t duplicates;
    uint16_t period;
    bool update = false;

    if (load8(env + 215) == 1) {
        status = 12;
        goto complete;
    }
    store8(env + 215, 2);

    for (;;) {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (activity >= load8(opts + 13))
            break;

        uint8_t state = load8(activity_at(p_llm_env, activity) + 64);
        if ((uint8_t)(state - 6) <= 2)
            break;

        activity = (uint8_t)(activity + 1);
    }

    enable = load8(cmd);
    if (enable == 0) {
        const uint8_t *opts = r_sdk_config_get_opts();

        if (activity < load8(opts + 13) &&
            load8(activity_at(p_llm_env, activity) + 64) == 7) {
            uint32_t stop_status = r_lld_scan_stop();
            uint8_t *slot = activity_at(p_llm_env, activity);

            if (stop_status == 0) {
                store8(slot + 64, 8);
                r_ble_log_internal_x1(0x404e0205u, 0x800u | activity);
                notify_coex(&activity, 0);
                return 0;
            }

            store8(slot + 64, 6);
            r_ble_log_internal_x1(0x404e0206u, 0x600u | activity);
            r_ke_timer_clear(3, 0);
            r_llm_env_adv_dup_filt_deinit_eco();
            status = 0;
        } else {
            status = (load16(sdk_cfg_priv_opts + 14) & 8u) ? 254u : 12u;
        }
        goto complete;
    }

    status = 18;
    if (enable != 1)
        goto complete;

    duplicates = load8(cmd + 1);
    if (duplicates > 2)
        goto complete;

    period = load16(cmd + 4);
    if (duplicates == 2) {
        uint16_t duration = load16(cmd + 2);
        if (period == 0 || duration == 0) {
            r_ble_log_internal_x2(0x802e0207u,
                                  ((uint32_t)duration << 16) | period, 530);
            goto complete;
        }
    }

    if (period != 0 && load16(cmd + 2) >= ((uint32_t)period << 7))
        goto complete;

    {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (activity >= load8(opts + 13)) {
            status = r_llm_activity_free_get(&activity);
            if (status != 0)
                goto complete;
        } else {
            uint8_t *slot = activity_at(p_llm_env, activity);
            uint8_t state = load8(slot + 64);

            if (state == 8) {
                r_ble_log_internal_x1(0x802e0208u,
                                      ((uint32_t)activity << 8) | 12u);
                status = 12;
                goto complete;
            }

            uint8_t *params = load_pointer(slot);
            if (state == 7) {
                /* An active slot with no parameters violates the controller invariant. */
                if (params == NULL)
                    __builtin_trap();

                env = p_llm_env;
                params = load_pointer(activity_at(env, activity));
                const uint8_t *address = (load8(params) & 2u) ? env + 18 : NULL;
                uint16_t new_period = load16(cmd + 4);
                uint16_t new_duration = load16(cmd + 2);
                r_lld_scan_params_update(new_duration, new_period, address);
                update = true;
            }
        }
    }

    if (!update) {
        uint8_t *slot = activity_at(p_llm_env, activity);
        if (load_pointer(slot) == NULL) {
            uint8_t *allocated = r_ke_msg_alloc(0, 0, 0, 16);
            env = p_llm_env;
            store_pointer(slot, allocated);

            slot = activity_at(env, activity);
            uint8_t *params = load_pointer(slot);
            store16(params, 0);
            store16(params + 6, 16);
            store16(params + 8, 16);
            store8(params + 4, 0);
            store8(params + 2, 1);
            store8(slot + 64, 6);
            r_ble_log_internal_x1(0x404e0209u, 0x600u | activity);
        }

        env = p_llm_env;
        uint8_t *params = load_pointer(activity_at(env, activity));
        if (load8(params) == 1 &&
            r_co_bdaddr_compare(env + 18, co_null_bdaddr) != 0) {
            r_ble_log_internal_x1(0x802e020au,
                                  ((uint32_t)load8(params) << 8) | status);
            goto complete;
        }

        if (load8(params) == 3 && r_lld_res_list_is_empty() != 0) {
            env = p_llm_env;
            if (r_co_bdaddr_compare(env + 18, co_null_bdaddr) != 0) {
                r_ble_log_internal_x1(0x802e020bu,
                                      ((uint32_t)load8(params) << 8) | status);
                goto complete;
            }
        }
    }

    {
        uint8_t filter_enabled = load8(cmd + 1) != 0;
        if (filter_enabled)
            r_llm_env_adv_dup_filt_init_eco();

        env = p_llm_env;
        duplicates = load8(cmd + 1);
        uint8_t flags = load8(env + 212);
        uint8_t selected = activity;
        store8(env + 212, (uint8_t)((flags & 0xfcu) | filter_enabled |
                                    ((duplicates == 2) ? 2u : 0u)));

        uint8_t *slot = activity_at(env, selected);
        store16(slot + 40, load16(cmd + 2));
        store16(slot + 42, load16(cmd + 4));

        if (!update) {
            r_llm_scan_start_eco(selected, 1);
            selected = activity;
            store8(activity_at(p_llm_env, selected) + 64, 7);
            r_ble_log_internal_x1(0x404e020cu, 0x700u | selected);
            notify_coex(&activity, 1);
        }
    }
    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
