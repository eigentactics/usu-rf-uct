/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*nvds_lookup_fn)(uint32_t, void *, uint32_t *);
typedef void (*nvds_write_fn)(uint32_t, uint32_t, const uint8_t *);

extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");
extern void **r_modules_funcs_p;

extern struct {
    uint32_t first_word;
    nvds_write_fn write;
} nvds_env_slots __asm__("nvds_env");

uint32_t r_nvds_lock(void)
{
    /* The original forwards the incoming a0 unchanged to the lookup. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    if (sdk_cfg_priv_opts_bytes[8] == 0)
        return 7;

    uint32_t header;
    uint32_t offset;
    nvds_lookup_fn lookup = (nvds_lookup_fn)r_modules_funcs_p[560 / 4];
    uint32_t status = lookup(incoming_a0, &header, &offset);

    if (status == 0) {
        uint8_t flags = ((const unsigned char *)&header)[1] & 0xfdu;
        nvds_env_slots.write(offset + 1u, 1u, &flags);
    }

    return status;
}
