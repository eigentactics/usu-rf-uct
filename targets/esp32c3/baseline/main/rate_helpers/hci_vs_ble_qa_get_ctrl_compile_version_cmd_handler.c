/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const char *btdm_controller_get_compile_version(void);
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    const char *version = btdm_controller_get_compile_version();
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *msg = alloc(0x1101u, arg3, 0xfd13u, 22u);

    msg[1] = (uint8_t)arg0;
    msg[0] = 0;
    memset(msg + 2, 0, 20);

    size_t len = strlen(version);
    if (len > 19)
        len = 19;
    memcpy(msg + 2, version, len);

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(msg);
    return 0;
}
