/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the assertion string only as .LC0.
 * Override this macro with the archive's actual string if exact assertion
 * text is required for states other than 0 and 1.
 */
#ifndef LLC_DL_UPD_ASSERT_FILE
#define LLC_DL_UPD_ASSERT_FILE "llc_dl_upd.c"
#endif

extern void *volatile llc_env[];
extern void *volatile bt_rf_coex_cfg_p;

extern void *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(void *proc);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern uint32_t r_llc_proc_timer_set(uint32_t link_id, uint32_t proc_id,
                                     uint32_t enable);
extern uint32_t r_llc_proc_unreg(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack(void);
extern const void *r_sdk_config_get_opts(void);
extern void llc_ll_length_req_pdu_send(uint32_t link_id, uint32_t time_10,
                                      uint32_t octets_8, uint32_t time_14,
                                      uint32_t octets_12);
extern uint32_t r_lld_con_data_len_update(uint32_t link_id, uint32_t time_10,
                                         uint32_t octets_8, uint32_t time_14,
                                         uint32_t octets_12);
extern void r_llc_hci_dl_upd_info_send(uint32_t link_id, uint32_t status,
                                       uint32_t time_10, uint32_t octets_8,
                                       uint32_t time_14, uint32_t octets_12);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_assert_param(uint32_t link_id, uint32_t state,
                           const char *file, uint32_t line);

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uintptr_t __attribute__((__may_alias__)) alias_uptr;

static inline uint8_t load8(const void *base, unsigned offset)
{
    return *((const volatile uint8_t *)base + offset);
}

static inline uint16_t load16(const void *base, unsigned offset)
{
    return *(const volatile alias_u16 *)((const uint8_t *)base + offset);
}

static inline void store8(void *base, unsigned offset, uint8_t value)
{
    *((volatile uint8_t *)base + offset) = value;
}

static inline void store16(void *base, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)((uint8_t *)base + offset) = value;
}

enum {
    CODED_PHY = 3,
    CODED_MIN_TIME = 0x0a90,
    UNCODED_MAX_TIME = 0x0848
};

static inline uint16_t max16(uint16_t a, uint16_t b)
{
    return a < b ? b : a;
}

static inline uint16_t min16(uint16_t a, uint16_t b)
{
    return a < b ? a : b;
}

static inline void apply_coded_request_limit(void *proc, unsigned time_offset,
                                             unsigned config_offset)
{
    uint16_t time = load16(proc, time_offset);
    store16(proc, time_offset, max16(time, CODED_MIN_TIME));

    if (r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack() != 0) {
        uint16_t limit = CODED_MIN_TIME;

        if (r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack() != 0) {
            const uint8_t *config = bt_rf_coex_cfg_p;
            uintptr_t table = *(const volatile alias_uptr *)(config + 68);
            limit = load16((const void *)table, config_offset);
        }

        time = load16(proc, time_offset);
        store16(proc, time_offset, min16(time, max16(limit, CODED_MIN_TIME)));
    }
}

uint32_t r_llc_loc_dl_upd_proc_continue(uint32_t link_id, uint32_t status)
{
    void *env = llc_env[link_id];
    void *proc = r_llc_proc_get(link_id, 0);
    uint32_t state = r_llc_proc_state_get(proc);

    switch (state) {
    case 0: {
        r_llc_proc_state_set(proc, link_id, 1);

        if (load8(env, 28) == CODED_PHY) {
            apply_coded_request_limit(proc, 10, 2);
            if (load8(env, 29) == CODED_PHY)
                apply_coded_request_limit(proc, 14, 0);
        } else if (load8(env, 29) == CODED_PHY) {
            apply_coded_request_limit(proc, 14, 0);
        } else {
            int skip_cap = 0;
            if ((load16(env, 66) & 0x80u) != 0) {
                const void *opts = r_sdk_config_get_opts();
                if (link_id < load8(opts, 13)) {
                    const void *current_env = llc_env[link_id];
                    if (current_env != 0 &&
                        (load8(current_env, 49) & 0x08u) != 0)
                        skip_cap = 1;
                }
            }

            if (!skip_cap) {
                uint16_t time_10 = load16(proc, 10);
                uint16_t time_14 = load16(proc, 14);
                store16(proc, 10, min16(time_10, UNCODED_MAX_TIME));
                store16(proc, 14, min16(time_14, UNCODED_MAX_TIME));
            }
        }

        uint16_t octets_8 = load16(proc, 8);
        uint16_t time_10 = load16(proc, 10);
        uint16_t octets_12 = load16(proc, 12);
        uint16_t time_14 = load16(proc, 14);
        llc_ll_length_req_pdu_send(link_id, time_10, octets_8, time_14,
                                   octets_12);
        return r_llc_proc_timer_set(link_id, 0, 1);
    }

    case 1: {
        (void)r_llc_proc_timer_set(link_id, 0, 0);
        if (status != 0)
            break;

        if (load8(env, 28) == CODED_PHY)
            store16(proc, 10, max16(load16(proc, 10), CODED_MIN_TIME));
        if (load8(env, 29) == CODED_PHY)
            store16(proc, 14, max16(load16(proc, 14), CODED_MIN_TIME));

        uint16_t octets_12 = load16(proc, 12);
        uint16_t old_octets_12 = load16(env, 22);
        uint16_t octets_8 = load16(proc, 8);
        uint16_t time_14 = load16(proc, 14);
        uint16_t time_10 = load16(proc, 10);

        if (old_octets_12 == octets_12 &&
            load16(env, 20) == octets_8 &&
            load16(env, 26) == time_14 &&
            load16(env, 24) == time_10)
            break;

        if (r_lld_con_data_len_update(link_id, time_10, octets_8, time_14,
                                      octets_12) == 0) {
            octets_12 = load16(proc, 12);
            octets_8 = load16(proc, 8);
            time_14 = load16(proc, 14);
            time_10 = load16(proc, 10);

            store16(env, 22, octets_12);
            store16(env, 20, octets_8);
            store16(env, 26, time_14);
            store16(env, 24, time_10);
            r_llc_hci_dl_upd_info_send(link_id, 0, time_10, octets_8, time_14,
                                       octets_12);
        }
        break;
    }

    default:
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(UINT32_C(0x804f0098), (state << 8) | link_id);
        state = r_llc_proc_state_get(proc);
        r_assert_param(link_id, state, LLC_DL_UPD_ASSERT_FILE, 356);
        break;
    }

    if (load8(proc, 16) != 0)
        store8(env, 69, (uint8_t)(load8(env, 69) & 0xdfu));

    return r_llc_proc_unreg(link_id, 0);
}
