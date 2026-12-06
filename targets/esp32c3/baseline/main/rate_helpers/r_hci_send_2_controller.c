/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_ext_host[];
extern uint8_t hci_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static void store_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

uint32_t r_hci_send_2_controller(void *param)
{
    uint8_t *payload = param;
    uint8_t *msg = payload - 12;
    uint16_t dest;
    uint16_t id;

    if (hci_ext_host[0] != 0) {
        ((void (*)(uint32_t, const char *, uint32_t))
             r_plf_funcs_p[2])(0, "hci.c", 1240);
        goto release;
    }

    id = load_le16(msg + 4);
    if (id == 0x1105) {
        const uint8_t *entry =
            ((const uint8_t *(*)(uint16_t))r_ip_funcs_p[36])(
                load_le16(msg + 8));

        if (entry != 0) {
            uint8_t kind = entry[2] & 0x0f;
            if (kind == 0 || kind == 2) {
                dest = 0;
                goto send;
            }
            if (kind == 1 || kind == 3) {
                goto route_conhdl;
            }
        }
    } else if (id == 0x1106) {
route_conhdl:;
        uint16_t handle = load_le16(payload) & 0x0fff;
        const uint8_t *cfg =
            ((const uint8_t *(*)(void))r_plf_funcs_p[8])();

        if (handle < cfg[0] && hci_env[24 + handle] != 0) {
            dest = (uint16_t)((handle << 8) | 1u);
            goto send;
        }
    }

    {
        uint16_t source = load_le16(msg + 8);
        uint16_t current_id = load_le16(msg + 4);

        ((void (*)(uint16_t, uint16_t, const char *, uint32_t))
             r_plf_funcs_p[4])(current_id, source, "hci.c", 1230);
    }

release:
    return ((uint32_t (*)(void *))r_modules_funcs_p[54])(msg);

send:
    {
        void **modules = r_modules_funcs_p;
        store_le16(msg + 6, dest);
        return ((uint32_t (*)(void *))modules[56])(payload);
    }
}
