/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

typedef uint32_t (*proc_state_fn)(void *, uint32_t);
typedef void *(*proc_data_fn)(void *, uint32_t);
typedef void (*proc_continue_fn)(void *, uint32_t, uint32_t);
typedef const uint8_t *(*plf_query_fn)(void *, void *, uint32_t);

uint32_t f_ll_phy_update_ind_handler(void *, void *);

/* The RV32 entry consumes the incoming a2 even though the public
   declaration names only a0 and a1. Forward all three unchanged. */
__asm__(
    ".pushsection .text.f_ll_phy_update_ind_handler,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl f_ll_phy_update_ind_handler\n"
    ".type f_ll_phy_update_ind_handler,@function\n"
    "f_ll_phy_update_ind_handler:\n"
    "tail phy_update_ind_body\n"
    ".size f_ll_phy_update_ind_handler, .-f_ll_phy_update_ind_handler\n"
    ".popsection\n"
);

static uint32_t phy_update_ind_body(void *, void *, uint32_t)
    __asm__("phy_update_ind_body") __attribute__((__used__, __noinline__));

static uint32_t phy_update_ind_body(void *link, void *pdu, uint32_t event_counter)
{
    const volatile uint8_t *msg = pdu;
    uint32_t status = 32;
    uint32_t first_phy = msg[1];

    if ((first_phy & ~7u) == 0) {
        uint32_t second_phy = msg[2];

        if ((second_phy & ~7u) == 0) {
            status = 0;
            if ((first_phy | second_phy) != 0) {
                uint16_t instant = *(const volatile alias_u16 *)(msg + 4);

                if ((uint16_t)(event_counter - instant) <= 0x7ffeu) {
                    const volatile uint8_t *cfg =
                        ((plf_query_fn)r_plf_funcs_p[240 / 4])(
                            link, pdu, event_counter);

                    if ((cfg[29] & 4u) != 0) {
                        status = 40;
                    } else if (*(const volatile alias_i32 *)g_bt_plf_log_level > 2) {
                        unsigned logged_instant =
                            *(const volatile alias_u16 *)(msg + 4);
                        ets_printf("phy_upd: %u %u %u\n",
                                   (unsigned)(uintptr_t)link,
                                   (unsigned)event_counter, logged_instant);
                    }
                }
            }
        }
    }

    uint32_t slot = 0;
    if (((proc_state_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 9) {
        slot = 1;
        if (((proc_state_fn)r_ip_funcs_p[1656 / 4])(link, 1) != 9)
            return 36;
    }

    volatile uint8_t *proc =
        ((proc_data_fn)r_ip_funcs_p[1652 / 4])(link, slot);
    proc[12] = msg[1];
    proc[13] = msg[2];
    *(volatile alias_u16 *)(proc + 8) =
        *(const volatile alias_u16 *)(msg + 4);

    if (slot == 0)
        ((proc_continue_fn)r_ip_funcs_p[1608 / 4])(link, 3, status);
    else
        ((proc_continue_fn)r_ip_funcs_p[1616 / 4])(link, 6, status);

    return status;
}
