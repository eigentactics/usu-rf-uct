/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **bt_rf_coex_hooks_p;

/* The configuration is accessed inline at the symbol, not through a pointer. */
extern const uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t read8(const uint8_t *p, unsigned offset)
{
    return *(const volatile uint8_t *)(p + offset);
}

static inline uint16_t read16(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static inline uint32_t read32(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u32 *)(p + offset);
}

static inline void write8(uint8_t *p, unsigned offset, uint8_t value)
{
    *(volatile uint8_t *)(p + offset) = value;
}

static inline void write16(uint8_t *p, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)(p + offset) = value;
}

static inline void write32(uint8_t *p, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)(p + offset) = value;
}

static inline uint8_t *llm_env(void)
{
    return *(void *volatile *)&p_llm_env;
}

static inline uint8_t *activity_table(void)
{
    return (uint8_t *)(uintptr_t)read32(llm_env(), 8);
}

static inline void **ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

#define IP_FN(table, offset, type) ((type)((table)[(offset) / 4u]))

typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
typedef uint32_t (*duration_fn)(uint32_t, uint32_t);
typedef uint32_t (*request_fn)(void *);
typedef uint32_t (*start_fn)(uint32_t, void *);
typedef uint32_t (*stop_fn)(uint32_t);
typedef void (*link_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*plan_fn)(void *);
typedef void (*complete_fn)(uint32_t, uint32_t);
typedef void (*coex_fn)(uint32_t, uint32_t, uint32_t);

struct plan_request {
    uint32_t interval_min;
    uint32_t interval_max;
    uint32_t duration_min;
    uint32_t duration_max;
    uint16_t activity;
    uint16_t reserved;
    uint32_t interval;
    uint32_t offset;
};

struct start_args {
    uint16_t interval;
    uint16_t parameter;
    uint32_t data;
    uint16_t offset;
    uint8_t field_11;
    uint8_t field_20;
    uint8_t field_23;
};

static inline void notify_coex(uint32_t activity, uint32_t enabled)
{
    void **hooks = *(void **volatile *)&bt_rf_coex_hooks_p;
    if (hooks != 0) {
        coex_fn callback = (coex_fn)hooks[0];
        if (callback != 0)
            callback(activity, 4, enabled);
    }
}

uint32_t f_hci_le_set_per_adv_en_cmd_handler(void *command, uint32_t opcode)
{
    const uint8_t *cmd = command;
    uint8_t *env = llm_env();
    uint8_t mode = read8(env, 215);
    void **ip = ip_table();
    uint32_t status;
    uint32_t adv_id, per_id, adv_offset, per_offset;
    uint8_t *base, *adv, *per;
    uint8_t state;

    if (mode == 1)
        goto disallowed;

    write8(env, 215, 2);
    status = 18;
    if (read8(cmd, 0) > 1)
        goto complete;
    uint32_t handle = read8(cmd, 1);
    if (handle > 239)
        goto complete;

    adv_id = IP_FN(ip, 1348, lookup_fn)(handle, 0);
    status = 66;
    if (adv_id == 255)
        goto complete;

    adv_offset = adv_id * 68u;
    base = activity_table();
    adv = base + adv_offset;
    per_id = read8(adv, 61);
    if (per_id == 255)
        goto complete;

    per_offset = per_id * 68u;
    per = base + per_offset;
    if (read16(per, 44) != 0)
        goto disallowed;

    if (read8(cmd, 0) != 0) {
        const uint8_t *adv_params = (const uint8_t *)(uintptr_t)read32(adv, 0);
        uint16_t properties = read16(adv_params, 2);

        if ((properties & 51u) != 0)
            goto disallowed;
        state = read8(per, 64);
        if (state == 13)
            goto disallowed;
        if (state == 10)
            write8(per, 64, 11);

        ip = ip_table();
        status = 0;
        if ((properties & 19u) != 0 ||
            read8(adv, 64) != 2 ||
            read8(per, 64) != 11)
            goto complete;

        const uint8_t *per_params = (const uint8_t *)(uintptr_t)read32(per, 0);
        uint32_t length = read16(per, 42);
        uint32_t phy = read8(adv_params, 23);
        struct plan_request request;
        struct start_args args;

        request.interval_max = (uint32_t)read16(per_params, 4) * 2u;
        request.interval_min = (uint32_t)read16(per_params, 2) * 2u;
        uint32_t duration = IP_FN(ip, 1364, duration_fn)(length, phy);

        ip = ip_table();
        request.duration_min = duration;
        request.duration_max = duration;
        request.reserved = 0;
        request.activity = (uint16_t)per_id;
        if (IP_FN(ip, 1784, request_fn)(&request) != 0) {
            status = 13;
            goto complete;
        }

        args.parameter = read16(per_params, 6);
        args.interval = (uint16_t)(request.interval >> 1);
        args.offset = (uint16_t)request.offset;
        args.data = read32(activity_table() + per_offset, 40);
        args.field_11 = read8(adv_params, 11);
        args.field_20 = read8(adv_params, 20);
        args.field_23 = read8(adv_params, 23);
        status = IP_FN(ip_table(), 776, start_fn)(per_id, &args);
        if (status != 0)
            goto complete;

        per = activity_table() + per_offset;
        uint32_t interval = args.interval;
        write8(per, 64, 12);
        IP_FN(ip_table(), 496, link_fn)(adv_id, per_id, interval);

        uint32_t offset = request.offset;
        write8(per, 34, 0);
        write16(per, 32, (uint16_t)per_id);
        write32(per, 20, offset);
        interval = request.interval;
        write32(per, 36, 0);
        write32(per, 16, interval);
        write32(per, 24, request.duration_min);
        write32(per, 28, request.duration_max);
        IP_FN(ip_table(), 1788, plan_fn)(per + 12);
        notify_coex(per_id, 1);
    } else {
        state = read8(per, 64);
        if (state == 11) {
            write8(per, 64, 10);
            return 0;
        }

        ip = ip_table();
        if (state != 12) {
            if ((read16(sdk_cfg_priv_opts_bytes, 14) & 16u) != 0) {
                status = 254;
                goto complete;
            }
            goto disallowed;
        }

        status = IP_FN(ip, 780, stop_fn)(per_id);
        if (status == 0) {
            adv = activity_table() + adv_offset;
            const uint8_t *adv_params =
                (const uint8_t *)(uintptr_t)read32(adv, 0);
            if ((read16(adv_params, 2) & 3u) == 0 && read8(adv, 64) == 2)
                IP_FN(ip_table(), 496, link_fn)(adv_id, per_id, 0);

            write8(activity_table() + per_offset, 64, 13);
            notify_coex(per_id, 0);
        }

        per = activity_table() + per_offset;
        IP_FN(ip_table(), 1780, plan_fn)(per + 12);
        if (status != 0)
            goto complete;
    }

    if (read8(cmd, 0) == 0)
        return 0;
    status = 0;
    goto complete;

disallowed:
    status = 12;
complete:
    IP_FN(ip_table(), 1208, complete_fn)(opcode, status);
    return 0;
}
