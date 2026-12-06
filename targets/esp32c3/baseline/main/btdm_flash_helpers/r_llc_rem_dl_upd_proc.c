/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile llc_env[];
extern const uint8_t *volatile bt_rf_coex_cfg_p;

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack(void);
extern void r_lld_con_data_len_update(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t);
extern void r_llc_hci_dl_upd_info_send(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t, uint32_t);
extern uint32_t llc_ll_length_rsp_pdu_send(uint32_t, uint32_t, uint32_t,
                                          uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef const uint8_t *alias_byte_ptr __attribute__((__may_alias__));

static uint32_t load_u8(const uint8_t *p, unsigned offset)
{
    return *(const volatile uint8_t *)(p + offset);
}

static uint32_t load_u16(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static void store_u16(uint8_t *p, unsigned offset, uint32_t value)
{
    *(volatile alias_u16 *)(p + offset) = (uint16_t)value;
}

static uint32_t min_u32(uint32_t a, uint32_t b)
{
    return a < b ? a : b;
}

static uint32_t max_u32(uint32_t a, uint32_t b)
{
    return a > b ? a : b;
}

static uint32_t coded_time(uint32_t time, unsigned limit_offset)
{
    const uint32_t floor = 0x0a90;
    uint32_t limit = floor;

    time = max_u32(time, floor);
    if (!r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack())
        return time;

    if (r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack()) {
        const uint8_t *cfg = bt_rf_coex_cfg_p;
        const uint8_t *limits =
            *(const volatile alias_byte_ptr *)(cfg + 68);
        limit = max_u32(load_u16(limits, limit_offset), floor);
    }

    return min_u32(time, limit);
}

uint32_t r_llc_rem_dl_upd_proc(uint32_t link_id,
                              uint32_t arg1, uint32_t arg2,
                              uint32_t arg3, uint32_t arg4)
{
    uint8_t *env = llc_env[link_id];
    uint32_t octets20 = min_u32(arg4, load_u16(env, 32));
    uint32_t time24 = min_u32(arg3, load_u16(env, 34));
    uint32_t octets22 = min_u32(arg2, 251);
    uint32_t time26 = min_u32(arg1, 0x4290);

    if (load_u8(env, 28) == 3) {
        time24 = coded_time(time24, 2);
        goto check_phy29;
    }

    if (load_u8(env, 29) == 3)
        goto check_phy29;

    if (load_u16(env, 66) & 0x80) {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (link_id < load_u8(opts, 13)) {
            const uint8_t *current_env = llc_env[link_id];
            if (current_env != 0 && (load_u8(current_env, 49) & 0x08))
                goto update;
        }
    }

    time24 = min_u32(time24, 0x0848);
    time26 = min_u32(time26, 0x0848);
    goto update;

check_phy29:
    if (load_u8(env, 29) == 3)
        time26 = coded_time(time26, 0);

update:
    if (load_u16(env, 22) != octets22 ||
        load_u16(env, 20) != octets20 ||
        load_u16(env, 26) != time26 ||
        load_u16(env, 24) != time24) {
        store_u16(env, 22, octets22);
        store_u16(env, 20, octets20);
        store_u16(env, 26, time26);
        store_u16(env, 24, time24);

        r_lld_con_data_len_update(link_id, time24, octets20, time26, octets22);
        r_llc_hci_dl_upd_info_send(link_id, 0, time24, octets20,
                                  time26, octets22);
    }

    return llc_ll_length_rsp_pdu_send(link_id, time24, octets20, time26,
                                      octets22);
}
