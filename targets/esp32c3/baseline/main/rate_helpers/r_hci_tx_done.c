/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t hci_u16_alias __attribute__((__may_alias__));
typedef uint32_t hci_u32_alias __attribute__((__may_alias__));

static uint16_t hci_load16(const void *p)
{
    return *(const hci_u16_alias *)p;
}

static uint32_t hci_load32(const void *p)
{
    return *(const hci_u32_alias *)p;
}

uint32_t r_hci_tx_done(void)
{
    typedef void (*void_fn)(void);
    typedef void (*msg_fn)(void *);
    typedef void *(*pop_fn)(void *);
    typedef const uint8_t *(*config_fn)(void);
    typedef void (*release_fn)(uint32_t, uint32_t);
    typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
    typedef uint32_t (*next_fn)(void);

    void_fn enter = (void_fn)r_osi_funcs_p[20 / 4];
    uint8_t *msg = (uint8_t *)(uintptr_t)hci_load32(hci_tl_env + 16);

    enter();
    ((msg_fn)r_ip_funcs_p[12 / 4])(msg);
    hci_tl_env[20] = 1;

    uint16_t type = hci_load16(msg + 4);
    if (type == 0x1106u) {
        (void)((pop_fn)r_modules_funcs_p[64 / 4])(hci_tl_env + 8);

        uint32_t handle = hci_load16(msg + 12) & 0x0fffu;
        const uint8_t *config = ((config_fn)r_plf_funcs_p[32 / 4])();
        if (handle < config[0]) {
            uint32_t arg1 = hci_load32(msg + 20);
            uint32_t arg0 = hci_load16(msg + 16);
            ((release_fn)r_ip_funcs_p[260 / 4])(arg0, arg1);
        }

        void **ip = r_ip_funcs_p;
        *(hci_u32_alias *)(hci_tl_env + 16) = 0;
        ((void_fn)ip[180 / 4])();
    } else if (type <= 0x1100u || type > 0x1105u) {
        ((report_fn)r_plf_funcs_p[12 / 4])(type, 0, "hci_tl.c", 1312);
    }

    if (hci_load32(hci_tl_env + 16) != 0)
        msg = ((pop_fn)r_modules_funcs_p[64 / 4])(hci_tl_env);

    ((msg_fn)r_modules_funcs_p[216 / 4])(msg);
    ((void_fn)r_osi_funcs_p[24 / 4])();
    return ((next_fn)r_ip_funcs_p[104 / 4])();
}
