/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

/* Keep the original external memcpy call rather than expanding it inline. */
extern void *copy_received_pdu(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load_u16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load_u32(const void *p)
{
    return *(const alias_u32 *)p;
}

#define IP(offset, type)      ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF(offset, type)     ((type)r_plf_funcs_p[(offset) / 4u])
#define MODULES(offset, type) ((type)r_modules_funcs_p[(offset) / 4u])

typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef const uint8_t *(*bytes_get_fn)(void);
typedef uint32_t (*unpack_fn)(void *, const void *, uint16_t *,
                              uint32_t, const void *);
typedef uint8_t (*pdu_handler_fn)(uint32_t, void *, uint16_t);
typedef pdu_handler_fn (*handler_get_fn)(uint32_t);
typedef void (*post_handler_fn)(uint8_t *, uint32_t, void *, uint16_t);
typedef uint16_t *(*mask_get_fn)(void);
typedef void (*terminate_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*reject_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint8_t (*unknown_fn)(uint32_t, uint32_t, uint16_t);
typedef void (*release_fn)(uint16_t, void *);
typedef void (*link_fn)(uint32_t);

uint32_t r_lld_llcp_rx_ind_handler_hack(uint32_t msg_id, uint32_t msg_addr,
                                      uint32_t task_id)
{
    const uint8_t *msg = (const uint8_t *)(uintptr_t)msg_addr;
    uint32_t link = task_id >> 8;
    const uint8_t *env =
        (const uint8_t *)(uintptr_t)load_u32(llc_env + 4u * link);
    const uint8_t *descriptors;
    _Alignas(4) uint8_t raw[27];
    _Alignas(16) uint8_t pdu[48];
    uint8_t status;

    (void)msg_id;

    if (env == NULL)
        PLF(12, assert_fn)(link, 0, "llc_llcp.c", 254);

    descriptors = IP(1476, bytes_get_fn)();

    if (env == NULL || (load_u16(env + 66) & 64u) != 0)
        goto release;

    copy_received_pdu(raw, (const void *)(uintptr_t)load_u32(msg + 8), 27);
    pdu[0] = raw[0];

    if (pdu[0] > 34u) {
        uint8_t state = env[68] & 3u;
        status = 25;
        if (state == 3u)
            goto release;
        if (state != 0u)
            goto terminate;
    } else {
        const uint8_t *desc = descriptors + 12u * pdu[0];
        uint16_t wire_len = load_u16(desc + 8);

        if (wire_len != msg[2]) {
            status = 25;
        } else {
            uint16_t unpacked_len = 48;
            const void *format = (const void *)(uintptr_t)load_u32(desc + 4);
            uint32_t result = MODULES(24, unpack_fn)(
                pdu, raw, &unpacked_len, wire_len, format);
            uint8_t state = env[68] & 3u;
            status = result == 0u ? 0u : 30u;

            if (state != 2u) {
                uint8_t flags = descriptors[12u * pdu[0] + 10u];
                /* Retail tests flag bit 0 in state 0, bit 2 in state 1 and bit 3 in state 3
                   (andi 1 at +0x226, .L36, .L35), as the flash copy does; not 1 << state
                   (Bug C1-2, found by the verifier audit's alternate fill). */
                uint8_t allowed = state == 1u ? 4u : state == 3u ? 8u : 1u;

                if ((flags & allowed) == 0u) {
                    if (state == 1u)
                        goto terminate;
                    goto release;
                }
            }
        }
    }

    {
        const uint8_t *config = PLF(240, bytes_get_fn)();
        if (config[24] == 0u && pdu[0] > 21u)
            status = 25;
    }

    if (status == 0u) {
        pdu_handler_fn handler;

        if (pdu[0] > 34u)
            PLF(12, assert_fn)(task_id, pdu[0], "llc_llcp.c", 402);

        status = IP(2284, pdu_handler_fn)(link, pdu, load_u16(msg));
        handler = IP(2280, handler_get_fn)(pdu[0]);

        if (status == 0u && handler != NULL) {
            status = handler(link, pdu, load_u16(msg));
            IP(2288, post_handler_fn)(&status, link, pdu, load_u16(msg));
        }

        if (pdu[0] == 6u && status == 0u && (load_u16(env + 66) & 1u) == 0u) {
            uint16_t *mask = IP(2320, mask_get_fn)();
            *mask = (uint16_t)(*mask | (UINT32_C(1) << (link & 31u)));
        }
    } else if (status == 25u) {
        status = IP(1472, unknown_fn)(link, pdu[0], load_u16(msg));
    }

    if (status == 40u || status == 61u) {
        IP(1372, terminate_fn)(link, status, 1);
    } else if (status != 0u) {
        IP(1468, reject_fn)(link, pdu[0], status, 0);
    }
    goto release;

terminate:
    IP(1372, terminate_fn)(link, 61, 1);

release:
    IP(260, release_fn)(load_u16(msg + 4),
                        (void *)(uintptr_t)load_u32(msg + 8));
    if (PLF(240, bytes_get_fn)()[32] != 0u)
        IP(1552, link_fn)(link);

    return 0;
}
