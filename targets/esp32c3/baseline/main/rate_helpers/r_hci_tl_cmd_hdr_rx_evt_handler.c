/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*get_header_fn)(void);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*module_fn)(uint32_t);
typedef uint32_t (*receive_cmd_fn)(uint32_t, uint32_t, void *);
typedef uint32_t (*finish_fn)(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_hci_tl_cmd_hdr_rx_evt_handler(void)
{
    const uint8_t *header = ((get_header_fn)r_ip_funcs_p[72 / 4])();

    if (*(const alias_u32 *)(const void *)(hci_tl_env + 40) == 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "hci_tl.c", 1446);

    ((module_fn)r_modules_funcs_p[236 / 4])(6);

    uint32_t length = header[3];
    uint32_t opcode = *(const alias_u16 *)(const void *)(header + 1);
    uint32_t result =
        ((receive_cmd_fn)r_ip_funcs_p[44 / 4])(opcode, length, (void *)0);

    /* The final jump leaves the preceding call's a0 unchanged. */
    return ((finish_fn)r_plf_funcs_p[220 / 4])(result);
}
