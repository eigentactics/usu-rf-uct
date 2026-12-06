/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* Keep the original external memcpy call even with builtins enabled. */
extern void *peer_rpa_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*lookup_fn)(uint32_t, uint32_t, uint32_t);
typedef void *(*map_fn)(uint16_t);

uint32_t r_lld_res_list_peer_rpa_get(uint32_t arg0, uint32_t arg1,
                                   uint32_t dst)
{
    uint32_t index = ((lookup_fn)r_ip_funcs_p[152])(arg0, arg1, dst);
    if (index > 9u)
        return 2u;

    uint32_t offset = 52u * index;
    uintptr_t base = (uintptr_t)((map_fn)r_plf_funcs_p[47])(0x0c60u);
    uint16_t flags = *(const volatile uint16_t *)(base + offset);
    if ((flags & 0x0008u) == 0u)
        return 2u;

    const void *src =
        ((map_fn)r_plf_funcs_p[47])((uint16_t)(0x0c72u + offset));
    peer_rpa_copy((void *)(uintptr_t)dst, src, 6u);
    return 0u;
}
