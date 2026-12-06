/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern unsigned char *volatile llc_env[];

extern uint32_t r_lld_con_count_get(void);
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_llc_cmd_stat_send(uint32_t link_id, uint32_t opcode,
                                uint32_t status);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern uint32_t r_llc_con_upd_param_in_range_hack(
    uint32_t link_id, uint32_t interval_max, uint32_t interval_min,
    uint32_t latency, uint32_t timeout);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_llc_loc_con_upd_proc_err_cb(void);
extern void r_ke_msg_send(void *msg);

static inline uint32_t load8(const void *base, unsigned offset)
{
    return ((const volatile unsigned char *)base)[offset];
}

static inline uint32_t load16(const void *base, unsigned offset)
{
    return *(const volatile alias_u16 *)((const unsigned char *)base + offset);
}

static inline void store8(void *base, unsigned offset, uint32_t value)
{
    ((volatile unsigned char *)base)[offset] = (unsigned char)value;
}

static inline void store16(void *base, unsigned offset, uint32_t value)
{
    *(volatile alias_u16 *)((unsigned char *)base + offset) = (uint16_t)value;
}

static inline void store32(void *base, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)((unsigned char *)base + offset) = value;
}

static uint32_t configured_link_bit(uint32_t link_id)
{
    const unsigned char *opts = r_sdk_config_get_opts();

    if (link_id < load8(opts, 13)) {
        const unsigned char *env = llc_env[link_id];
        if (env != 0)
            return (load8(env, 48) >> 1) & 1u;
    }
    return 0;
}

int hci_le_con_upd_cmd_handler(uint32_t link_id, const void *params,
                              uint32_t opcode)
{
    unsigned char *env = llc_env[link_id];
    const unsigned char *opts;
    const unsigned char *current;
    uint32_t status;

    if (env != 0 && load16(params, 2) <= 10u &&
        (r_lld_con_count_get() > 1u ||
         load8(env, 28) == 3u || load8(env, 29) == 3u)) {
        r_llc_cmd_stat_send(link_id, opcode, 18u);
        uint32_t arg1 = load16(params, 2);
        uint32_t arg2 = load16(env, 28);
        r_ble_log_internal_x2(UINT32_C(0x802f008e),
                              arg1 | (link_id << 24), arg2);
        return 0;
    }

    opts = r_sdk_config_get_opts();
    status = 12u;
    if (link_id >= load8(opts, 13))
        goto done;
    current = llc_env[link_id];
    if (current == 0 || (load8(current, 68) & 3u) == 3u)
        goto done;

    if (configured_link_bit(link_id) == 0 &&
        (load16(env, 66) & 1u) == 0) {
        status = 26u;
        goto done;
    }

    if ((load8(env, 69) & 16u) != 0) {
        status = 58u;
        goto done;
    }

    uint32_t timeout = load16(params, 8);
    uint32_t latency = load16(params, 6);
    uint32_t interval_min = load16(params, 2);
    uint32_t interval_max = load16(params, 4);
    if (r_llc_con_upd_param_in_range_hack(link_id, interval_max, interval_min,
                                        latency, timeout) == 0) {
        status = 18u;
        goto done;
    }

    uint32_t task = (link_id << 8) | 1u;
    void *msg = r_ke_msg_alloc(267u, task, task, 48u);
    store8(msg, 4, 5u);
    r_llc_proc_state_set(msg, link_id, 0u);

    interval_max = load16(params, 4);
    store32(msg, 0, (uint32_t)(uintptr_t)&r_llc_loc_con_upd_proc_err_cb);
    uint32_t ce_max = load16(params, 12);
    if (ce_max > (interval_max << 1))
        ce_max = interval_max << 1;
    interval_min = load16(params, 2);
    store16(msg, 18, ce_max);

    uint32_t ce_min = load16(params, 10);
    if (ce_min > (interval_min << 1))
        ce_min = interval_min << 1;
    store16(msg, 16, ce_min);

    latency = load16(params, 6);
    store16(msg, 8, interval_min);
    store16(msg, 10, interval_max);
    store16(msg, 12, latency);
    store16(msg, 14, load16(params, 8));

    store8(msg, 44, configured_link_bit(link_id) ^ 1u);
    store8(msg, 45, 1u);
    store8(msg, 46, 1u);
    r_ke_msg_send(msg);
    store8(env, 69, load8(env, 69) | 16u);
    status = 0;

done:
    r_llc_cmd_stat_send(link_id, opcode, status);
    if (env != 0) {
        uint32_t flags = load16(env, 66);
        uint32_t state = load8(env, 69);
        r_ble_log_internal_x2(UINT32_C(0x802f008f),
                              (flags << 16) | state,
                              (link_id << 8) | status);
    }
    return 0;
}
