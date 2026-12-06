/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t busy;
    uint8_t reserved[3];
    void *semaphore;
} vhci_env_layout;

typedef struct {
    uint8_t reserved[52];
    void (*semaphore_take)(void *, uint32_t);
} vhci_osi_layout;

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(vhci_env_layout, semaphore) == 4,
               "Unexpected VHCI environment layout");
_Static_assert(offsetof(vhci_osi_layout, semaphore_take) == 52,
               "Unexpected OSI function table layout");

extern vhci_env_layout *volatile vhci_env_p;
extern const vhci_osi_layout *volatile r_osi_funcs_p;

extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t, uintptr_t);
extern void r_ble_log_internal_x2(uint32_t, uintptr_t, uintptr_t);
extern int r_vhci_check_packet_allow(uint8_t *, uint16_t);
extern void r_hci_tl_save_pkt(uint8_t *, uint16_t);
extern void r_btdm_task_post_hack(uint32_t, uint32_t, uint32_t, uint32_t);

int API_vhci_host_send_packet(uint8_t *packet, uint16_t length)
{
    if (r_sdk_config_get_opts()[12] == 0) {
        r_ble_log_internal_x1(UINT32_C(0x80070251), 0);
        return -1;
    }

    uint8_t mode = r_sdk_config_get_opts()[23];
    if (mode != 1) {
        uint8_t logged_mode = r_sdk_config_get_opts()[23];
        r_ble_log_internal_x1(UINT32_C(0x80070252), logged_mode);
        return -2;
    }

    if (packet == NULL || length == 0) {
        r_ble_log_internal_x2(UINT32_C(0x80070253),
                             (uintptr_t)packet, length);
        return -2;
    }

    if (vhci_env_p == NULL) {
        r_ble_log_internal_x1(UINT32_C(0x80070254), 0);
        return -5;
    }

    if (r_vhci_check_packet_allow(packet, length) == 0) {
        r_ble_log_internal_x1(UINT32_C(0x80070255), length);
        return -3;
    }

    const volatile vhci_env_layout *env = vhci_env_p;
    const volatile vhci_osi_layout *osi = r_osi_funcs_p;
    void *semaphore = env->semaphore;
    osi->semaphore_take(semaphore, UINT32_MAX);

    volatile vhci_env_layout *current_env = vhci_env_p;
    current_env->busy = mode;

    uint8_t type = *(const volatile uint8_t *)packet;
    if (type == 1 || type == 2) {
        r_hci_tl_save_pkt(packet, length);
        r_btdm_task_post_hack(2, 0, 0, 1);
        return 0;
    }

    r_btdm_task_post_hack(2, 0, 0, 1);
    r_ble_log_internal_x1(UINT32_C(0x80070256), type);
    return -5;
}
