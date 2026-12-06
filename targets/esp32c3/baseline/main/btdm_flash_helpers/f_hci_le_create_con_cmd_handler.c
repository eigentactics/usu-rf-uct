/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(long) == 4, "requires the RV32 ILP32 ABI");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__,
               "requires little-endian byte order");

typedef uint8_t byte;
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern byte *volatile p_llm_env;
extern volatile uint16_t g_ble_con_interval_min;
extern const byte co_null_bdaddr[6];

typedef void (*coex_hook)(uint32_t, uint32_t, uint32_t);
extern coex_hook volatile *volatile bt_rf_coex_hooks_p;

extern const byte *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern uint32_t r_llm_is_dev_connected(const byte *, uint32_t);
extern void lld_peer_rpa_to_id(byte *, byte *);
extern uint32_t r_co_bdaddr_compare(const byte *, const byte *);
extern uint32_t r_llm_activity_free_get(byte *);
extern uint32_t r_sch_plan_req(void *);
extern void r_assert_err(const char *, const char *, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern byte *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_init_start_hack(void *);
extern void r_llm_cmd_stat_send(uint32_t, uint32_t);

/* Keep the explicit external calls rather than expanding a memcpy builtin. */
extern void *external_memcpy(void *, const void *, size_t) __asm__("memcpy");

/*
 * The listing gives the .LC0 relocation, but not the string bytes.
 * Supply the original string under this symbol to reproduce the assertion
 * diagnostics. Neither assertion is reached with valid parameters and state.
 */
static const char llm_init_create_con_lc0[] = "llm_init.c"; /* retail .LC0 */

static inline uint32_t get8(const void *p)
{
    return *(const volatile byte *)p;
}

static inline uint32_t get16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void put8(void *p, uint32_t v)
{
    *(volatile byte *)p = (byte)v;
}

static inline void put16(void *p, uint32_t v)
{
    *(volatile alias_u16 *)p = (uint16_t)v;
}

static inline void put32(void *p, uint32_t v)
{
    *(volatile alias_u32 *)p = v;
}

static inline byte *getptr(const void *p)
{
    return (byte *)(uintptr_t)get32(p);
}

static inline byte *activity_table(const byte *env)
{
    return getptr(env + 8);
}

static inline uint32_t event_length(uint32_t requested, uint32_t interval)
{
    uint32_t n = requested < interval ? requested : interval;
    return n < 5 ? 5 : n;
}

int f_hci_le_create_con_cmd_handler(const byte *cmd, uint32_t opcode)
{
    /*
     * Preserve the relative offsets of the address, scheduler request, and
     * initiator arguments. Bytes not written by the original stay untouched.
     */
    _Alignas(16) byte scratch[120];
    byte *const index = scratch + 6;
    byte *const peer_type = scratch + 7;
    byte *const peer = scratch + 8;
    byte *const plan = scratch + 16;
    byte *const init = scratch + 48;
    byte *env = p_llm_env;
    byte *table;
    byte *slot;
    byte *msg;
    const byte *opts;
    const byte *peer_in;
    uint32_t i, status, own, filter;
    uint32_t scan_interval, scan_window;
    uint32_t int_min, int_max, timeout, latency, ce_min, ce_max;

    put8(index, 0);
    if (get8(env + 215) == 2) {
        status = 12;
        goto send_status;
    }

    put8(env + 215, 1);
    for (;;) {
        opts = r_sdk_config_get_opts();
        i = get8(index);
        if (i >= get8(opts + 13))
            break;
        table = activity_table(p_llm_env);
        if (get8(table + 68 * i + 64) == 5)
            break;
        put8(index, i + 1);
    }

    opts = r_sdk_config_get_opts();
    i = get8(index);
    if (i < get8(opts + 13)) {
        r_ble_log_internal_x1(0x802e01d9u, (i << 8) | 12u);
        status = 12;
        goto send_status;
    }

    filter = get8(cmd + 4);
    i = get8(cmd + 5);
    peer_in = cmd + 6;
    if (filter == 0 && r_llm_is_dev_connected(peer_in, i) != 0) {
        r_ble_log_internal_x1(0x802e01dau, (get8(cmd + 4) << 8) | 11u);
        status = 11;
        goto send_status;
    }

    put8(peer_type, get8(cmd + 5));
    external_memcpy(peer, peer_in, 6);
    if (get8(p_llm_env + 198) != 0)
        lld_peer_rpa_to_id(peer, peer_type);

    scan_window = get16(cmd + 2);
    scan_interval = get16(cmd);
    if (scan_interval < scan_window)
        goto invalid_parameters;

    int_min = get16(cmd + 14);
    int_max = get16(cmd + 16);
    if (int_max < int_min ||
        (uint16_t)(scan_window - 4u) > 0x3ffcu ||
        (uint16_t)(scan_interval - 4u) > 0x3ffcu)
        goto invalid_parameters;

    ce_min = get16(cmd + 22);
    ce_max = get16(cmd + 24);
    if (ce_max < ce_min ||
        int_min < g_ble_con_interval_min ||
        int_max > 3200u)
        goto invalid_parameters;

    timeout = get16(cmd + 20);
    if ((uint16_t)(timeout - 10u) > 3190u)
        goto invalid_parameters;

    latency = get16(cmd + 18);
    if (latency > 499u || get8(peer_type) > 3u)
        goto invalid_parameters;

    own = get8(cmd + 12);
    if (own > 3u || (latency + 1u) * int_max >= 4u * timeout)
        goto invalid_parameters;

    if ((own & 1u) && r_co_bdaddr_compare(p_llm_env + 18, co_null_bdaddr)) {
        r_ble_log_internal_x1(0x802e01dcu, (get8(cmd + 12) << 8) | 18u);
        status = 18;
        goto send_status;
    }

    status = r_llm_activity_free_get(index);
    if (status != 0) {
        r_ble_log_internal_x1(0x802e01ddu, (get8(index) << 8) | status);
        goto send_status;
    }

    int_min = 2u * get16(cmd + 14);
    int_max = 2u * get16(cmd + 16);
    ce_min = event_length(get16(cmd + 22), int_min);
    ce_max = event_length(get16(cmd + 24), int_max);
    put32(plan + 0, int_min);
    i = get8(index);
    put32(plan + 4, int_max);
    put32(plan + 8, ce_min);
    put32(plan + 12, ce_max);
    put16(plan + 18, 0);
    put16(plan + 16, i);

    status = r_sch_plan_req(plan);
    i = get8(index);
    if (status != 0) {
        r_ble_log_internal_x1(0x802e01deu, (i << 8) | 13u);
        status = 13;
        goto send_status;
    }

    if (get32(activity_table(p_llm_env) + 68 * i) != 0)
        r_assert_err(NULL, llm_init_create_con_lc0, 218);

    i = get8(index);
    slot = activity_table(p_llm_env) + 68 * i;
    msg = r_ke_msg_alloc(0, 0, 0, 58);
    put32(slot, (uintptr_t)msg);

    i = get8(index);
    env = p_llm_env;
    table = activity_table(env);
    msg = getptr(table + 68 * i);
    if (msg != NULL) {
        put8(msg + 9, 1);
        put16(msg + 10, get16(cmd));
        put16(msg + 12, get16(cmd + 2));
        put8(msg, get8(cmd + 4));
        own = get8(cmd + 12);
        i = get8(peer_type);
        put8(msg + 1, own);
        put8(msg + 2, i);
        external_memcpy(msg + 3, peer, 6);

        put16(msg + 14, get16(cmd + 14));
        put16(msg + 16, get16(cmd + 16));
        put16(msg + 18, get16(cmd + 18));
        timeout = get16(cmd + 20);
        put16(msg + 22, ce_min);
        put16(msg + 24, ce_max);
        put16(msg + 20, timeout);

        if (own == 0 || own == 2) {
            slot = table + 68 * get8(index);
            put32(slot + 4, get32(env + 12));
            put16(slot + 8, get16(env + 16));
        } else if (own == 1 || own == 3) {
            slot = table + 68 * get8(index);
            external_memcpy(slot + 4, env + 18, 6);
        } else {
            r_assert_param(own, 0, llm_init_create_con_lc0, 260);
        }
    }

    i = get8(index);
    slot = activity_table(p_llm_env) + 68 * i;
    put8(slot + 64, 5);
    r_ble_log_internal_x1(0x404e01dfu, i | 0x500u);

    external_memcpy(init + 6, peer, 6);
    env = p_llm_env;
    external_memcpy(init + 12, env + 29, 5);

    put8(init + 18, 1);
    scan_interval = get16(cmd);
    i = get8(index);
    put16(init + 24, scan_interval);
    scan_window = get16(cmd + 2);
    put8(init + 19, i);
    put16(init + 26, scan_window);
    put16(init + 28, get32(plan + 20) >> 1);
    put16(init + 30, get32(plan + 24));
    put16(init + 32, get16(cmd + 18));
    put16(init + 34, get16(cmd + 20));
    put8(init + 20, get8(cmd + 12));
    put8(init + 21, get8(peer_type));
    put8(init + 22, get8(cmd + 4));

    slot = activity_table(env) + 68 * i;
    {
        uint32_t addr_lo = get32(slot + 4);
        uint32_t addr_hi = get16(slot + 8);
        put8(init + 17, 0);
        put32(init + 0, addr_lo);
        put16(init + 4, addr_hi);
    }
    put8(init + 60, get8(env + 198));

    {
        coex_hook volatile *hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL) {
            coex_hook hook = hooks[0];
            if (hook != NULL)
                hook(i, 1, 1);
        }
    }

    status = r_lld_init_start_hack(init);
    if (status != 0) {
        r_ble_log_internal_x1(0x802e01e0u, status);
        status = 3;
    }
    goto send_status;

invalid_parameters:
    r_ble_log_internal_x1(0x802e01dbu, 18);
    status = 18;

send_status:
    r_llm_cmd_stat_send(opcode, status);
    return 0;
}
