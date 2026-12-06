/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t hci_tl_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint32_t (*cmd_handler_fn)(uint32_t);
typedef void *(*acl_alloc_fn)(uint16_t, uint16_t);
typedef void (*acl_received_fn)(uint16_t, uint16_t, void *);
typedef void *(*acl_payload_fn)(void *);
typedef uint32_t (*packet_done_fn)(void);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t r_hci_tl_hci_pkt_handler(void)
{
    const uint8_t *pkt =
        (const uint8_t *)(uintptr_t)load_le32(hci_tl_env + 40);
    uint8_t type = pkt[0];

    if (type == 1) {
        cmd_handler_fn handler = (cmd_handler_fn)r_modules_funcs_p[264 / 4];
        return handler(pkt[3] == 0 ? 6u : 7u);
    }

    if (type == 2) {
        uint16_t len = load_le16(pkt + 3);
        uint16_t handle_flags = load_le16(pkt + 1);

        if (len == 0) {
            ((acl_received_fn)r_ip_funcs_p[1])(handle_flags, 0, NULL);
        } else {
            void *buffer =
                ((acl_alloc_fn)r_ip_funcs_p[0])(handle_flags, len);
            void *payload = NULL;

            if (buffer != NULL)
                payload = ((acl_payload_fn)r_plf_funcs_p[188 / 4])(buffer);

            if (payload != NULL) {
                memcpy(payload, pkt + 5, load_le16(pkt + 3));
                len = load_le16(pkt + 3);
                handle_flags = load_le16(pkt + 1);
                ((acl_received_fn)r_ip_funcs_p[1])(handle_flags, len, buffer);
            } else if ((int32_t)load_le32(g_bt_plf_log_level) > 1) {
                ets_printf("HCITL: fail to alloc acl %0x, %0x\n", (unsigned int)(uintptr_t)buffer, 0u);
            }
        }
    }

    return ((packet_done_fn)r_plf_funcs_p[220 / 4])();
}
