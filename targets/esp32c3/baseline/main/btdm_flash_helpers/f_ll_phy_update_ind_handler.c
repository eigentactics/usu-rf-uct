/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the printf format as .LC1 but does not
 * include its bytes. The link must provide the original format string
 * under this symbol; if .LC1 is local in the archive, export it first.
 */
extern const char phy_update_log_format[] __asm__("w59_llc_phy_upd_LC1");

extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern int32_t g_bt_plf_log_level;
extern int ets_printf(const char *format, ...);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t data,
                                 uint32_t link_id);
extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t slot);
extern void *r_llc_proc_get(uint32_t link_id, uint32_t slot);
extern void r_llc_loc_phy_upd_proc_continue_hack(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t status);
extern void r_llc_rem_phy_upd_proc_continue_eco(uint32_t link_id,
                                              uint32_t state,
                                              uint32_t status);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint16_t read_instant(const volatile unsigned char *ind)
{
    return *(const volatile alias_u16 *)(ind + 4);
}

uint32_t f_ll_phy_update_ind_handler(uint32_t link_id, const void *indication,
                                    uint32_t event_counter)
{
    const volatile unsigned char *ind = indication;
    uint32_t status = 32;
    unsigned int phy1 = ind[1];

    if ((phy1 & ~7u) == 0) {
        unsigned int phy2 = ind[2];

        if ((phy2 & ~7u) == 0 && (phy1 | phy2) != 0) {
            uint16_t delta = (uint16_t)(event_counter - read_instant(ind));

            status = 0;
            if (delta <= 0x7ffeu) {
                const volatile unsigned char *opts =
                    r_sdk_config_get_opts_ext();

                if ((opts[29] & 4u) != 0) {
                    status = 40;
                } else if (g_bt_plf_log_level > 2) {
                    ets_printf(phy_update_log_format, link_id, event_counter,
                               (unsigned int)read_instant(ind));
                }

                r_ble_log_internal_x2(
                    UINT32_C(0x804f00c1),
                    ((uint32_t)read_instant(ind) << 16) | event_counter,
                    link_id);
            }
        }
    }

    uint32_t slot = 0;
    if (r_llc_proc_id_get(link_id, slot) != 9u) {
        slot = 1;
        if (r_llc_proc_id_get(link_id, slot) != 9u)
            return 36;
    }

    volatile unsigned char *proc = r_llc_proc_get(link_id, slot);
    proc[12] = ind[1];
    proc[13] = ind[2];
    *(volatile alias_u16 *)(proc + 8) = read_instant(ind);

    if (slot == 0)
        r_llc_loc_phy_upd_proc_continue_hack(link_id, 3, status);
    else
        r_llc_rem_phy_upd_proc_continue_eco(link_id, 6, status);

    return status;
}
