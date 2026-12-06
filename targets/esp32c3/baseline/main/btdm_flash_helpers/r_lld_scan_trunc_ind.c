/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char *volatile lld_scan_env;

extern void r_lld_ext_scan_dynamic_pti_process_eco(void *scan, uint32_t reason);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t length);
extern void r_ke_msg_send(void *message);
extern uint32_t r_ble_log_internal_x2(const void *format, uint32_t arg1,
                                     uint32_t arg2);

/* Use a separate C identifier so the copy remains an external call. */
extern void *scan_trunc_memcpy(void *dest, const void *src, size_t length)
    __asm__("memcpy");

typedef unsigned char *scan_ptr_t __attribute__((__may_alias__));
typedef uint16_t scan_u16_t __attribute__((__may_alias__));

uint32_t r_lld_scan_trunc_ind(uint32_t index)
{
    uintptr_t slot = (uintptr_t)lld_scan_env + (uintptr_t)(index << 2);
    unsigned char *scan = *(const scan_ptr_t *)slot;

    r_lld_ext_scan_dynamic_pti_process_eco(scan, 2);

    unsigned char *message = r_ke_msg_alloc(513, 0, 255, 44);
    scan_trunc_memcpy(message, scan + 88, 44);
    message[22] = 2;
    message[20] = lld_scan_env[13];
    r_ke_msg_send(message);

    uint32_t byte62 = scan[62];
    uint32_t byte61 = scan[61];
    uint32_t half54 = *(const scan_u16_t *)(scan + 54);
    uint32_t byte65 = scan[65];

    return r_ble_log_internal_x2(
        (const void *)(uintptr_t)0x40a10148u,
        half54 | (byte65 << 16),
        (byte61 << 16) | (byte62 << 8) | index);
}
