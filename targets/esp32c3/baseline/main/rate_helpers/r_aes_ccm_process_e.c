/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void *ccm_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t ccm_u16 __attribute__((__may_alias__));
typedef uint32_t ccm_u32 __attribute__((__may_alias__));

typedef void (*ccm_continue_fn)(void *);
typedef void (*ccm_xor_msb_fn)(void *, const void *, const void *,
                               uint32_t, uint32_t);
typedef void (*ccm_xor_lsb_fn)(void *, const void *, const void *, uint32_t);
typedef void (*ccm_done_fn)(uint32_t, uintptr_t);

static uint32_t ccm_continue(void *ctx)
{
    ((ccm_continue_fn)r_modules_funcs_p[192])(ctx);
    return 0;
}

uint32_t r_aes_ccm_process_e(void *ctx, uint32_t result_addr,
                             uint32_t arg2, uint32_t arg3,
                             uint32_t arg4, void *arg5, uint32_t arg6)
{
    uint8_t *c = ctx;
    const uint8_t flags = c[81];
    const uint8_t *result = (const uint8_t *)(uintptr_t)result_addr;

    (void)arg2;
    (void)arg3;
    (void)arg4;
    (void)arg5;
    (void)arg6;

    if (flags & 0x02u) {
        ccm_copy(c + 63, result, 16);

        if (flags & 0x10u) {
            if (c[79] != 0)
                c[81] = (uint8_t)((flags & ~0x10u) | 0x04u);
            else
                c[81] = (uint8_t)((flags & ~0x16u) | 0x08u);
            c[46] = 0;
        } else if (flags & 0x04u) {
            uint8_t next = (uint8_t)(c[46] + 1u);
            int aad_length = c[79];
            c[46] = next;
            if (aad_length < (int)next * 16 - 2) {
                /* Retail shares the flag store with the 0x10 path, which also clears c[46]. */
                c[81] = (uint8_t)((flags & ~0x06u) | 0x08u);
                c[46] = 0;
            }
        } else {
            uint32_t offset = (uint32_t)c[46] * 16u;
            c[81] = (uint8_t)(flags & ~0x02u);
            if (offset >= *(const ccm_u16 *)(c + 44))
                c[81] = (uint8_t)((flags & ~0x0au) | 0x10u);
        }

        return ccm_continue(ctx);
    }

    uint32_t payload_length = *(const ccm_u16 *)(c + 44);

    if (flags & 0x10u) {
        uint32_t status = 0;
        uint8_t tag_length = c[80];

        if (flags & 0x01u) {
            uintptr_t out = *(const ccm_u32 *)(c + 40);
            for (uint8_t i = 0; i < c[80]; ++i) {
                uint8_t stream_byte =
                    *(const uint8_t *)((uintptr_t)result + 15u - i);
                uint8_t mac_byte =
                    *(const uint8_t *)((uintptr_t)c + 78u - i);
                *(uint8_t *)(out + payload_length + i) =
                    (uint8_t)(mac_byte ^ stream_byte);
            }
        } else {
            uintptr_t in = *(const ccm_u32 *)(c + 36);
            for (uint32_t i = 0; i < tag_length; ++i) {
                uint8_t stream_byte =
                    *(const uint8_t *)((uintptr_t)result + 15u - i);
                uint8_t tag_byte =
                    *(const uint8_t *)(in + payload_length + i);
                uint8_t mac_byte =
                    *(const uint8_t *)((uintptr_t)c + 78u - i);
                if ((uint8_t)(tag_byte ^ stream_byte) != mac_byte) {
                    status = 1;
                    break;
                }
            }
        }

        uintptr_t done = *(const ccm_u32 *)(c + 24);
        if (done != 0)
            ((ccm_done_fn)done)(status, *(const ccm_u32 *)(c + 20));
        return 1;
    }

    uint32_t offset = (uint32_t)c[46] * 16u;
    uint32_t count = 16;
    if (offset + 15u >= payload_length)
        count = (uint8_t)(payload_length - offset);

    const void *in = (const void *)
        ((uintptr_t)*(const ccm_u32 *)(c + 36) + offset);
    void *out = (void *)
        ((uintptr_t)*(const ccm_u32 *)(c + 40) + offset);
    uint8_t *mac = c + 63;

    if (flags & 0x01u) {
        ((ccm_xor_msb_fn)r_modules_funcs_p[194])(mac, mac, in, count, 0);
        ((ccm_xor_lsb_fn)r_modules_funcs_p[195])(out, in, result, count);
    } else {
        ((ccm_xor_lsb_fn)r_modules_funcs_p[195])(out, in, result, count);
        ((ccm_xor_msb_fn)r_modules_funcs_p[194])(mac, mac, out, count, 0);
    }

    c[81] |= 0x02u;
    c[46] = (uint8_t)(c[46] + 1u);
    return ccm_continue(ctx);
}
