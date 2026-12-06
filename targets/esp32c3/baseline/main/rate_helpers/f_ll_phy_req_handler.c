/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t one_bits[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef void *alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*check_proc_fn)(void *, uint32_t);
typedef void *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_proc_fn)(void *, void *, uint32_t);
typedef void (*register_proc_fn)(void *, uint32_t, void *);
typedef void (*set_state_fn)(void *, uint32_t, uint32_t);

uint32_t f_ll_phy_req_handler(void *link, void *pdu)
{
    uint32_t link_index = (uint32_t)(uintptr_t)link;
    const uint8_t *env =
        *(alias_ptr volatile *)(llc_env + (link_index << 2));
    const volatile uint8_t *req = pdu;
    void **ip = r_ip_funcs_p;

    if (((check_proc_fn)ip[1656 / 4])(link, 1) != 0)
        return 36;

    if (req[2] == 0 || req[1] == 0)
        return 30;

    if ((*(const volatile alias_u16 *)(env + 66) & 1u) != 0) {
        uint32_t status =
            ((check_proc_fn)r_ip_funcs_p[1644 / 4])(link, 9);
        if (status != 0)
            return status;
    }

    uint32_t task = (link_index << 8) | 1u;
    uint8_t *msg = ((alloc_msg_fn)r_modules_funcs_p[200 / 4])(
        270, task, task, 20);
    volatile uint8_t *out = msg;

    out[4] = 9;
    ((init_proc_fn)r_ip_funcs_p[1668 / 4])(msg, link, 5);

    ip = r_ip_funcs_p;
    *(alias_ptr volatile *)msg = ip[1620 / 4];

    uint8_t tx = req[1];
    out[11] = tx;
    uint8_t rx = req[2];
    out[10] = rx;
    out[15] = (uint8_t)(tx == rx && one_bits[tx] == 1);

    ((register_proc_fn)ip[1660 / 4])(link, 1, msg);
    ((set_state_fn)r_ip_funcs_p[1616 / 4])(link, 5, 0);
    return 0;
}
