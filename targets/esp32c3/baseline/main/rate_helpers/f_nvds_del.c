/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern void **r_modules_funcs_p;
extern uint8_t nvds_env[];

typedef uint32_t (*nvds_lookup_fn)(uint32_t, uint8_t *, uint32_t *);
typedef void (*nvds_write_fn)(uint32_t, uint32_t, const uint8_t *);
typedef nvds_write_fn nvds_write_slot __attribute__((__may_alias__));

uint32_t f_nvds_del(void)
{
    register uint32_t incoming_a0 __asm__("a0");
    uint32_t enabled;

    /* The original entry point forwards a0 despite the void prototype. */
    __asm__ volatile(
        "lui %1, %%hi(sdk_cfg_priv_opts+8)\n\t"
        "lbu %1, %%lo(sdk_cfg_priv_opts+8)(%1)"
        : "=&r"(incoming_a0), "=&r"(enabled)
        :
        : "memory");

    if (enabled == 0)
        return 7;

    _Alignas(4) uint8_t header[4];
    uint32_t address;
    nvds_lookup_fn lookup = (nvds_lookup_fn)r_modules_funcs_p[560 / 4];
    uint32_t status = lookup(incoming_a0, header, &address);

    if (status != 0)
        return status;

    uint8_t flags = header[1];
    if ((flags & 2u) == 0)
        return 5;

    uint8_t updated_flags = (uint8_t)(flags & ~4u);
    nvds_write_fn write = *(const nvds_write_slot *)(nvds_env + 4);
    write(address + 1u, 1u, &updated_flags);
    return 0;
}
