/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

static uint32_t cca_load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t r_lld_cca_chm_update_check(void)
{
    const unsigned char *cca = (const unsigned char *)(uintptr_t)p_lld_cca;

    if ((cca[4] & 8u) != 0 && cca[37] <= 16u) {
        void (*check)(void) = (void (*)(void))r_ip_funcs_p[615];
        check();
    }

    const uint32_t addr = p_lld_cca;
    cca = (const unsigned char *)(uintptr_t)addr;
    if (cca[38] != 0)
        return addr;

    const void *current_map = (const void *)(uintptr_t)cca_load_le32(cca + 28);
    int diff = memcmp(cca + 32, current_map, 5);
    if (diff == 0)
        return 0;

    uint32_t (*update)(int) = (uint32_t (*)(int))r_ip_funcs_p[301];
    return update(diff);
}
