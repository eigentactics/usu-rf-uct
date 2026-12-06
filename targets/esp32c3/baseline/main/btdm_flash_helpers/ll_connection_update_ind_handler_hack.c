/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *llc_env[];
extern int32_t g_bt_plf_log_level;

extern uint32_t r_llc_con_upd_param_in_range_hack(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern const void *r_sdk_config_get_opts_ext(void);
extern int ets_printf(const char *, ...);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_llc_proc_id_get(uint32_t, uint32_t);
extern void *r_llc_proc_get(uint32_t, uint32_t);
extern void r_llc_loc_con_upd_proc_continue_hack(uint32_t, uint32_t, uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_llc_rem_con_upd_proc_err_cb(void);
extern void r_llc_proc_reg(uint32_t, uint32_t, void *);
extern void r_llc_proc_state_set(void *, uint32_t, uint32_t);
extern void r_llc_rem_con_upd_proc_continue_hack(uint32_t, uint32_t, uint32_t);

/*
 * The disassembly shows the .LC1 relocation but not the string bytes.
 * Export that exact NUL-terminated string from llc_con_upd.o under this
 * name, or define this symbol with a byte-for-byte copy of the string.
 */
extern const char llc_con_upd_lc1[] __asm__("w59_llc_con_upd_LC1");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const unsigned char *p, unsigned offset)
{
    return *(const volatile unsigned char *)(p + offset);
}

static inline uint16_t load16(const unsigned char *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static inline void store8(unsigned char *p, unsigned offset, uint8_t value)
{
    *(volatile unsigned char *)(p + offset) = value;
}

static inline void store16(unsigned char *p, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)(p + offset) = value;
}

static inline void store32(unsigned char *p, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)(p + offset) = value;
}

static inline void copy_update_fields(unsigned char *proc,
                                      const unsigned char *ind)
{
    store16(proc, 40, load16(ind, 4));
    store16(proc, 12, load16(ind, 6));
    store16(proc, 14, load16(ind, 8));
    store16(proc, 36, load16(ind, 10));
    store16(proc, 34, load16(ind, 2));
    store8(proc, 38, load8(ind, 1));
}

uint32_t ll_connection_update_ind_handler_hack(uint32_t link_id,
                                              const void *indication,
                                              uint32_t event_counter)
{
    const unsigned char *ind = indication;
    uint32_t interval = load16(ind, 4);
    uint32_t timeout = load16(ind, 8);
    uint32_t latency = load16(ind, 6);

    if (r_llc_con_upd_param_in_range_hack(
            link_id, interval, interval, latency, timeout) == 0)
        return 32;

    if (interval < load16(ind, 2))
        return 32;

    uint8_t window_size = load8(ind, 1);
    int32_t max_window_size = interval > 9 ? 8 : (int32_t)interval - 1;
    if (window_size == 0 || (int32_t)window_size > max_window_size)
        return 32;

    if (load16(llc_env[link_id], 66) & 1u)
        return 36;

    uint16_t instant = load16(ind, 10);
    if ((uint16_t)(event_counter - instant) <= 0x7ffeu) {
        const unsigned char *opts = r_sdk_config_get_opts_ext();
        if (load8(opts, 29) & 1u)
            return 40;

        if (g_bt_plf_log_level > 2)
            ets_printf(llc_con_upd_lc1, link_id, event_counter,
                       (uint32_t)load16(ind, 10));

        uint32_t packed = ((uint32_t)load16(ind, 10) << 16) | event_counter;
        r_ble_log_internal_x2(UINT32_C(0x804f008d), packed, link_id);
    }

    if (r_llc_proc_id_get(link_id, 0) == 5) {
        unsigned char *proc = r_llc_proc_get(link_id, 0);
        copy_update_fields(proc, ind);
        r_llc_loc_con_upd_proc_continue_hack(link_id, 3, 0);
        return 0;
    }

    uint32_t state = 9;
    if (r_llc_proc_id_get(link_id, 1) == 0) {
        unsigned char *proc = r_ke_msg_alloc(267, 1, 1, 48);
        store32(proc, 0, (uint32_t)(uintptr_t)&r_llc_rem_con_upd_proc_err_cb);
        store8(proc, 4, 5);
        store8(proc, 45, 0);
        store8(proc, 46, 0);
        store16(proc, 22, UINT16_MAX);
        r_llc_proc_reg(link_id, 1, proc);
        state = 7;
    }

    if (r_llc_proc_id_get(link_id, 1) != 5)
        return 36;

    unsigned char *proc = r_llc_proc_get(link_id, 1);
    r_llc_proc_state_set(proc, link_id, state);
    copy_update_fields(proc, ind);
    store8(proc, 44, 1);
    r_llc_rem_con_upd_proc_continue_hack(link_id, state, 0);
    return 0;
}
