/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The flag is read at offset 9 from the symbol itself, not through it. */
extern unsigned char sdk_cfg_priv_opts[];
extern void **r_osi_funcs_p;
extern void *vflash_mem;

uint32_t r_flash_env_init(void)
{
    if (sdk_cfg_priv_opts[9] == 0) {
        vflash_mem = 0;
        return 1;
    }

    typedef void *(*alloc_fn)(uint32_t);
    alloc_fn allocate = (alloc_fn)r_osi_funcs_p[30];
    void *mem = allocate(2048u);

    vflash_mem = mem;
    return mem != 0;
}
