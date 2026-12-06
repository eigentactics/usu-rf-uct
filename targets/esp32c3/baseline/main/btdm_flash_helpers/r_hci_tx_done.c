/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct hci_list {
    void *first;
    void *last;
};

struct hci_tl_layout {
    struct hci_list tx_queue;
    struct hci_list acl_queue;
    void *volatile current;
    volatile uint8_t tx_done;
};

struct hci_msg_layout {
    uint8_t reserved_0[4];
    uint16_t id;
    uint8_t reserved_6[6];
    uint16_t handle_flags;
    uint8_t reserved_14[2];
    uint16_t rx_arg0;
    uint8_t reserved_18[2];
    uint32_t rx_arg1;
};

struct hci_osi_layout {
    uint32_t reserved_0[5];
    void (*enter)(void);
    void (*leave)(void);
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct hci_tl_layout, acl_queue) == 8, "ACL queue offset");
_Static_assert(offsetof(struct hci_tl_layout, current) == 16, "current offset");
_Static_assert(offsetof(struct hci_tl_layout, tx_done) == 20, "tx_done offset");
_Static_assert(offsetof(struct hci_msg_layout, id) == 4, "message ID offset");
_Static_assert(offsetof(struct hci_msg_layout, handle_flags) == 12, "handle offset");
_Static_assert(offsetof(struct hci_msg_layout, rx_arg0) == 16, "RX argument offset");
_Static_assert(offsetof(struct hci_msg_layout, rx_arg1) == 20, "RX argument offset");
_Static_assert(offsetof(struct hci_osi_layout, enter) == 20, "enter slot offset");
_Static_assert(offsetof(struct hci_osi_layout, leave) == 24, "leave slot offset");

extern struct hci_tl_layout hci_tl_env;
extern const volatile struct hci_osi_layout *volatile r_osi_funcs_p;

extern void r_hci_ble_adv_report_tx_check(void *msg);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void *r_co_list_pop_front(struct hci_list *list);
extern const uint8_t *r_sdk_config_get_hl_derived_opts(void);
extern void r_ble_util_buf_rx_free(uint16_t arg0, uint32_t arg1);
extern void r_hci_fc_acl_packet_sent(void);
extern void r_ke_msg_free(void *msg);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* .LC0 of hci_tl.o (assert file name), exported by the archive rewrite. */
extern const char hci_tl_file[] __asm__("w59_hci_tl_LC0");

/* Forward the final callee's RV32 a0 result, as the original tail jump does. */
extern uintptr_t r_hci_tx_start(void);

uintptr_t r_hci_tx_done(void)
{
    void (*enter)(void) = r_osi_funcs_p->enter;
    void *msg = hci_tl_env.current;
    const volatile struct hci_msg_layout *fields = msg;

    enter();
    r_hci_ble_adv_report_tx_check(msg);
    hci_tl_env.tx_done = 1;

    r_ble_log_internal_x1(0x20070221u, 0x10000u | fields->id);
    uint16_t id = fields->id;

    if (id == 0x1106u) {
        (void)r_co_list_pop_front(&hci_tl_env.acl_queue);

        unsigned handle = fields->handle_flags & 0x0fffu;
        const volatile uint8_t *opts = r_sdk_config_get_hl_derived_opts();
        if (handle < opts[0]) {
            uint32_t arg1 = fields->rx_arg1;
            uint16_t arg0 = fields->rx_arg0;
            r_ble_util_buf_rx_free(arg0, arg1);
        }

        hci_tl_env.current = NULL;
        r_hci_fc_acl_packet_sent();
    } else if (id < 0x1101u || id > 0x1105u) {
        r_assert_param(id, 0, hci_tl_file, 1312);
    }

    if (hci_tl_env.current != NULL)
        msg = r_co_list_pop_front(&hci_tl_env.tx_queue);

    r_ke_msg_free(msg);
    r_osi_funcs_p->leave();
    return r_hci_tx_start();
}
