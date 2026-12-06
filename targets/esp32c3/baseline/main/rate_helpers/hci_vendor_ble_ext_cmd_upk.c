/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*ble_ext_unpack_fn)(uint32_t *, uint32_t *,
                                      uint32_t, uint32_t, uint32_t);

uint32_t hci_vendor_ble_ext_cmd_upk(uint32_t dst, uint32_t src,
                                   uint32_t size_addr, uint32_t src_len)
{
    uint16_t *size = (uint16_t *)(uintptr_t)size_addr;

    if (src == 0 || dst == 0) {
        *size = (uint16_t)src_len;
        return 0;
    }

    uint32_t src_cursor = src;
    uint32_t dst_cursor = dst;
    uint32_t dst_end = dst + *size;
    ble_ext_unpack_fn unpack =
        (ble_ext_unpack_fn)(uintptr_t)r_ip_funcs_p[41];

    uint32_t status = unpack(&src_cursor, &dst_cursor, src + src_len,
                             dst_end, (uint8_t)src_len);

    if (status == 0)
        *size = (uint16_t)(dst_cursor - dst);

    return (uint16_t)status;
}
