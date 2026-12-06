/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void *r_hli_funcs_p;
extern uint8_t hci_ext_host[];

typedef uint16_t hci_u16_alias __attribute__((__may_alias__));
typedef uint32_t (*hci_msg_fn)(void *);
typedef const uint8_t *(*hci_lookup_fn)(uint32_t);
typedef const uint8_t *(*hci_config_fn)(void);
typedef uint32_t (*hci_map_fn)(uint32_t);
typedef void (*hci_report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const char hci_source_file[] = "hci.c";

static inline uint16_t hci_load_u16(const uint8_t *p)
{
    return *(const hci_u16_alias *)p;
}

static inline void hci_store_u16(uint8_t *p, uint16_t value)
{
    *(hci_u16_alias *)p = value;
}

uint32_t r_hci_send_2_host(void *message)
{
    uint8_t *p = message;
    uint8_t *header = p - 12;
    const uint8_t *desc;
    uint32_t route;
    uint32_t report_first;
    uint32_t report_second;
    uint32_t report_line;
    uint16_t destination;

    if (((hci_msg_fn)r_ip_funcs_p[31])(header) != 0)
        return ((hci_msg_fn)r_modules_funcs_p[54])(header);

    if (hci_ext_host[0] != 0)
        return ((hci_msg_fn)r_ip_funcs_p[23])(header);

    switch (hci_load_u16(p - 8)) {
    case 0x1101:
    case 0x1102: {
        uint32_t key = hci_load_u16(p - 4);
        if (key == 0) {
            route = 0;
            break;
        }
        desc = ((hci_lookup_fn)r_ip_funcs_p[36])(key);
        if (desc == 0)
            goto bad_message;
        route = (desc[2] >> 4) & 3u;
        break;
    }
    case 0x1103:
        desc = ((hci_lookup_fn)r_ip_funcs_p[38])(p[-4]);
        if (desc == 0)
            goto bad_message;
        route = desc[1] & 3u;
        break;
    case 0x1104:
        desc = ((hci_lookup_fn)r_ip_funcs_p[39])(p[0]);
        if (desc == 0)
            goto bad_message;
        route = desc[1] & 3u;
        break;
    case 0x1106:
        route = 2;
        break;
    default:
        goto bad_message;
    }

    switch (route) {
    case 0:
        destination = 8;
        break;
    case 1: {
        uint32_t before = hci_load_u16(p - 6);
        const uint8_t *config = ((hci_config_fn)r_plf_funcs_p[14])();
        uint32_t limit = config[13];
        uint32_t index = hci_load_u16(p - 6);

        if (before >= limit) {
            report_first = hci_load_u16(p - 8);
            report_second = index;
            report_line = 1007;
            goto report_and_release;
        }

        uint32_t mapped = ((hci_map_fn)((void **)r_hli_funcs_p)[5])(index);
        destination = mapped == 255u ? 9u : (uint16_t)((mapped << 8) | 9u);
        break;
    }
    case 2: {
        uint32_t before = hci_load_u16(p - 6);
        const uint8_t *config = ((hci_config_fn)r_plf_funcs_p[14])();

        if (before >= config[13]) {
            report_second = hci_load_u16(p - 6);
            report_first = hci_load_u16(p - 8);
            report_line = 1024;
            goto report_and_release;
        }
        destination = 5;
        break;
    }
    default:
        report_first = 3;
        report_second = hci_load_u16(p - 8);
        report_line = 1032;
        goto report_and_release;
    }

    hci_store_u16(p - 6, destination);
    return ((hci_msg_fn)r_modules_funcs_p[56])(p);

bad_message:
    report_first = 4;
    report_second = hci_load_u16(p - 8);
    report_line = 1032;

report_and_release:
    ((hci_report_fn)r_plf_funcs_p[3])(
        report_first, report_second, hci_source_file, report_line);
    ((hci_report_fn)r_plf_funcs_p[3])(
        hci_load_u16(p - 8), hci_load_u16(p - 4), hci_source_file, 1083);
    return ((hci_msg_fn)r_modules_funcs_p[54])(header);
}
