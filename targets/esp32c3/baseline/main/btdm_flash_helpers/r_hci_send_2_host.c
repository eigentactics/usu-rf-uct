/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * These declarations model the RV32 register ABI. In particular, the
 * uint32_t returns on the three tail targets preserve their raw a0 values.
 */
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_hci_evt_mask_check(void *msg);
extern uint32_t r_ke_msg_free(void *msg);
extern uint32_t r_ke_msg_send(void *param);
extern uint32_t r_hci_tl_send(void *msg);
extern const unsigned char *r_sdk_config_get_opts(void);
extern const unsigned char *r_hci_look_for_cmd_desc(uint32_t opcode);
extern const unsigned char *r_hci_look_for_evt_desc(uint32_t event);
extern const unsigned char *r_hci_look_for_le_evt_desc(uint32_t subevent);
extern void r_assert_param(uint32_t p0, uint32_t p1,
                           const char *file, uint32_t line);

extern uint8_t hci_ext_host;
extern const unsigned char *r_hli_funcs_p;

typedef uint32_t (*hli_map_fn)(uint32_t);

/*
 * The listing doesn't include the contents of .LC0. Bind this symbol to
 * that object, or define HCI_ASSERT_FILE to the recovered string literal.
 */
#ifndef HCI_ASSERT_FILE
extern const char r_hci_send_2_host_lc0[] __asm__("w59_hci_LC0");
#define HCI_ASSERT_FILE r_hci_send_2_host_lc0
#endif

static uint16_t load_u16(const unsigned char *p)
{
    return *(const volatile uint16_t *)(const void *)p;
}

static uint8_t load_u8(const unsigned char *p)
{
    return *(const volatile unsigned char *)p;
}

uint32_t r_hci_send_2_host(void *param)
{
    unsigned char *p = param;
    uint32_t id = load_u16(p - 8);
    void *msg = p - 12;
    const unsigned char *desc;
    const unsigned char *opts;
    uint32_t route;
    uint32_t dest, limit, saved_dest;
    uint32_t a0, a1, line;

    if (id == 0x1106u) {
        r_ble_log_internal_x1(0x2007021fu, id);
    } else {
        uint32_t source = load_u16(p - 4);
        r_ble_log_internal_x1(0x20070220u, id | (source << 16));
    }

    if (r_hci_evt_mask_check(msg) != 0)
        return r_ke_msg_free(msg);

    if (load_u8(&hci_ext_host) != 0)
        return r_hci_tl_send(msg);

    switch (load_u16(p - 8)) {
    case 0x1101:
    case 0x1102:
        a0 = load_u16(p - 4);
        if (a0 == 0) {
            dest = 8;
            goto send;
        }
        desc = r_hci_look_for_cmd_desc(a0);
        if (desc == 0)
            goto bad_descriptor;
        route = (load_u8(desc + 2) >> 4) & 3u;
        break;

    case 0x1103:
        desc = r_hci_look_for_evt_desc(load_u8(p - 4));
        if (desc == 0)
            goto bad_descriptor;
        route = load_u8(desc + 1) & 3u;
        break;

    case 0x1104:
        desc = r_hci_look_for_le_evt_desc(load_u8(p));
        if (desc == 0)
            goto bad_descriptor;
        route = load_u8(desc + 1) & 3u;
        break;

    case 0x1106:
        route = 2;
        break;

    default:
        goto bad_descriptor;
    }

    switch (route) {
    case 0:
        dest = 8;
        goto send;

    case 1:
        saved_dest = load_u16(p - 6);
        opts = r_sdk_config_get_opts();
        limit = load_u8(opts + 13);
        a1 = load_u16(p - 6);
        if (saved_dest < limit) {
            hli_map_fn map =
                *(const hli_map_fn *)(const void *)(r_hli_funcs_p + 20);
            uint32_t mapped = map(a1);
            dest = mapped == 255u ? 9u : ((mapped << 8) | 9u);
            goto send;
        }
        line = 1007;
        a0 = load_u16(p - 8);
        goto report;

    case 2:
        saved_dest = load_u16(p - 6);
        opts = r_sdk_config_get_opts();
        limit = load_u8(opts + 13);
        if (saved_dest < limit) {
            dest = 5;
            goto send;
        }
        a1 = load_u16(p - 6);
        line = 1024;
        a0 = load_u16(p - 8);
        goto report;

    default:
        a0 = 3;
        goto report_bad_route;
    }

bad_descriptor:
    a0 = 4;
report_bad_route:
    a1 = load_u16(p - 8);
    line = 1032;
report:
    r_assert_param(a0, a1, HCI_ASSERT_FILE, line);
    a1 = load_u16(p - 4);
    a0 = load_u16(p - 8);
    r_assert_param(a0, a1, HCI_ASSERT_FILE, 1083);
    return r_ke_msg_free(msg);

send:
    *(volatile uint16_t *)(void *)(p - 6) = (uint16_t)dest;
    return r_ke_msg_send(param);
}
