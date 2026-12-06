/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int wapi_sm_check_header(uint8_t *, uint8_t *, uint32_t);

/*
 * The retail entry point takes the packet length from a3, not a2.
 * Forward the entry registers unchanged so the C implementation sees
 * the same a3 value. The three-argument prototype does not specify a3.
 */
__asm__(
    ".pushsection .text.wapi_sm_check_header,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl wapi_sm_check_header\n"
    ".type wapi_sm_check_header, @function\n"
    "wapi_sm_check_header:\n"
    "tail wapi_sm_check_header_impl\n"
    ".size wapi_sm_check_header, .-wapi_sm_check_header\n"
    ".popsection\n"
);

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

static uint32_t read_be16(const uint8_t *p)
{
    return ((uint32_t)p[0] << 8) | p[1];
}

static int wapi_sm_check_header_impl(uint8_t *, uint8_t *, uint32_t, uint32_t)
    __attribute__((__used__, __noinline__));

static int wapi_sm_check_header_impl(uint8_t *state, uint8_t *packet,
                                     uint32_t unused_a2, uint32_t length)
{
    const char *message;

    (void)unused_a2;

    if (length < 12) {
        message = "WAPI: Wrong Length";
    } else if (read_be16(packet) != 1) {
        message = "WAPI: Wrong WAPI Version";
    } else if (packet[2] != 1) {
        message = "WAPI: Wrong WAPI Type";
    } else {
        uint32_t mode = *(const alias_u32 *)(state + 380);
        unsigned cutoff = mode == 0x1000u ? 7u : 2u;

        if (packet[3] <= cutoff) {
            message = "WAPI: Wrong packet subtype";
        } else if (read_be16(packet + 6) != length) {
            message = "WAPI: Wrong packet length";
        } else if (read_be16(packet + 8) <
                   *(const alias_u16 *)(state + 368)) {
            message = "WAPI: Wrong receive packet sequence";
        } else {
            return 0;
        }
    }

    wifi_log(1u, 4u, 1u, message);
    return -1;
}
