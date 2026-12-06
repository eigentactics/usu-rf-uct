/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint8_t byte;
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*coex_callback)(uint32_t, uint32_t, uint32_t);

extern byte *volatile p_llm_env;
extern coex_callback const volatile *volatile bt_rf_coex_hooks_p;
extern const byte sdk_cfg_priv_opts[];

extern uint32_t r_llm_adv_hdl_to_id(uint32_t, uint32_t);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_llm_per_adv_slot_dur(uint32_t, uint32_t);
extern uint32_t r_sch_plan_req(void *);
extern void r_sch_plan_set_hack(void *);
extern void r_sch_plan_rem(void *);
extern uint32_t r_lld_per_adv_start(uint32_t, void *);
extern uint32_t r_lld_per_adv_stop(uint32_t);
extern void r_lld_adv_sync_info_update(uint32_t, uint32_t, uint32_t);

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");

struct plan_request {
    uint32_t interval_min;
    uint32_t interval_max;
    uint32_t duration_min;
    uint32_t duration_max;
    uint16_t activity;
    uint16_t field_18;
    uint32_t interval;
    uint32_t offset;
};

struct start_parameters {
    uint16_t interval;
    uint16_t field_2;
    uint32_t field_4;
    uint16_t offset;
    uint8_t field_10;
    uint8_t field_11;
    uint8_t field_12;
};

_Static_assert(offsetof(struct plan_request, interval) == 20 &&
               offsetof(struct plan_request, offset) == 24 &&
               sizeof(struct plan_request) == 28, "planner layout");
_Static_assert(offsetof(struct start_parameters, field_4) == 4 &&
               offsetof(struct start_parameters, offset) == 8 &&
               offsetof(struct start_parameters, field_12) == 12 &&
               sizeof(struct start_parameters) == 16, "start layout");

static inline uint32_t get8(const byte *p, size_t off)
{
    return *(const volatile byte *)(p + off);
}

static inline uint32_t get16(const byte *p, size_t off)
{
    return *(const volatile alias_u16 *)(p + off);
}

static inline uint32_t get32(const byte *p, size_t off)
{
    return *(const volatile alias_u32 *)(p + off);
}

static inline void put8(byte *p, size_t off, uint32_t value)
{
    *(volatile byte *)(p + off) = (byte)value;
}

static inline void put16(byte *p, size_t off, uint32_t value)
{
    *(volatile alias_u16 *)(p + off) = (uint16_t)value;
}

static inline void put32(byte *p, size_t off, uint32_t value)
{
    *(volatile alias_u32 *)(p + off) = value;
}

static inline byte *getptr(const byte *p, size_t off)
{
    return (byte *)(uintptr_t)get32(p, off);
}

static inline byte *activity_table(void)
{
    return getptr(p_llm_env, 8);
}

static inline void notify_coex(uint32_t activity, uint32_t enabled)
{
    coex_callback const volatile *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_callback fn = hooks[0];
        if (fn != NULL)
            fn(activity, 4, enabled);
    }
}

