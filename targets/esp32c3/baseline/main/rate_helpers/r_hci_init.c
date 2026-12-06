/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t hci_env[];
extern uint8_t hci_ext_host[];
extern void **r_ip_funcs_p;

/* The configuration byte is at an offset from the symbol itself. */
extern uint8_t hci_init_cfg_bytes[] __asm__("sdk_cfg_priv_opts");

/* Keep the external call even when the compiler can inline memset. */
extern void *hci_init_memset(void *, int, size_t) __asm__("memset");

static const uint8_t default_event_mask[8] = {
    0xff, 0xff, 0xff, 0xff, 0xff, 0x9f, 0x00, 0x20
};

static const uint8_t default_le_event_mask[8] = {
    0x1f, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
};

#define HCI_CALL_CLOBBERS \
    "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7", \
    "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"

uint32_t r_hci_init(uint32_t mode)
{
    if (mode == 0)
        hci_ext_host[0] = (uint8_t)(hci_init_cfg_bytes[10] ^ 1u);

    if (mode == 0 || mode == 2) {
        hci_init_memset(hci_env, 0, 34);

        /* Reload the table after each call. Slot 48 sees the registers
           left by the second mask call. */
        __asm__ volatile (
            "lw a5, 0(%[table])\n\t"
            "mv a0, %[event_mask]\n\t"
            "li a1, 3\n\t"
            "lw a5, 128(a5)\n\t"
            "jalr ra, 0(a5)\n\t"
            "lw a5, 0(%[table])\n\t"
            "mv a0, %[le_mask]\n\t"
            "li a1, 4\n\t"
            "lw a5, 128(a5)\n\t"
            "jalr ra, 0(a5)\n\t"
            "lw a5, 0(%[table])\n\t"
            "lw a5, 192(a5)\n\t"
            "jalr ra, 0(a5)"
            :
            : [table] "r" (&r_ip_funcs_p),
              [event_mask] "r" (default_event_mask),
              [le_mask] "r" (default_le_event_mask)
            : "a0", HCI_CALL_CLOBBERS
        );
    }

    /* Slot 42 receives a0 as left by slot 21 and supplies the result. */
    register uint32_t result __asm__("a0") = mode;
    __asm__ volatile (
        "lw a5, 0(%[table])\n\t"
        "lw a5, 84(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "lw a5, 0(%[table])\n\t"
        "lw a5, 168(a5)\n\t"
        "jalr ra, 0(a5)"
        : "+r" (result)
        : [table] "r" (&r_ip_funcs_p)
        : HCI_CALL_CLOBBERS
    );
    return result;
}
