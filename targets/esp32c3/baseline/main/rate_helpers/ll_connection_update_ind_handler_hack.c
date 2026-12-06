/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

typedef void *volatile *dispatch_table;
typedef uint32_t (*range_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t);
typedef uint32_t (*proc_id_fn)(uint32_t, uint32_t);
typedef void *(*proc_get_fn)(uint32_t, uint32_t);
typedef void (*proc_register_fn)(uint32_t, uint32_t, void *);
typedef void (*proc_state_fn)(void *, uint32_t, uint32_t);
typedef void (*continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef const void *(*config_fn)(void);

static inline dispatch_table load_table(void **volatile *symbol)
{
    return *symbol;
}

static inline uint16_t load_u16(const volatile uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static inline void store_u16(volatile uint8_t *p, unsigned offset,
                             uint16_t value)
{
    *(volatile alias_u16 *)(p + offset) = value;
}

static void copy_update(volatile uint8_t *proc, const volatile uint8_t *pdu)
{
    store_u16(proc, 40, load_u16(pdu, 4));
    store_u16(proc, 12, load_u16(pdu, 6));
    store_u16(proc, 14, load_u16(pdu, 8));
    store_u16(proc, 36, load_u16(pdu, 10));
    store_u16(proc, 34, load_u16(pdu, 2));
    proc[38] = pdu[1];
}

uint32_t ll_connection_update_ind_handler_hack(uint32_t link_id, void *param,
                                               uint32_t event_counter)
{
    const volatile uint8_t *pdu = param;
    const volatile uint8_t *env = (const volatile uint8_t *)(uintptr_t)
        *(const volatile alias_u32 *)(llc_env + 4u * link_id);
    dispatch_table ip = load_table(&r_ip_funcs_p);

    uint32_t interval = load_u16(pdu, 4);
    uint32_t timeout = load_u16(pdu, 8);
    uint32_t latency = load_u16(pdu, 6);
    if (!((range_fn)ip[1512 / 4])(link_id, interval, interval, latency,
                                  timeout))
        return 32;

    interval = load_u16(pdu, 4);
    if (interval < load_u16(pdu, 2))
        return 32;

    int32_t window = pdu[1];
    if (window == 0 || window > (interval > 9 ? 8 : (int32_t)interval - 1))
        return 32;

    if (load_u16(env, 66) & 1u)
        return 36;

    if ((uint16_t)(event_counter - load_u16(pdu, 10)) <= 0x7ffeu) {
        dispatch_table plf = load_table(&r_plf_funcs_p);
        const volatile uint8_t *config = ((config_fn)plf[240 / 4])();
        if (config[29] & 1u)
            return 40;

        if (*(const volatile alias_i32 *)g_bt_plf_log_level > 2)
            ets_printf("con_upd: %u %u %u\n", link_id, event_counter, (unsigned)load_u16(pdu, 10));
    }

    ip = load_table(&r_ip_funcs_p);
    uint32_t local_id = ((proc_id_fn)ip[1656 / 4])(link_id, 0);
    ip = load_table(&r_ip_funcs_p);
    if (local_id == 5) {
        volatile uint8_t *proc = ((proc_get_fn)ip[1652 / 4])(link_id, 0);
        copy_update(proc, pdu);
        ip = load_table(&r_ip_funcs_p);
        ((continue_fn)ip[1524 / 4])(link_id, 3, 0);
        return 0;
    }

    uint32_t remote_id = ((proc_id_fn)ip[1656 / 4])(link_id, 1);
    uint32_t state = 9;
    if (remote_id == 0) {
        dispatch_table modules = load_table(&r_modules_funcs_p);
        volatile uint8_t *proc =
            ((alloc_fn)modules[200 / 4])(267, 1, 1, 48);

        ip = load_table(&r_ip_funcs_p);
        proc[4] = 5;
        void *error_cb = ip[1540 / 4];
        proc_register_fn register_proc = (proc_register_fn)ip[1660 / 4];
        proc[45] = 0;
        *(volatile alias_u32 *)proc = (uint32_t)(uintptr_t)error_cb;
        proc[46] = 0;
        store_u16(proc, 22, UINT16_MAX);
        register_proc(link_id, 1, (void *)proc);
        state = 7;
    }

    ip = load_table(&r_ip_funcs_p);
    if (((proc_id_fn)ip[1656 / 4])(link_id, 1) != 5)
        return 36;

    ip = load_table(&r_ip_funcs_p);
    void *proc = ((proc_get_fn)ip[1652 / 4])(link_id, 1);
    ip = load_table(&r_ip_funcs_p);
    ((proc_state_fn)ip[1668 / 4])(proc, link_id, state);
    copy_update(proc, pdu);
    ((volatile uint8_t *)proc)[44] = 1;
    ip = load_table(&r_ip_funcs_p);
    ((continue_fn)ip[1536 / 4])(link_id, state, 0);
    return 0;
}
