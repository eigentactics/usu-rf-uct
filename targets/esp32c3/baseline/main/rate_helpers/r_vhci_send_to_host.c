/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *vhci_env_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

uint32_t r_vhci_send_to_host(uint32_t);

typedef uint32_t vhci_word_t __attribute__((__may_alias__));
typedef uint32_t (*vhci_receive_fn)(uint32_t, uint16_t);

static uint32_t vhci_load_word(uintptr_t address)
{
    return *(const volatile vhci_word_t *)address;
}

/* The binary consumes the full incoming a1 before narrowing it for the callback. */
static uint32_t vhci_send_to_host_impl(uint32_t packet, uint32_t length)
    __attribute__((__used__, __noinline__));

static uint32_t vhci_send_to_host_impl(uint32_t packet, uint32_t length)
{
    if (packet == 0 || length == 0) {
        if ((int32_t)vhci_load_word((uintptr_t)g_bt_plf_log_level) > 0)
            ets_printf("%s %d\n", "vhci.c", packet == 0 ? 250 : 251);
        for (;;) {
        }
    }

    uintptr_t callbacks = vhci_load_word((uintptr_t)vhci_env_p + 8u);
    if (callbacks != 0) {
        uintptr_t receive = vhci_load_word(callbacks + 4u);
        if (receive != 0)
            return ((vhci_receive_fn)receive)(packet, (uint16_t)length);
    }

    return packet;
}

/* Forward both incoming argument registers without a compiler-generated prologue. */
__asm__(
    ".pushsection .text.r_vhci_send_to_host,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_vhci_send_to_host\n"
    ".type r_vhci_send_to_host,@function\n"
    "r_vhci_send_to_host:\n"
    "tail vhci_send_to_host_impl\n"
    ".size r_vhci_send_to_host, .-r_vhci_send_to_host\n"
    ".popsection\n"
);