uint32_t f_hci_le_set_per_adv_en_cmd_handler(const void *parameters,
                                            uint32_t opcode)
{
    const byte *cmd = parameters;
    uint32_t status;
    byte *env = p_llm_env;

    if (get8(env, 215) == 1) {
        status = 12;
        goto complete;
    }
    put8(env, 215, 2);

    status = 18;
    if (get8(cmd, 0) > 1)
        goto complete;
    uint32_t handle = get8(cmd, 1);
    if (handle > 239)
        goto complete;

    uint32_t adv_id = r_llm_adv_hdl_to_id(handle, 0);
    if (adv_id == 255) {
        r_ble_log_internal_x1(0x802e01a6u, 0xff42u);
        status = 66;
        goto complete;
    }

    uint32_t adv_off = adv_id * 68u;
    byte *table = activity_table();
    byte *adv = table + adv_off;
    uint32_t per_id = get8(adv, 61);
    if (per_id == 255) {
        r_ble_log_internal_x1(0x802e01a7u, (adv_id << 8) | 0x00ff0042u);
        status = 66;
        goto complete;
    }

    uint32_t per_off = per_id * 68u;
    byte *per = table + per_off;
    uint32_t pending = get16(per, 44);
    if (pending != 0) {
        r_ble_log_internal_x2(0x802e01a8u,
                              (adv_id << 24) | 0x000c0000u | pending,
                              per_id);
        status = 12;
        goto complete;
    }

    if (get8(cmd, 0) != 0) {
        byte *adv_params = getptr(adv, 0);
        uint32_t props = get16(adv_params, 2);
        if ((props & 0x33u) != 0) {
            r_ble_log_internal_x1(0x802e01a9u, 0x000c0000u | props);
            status = 12;
            goto complete;
        }

        uint32_t state = get8(per, 64);
        if (state == 13) {
            r_ble_log_internal_x1(0x802e01aau,
                                  0x000d000cu | (per_id << 8));
            status = 12;
            goto complete;
        }
        if (state == 10) {
            put8(per, 64, 11);
            r_ble_log_internal_x1(0x404e01abu, 0x0b00u | per_id);
        }

        if ((get16(adv_params, 2) & 0x13u) != 0)
            goto finish;
        table = activity_table();
        adv = table + adv_off;
        if (get8(adv, 64) != 2)
            goto finish;
        per = table + per_off;
        if (get8(per, 64) != 11)
            goto finish;

        byte *per_params = getptr(per, 0);
        adv_params = getptr(adv, 0);

        _Alignas(16) struct plan_request req;
        uint32_t data_length = get16(per, 42);
        uint32_t interval_max = get16(per_params, 4);
        uint32_t phy = get8(adv_params, 23);
        req.interval_max = interval_max << 1;
        req.interval_min = get16(per_params, 2) << 1;
        uint32_t duration = r_llm_per_adv_slot_dur(data_length, phy);
        req.duration_min = duration;
        req.duration_max = duration;
        req.field_18 = 0;
        req.activity = (uint16_t)per_id;

        if (r_sch_plan_req(&req) != 0) {
            r_ble_log_internal_x3(0x802e01acu, req.interval_max,
                                  req.duration_min, (per_id << 8) | 13u);
            status = 13;
            goto complete;
        }

        _Alignas(16) struct start_parameters start;
        start.field_2 = (uint16_t)get16(per_params, 6);
        start.interval = (uint16_t)(req.interval >> 1);
        start.offset = (uint16_t)req.offset;
        start.field_4 = get32(activity_table() + per_off, 40);
        start.field_10 = (uint8_t)get8(adv_params, 11);
        start.field_11 = (uint8_t)get8(adv_params, 20);
        start.field_12 = (uint8_t)get8(adv_params, 23);

        status = r_lld_per_adv_start(per_id, &start);
        if (status != 0)
            goto complete;

        per = activity_table() + per_off;
        put8(per, 64, 12);
        r_ble_log_internal_x1(0x404e01adu, 0x0c00u | per_id);
        r_lld_adv_sync_info_update(adv_id, per_id, start.interval);

        uint32_t offset = req.offset;
        put16(per, 32, per_id);
        put32(per, 36, 0);
        put32(per, 20, offset);
        uint32_t interval = req.interval;
        put8(per, 34, 0);
        put32(per, 16, interval);
        put32(per, 24, req.duration_min);
        put32(per, 28, req.duration_max);
        r_sch_plan_set_hack(per + 12);
        notify_coex(per_id, 1);
    } else {
        uint32_t state = get8(per, 64);
        if (state == 11) {
            put8(per, 64, 10);
            r_ble_log_internal_x1(0x404e01aeu, 0x0a00u | per_id);
            goto finish;
        }
        if (state != 12) {
            status = (get16(sdk_cfg_priv_opts, 14) & 0x10u) ? 254u : 12u;
            goto complete;
        }

        status = r_lld_per_adv_stop(per_id);
        if (status == 0) {
            adv = activity_table() + adv_off;
            if ((get16(getptr(adv, 0), 2) & 3u) == 0 &&
                get8(adv, 64) == 2)
                r_lld_adv_sync_info_update(adv_id, per_id, 0);

            per = activity_table() + per_off;
            put8(per, 64, 13);
            r_ble_log_internal_x1(0x404e01afu, 0x0d00u | per_id);
            notify_coex(per_id, 0);
        }
        r_sch_plan_rem(activity_table() + per_off + 12);
        if (status != 0)
            goto complete;
    }

finish:
    if (get8(cmd, 0) == 0)
        return 0;
    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
