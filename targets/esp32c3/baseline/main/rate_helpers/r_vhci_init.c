/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *btdm_env_p;
extern void *vhci_env_p;
extern void **r_osi_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint32_t vhci_word_t __attribute__((__may_alias__));
typedef uint32_t (*vhci_create_fn_t)(uint32_t, uint32_t);

uint32_t r_vhci_init(void)
{
    const unsigned char *btdm = btdm_env_p;
    unsigned char *env = (void *)(uintptr_t)
        *(const vhci_word_t *)(btdm + 36);

    vhci_env_p = env;
    if (env == 0) {
        uint32_t level = *(const vhci_word_t *)g_bt_plf_log_level;
        if (level != 0 && level <= INT32_MAX)
            ets_printf("%s %d\n", "vhci.c", 53);

        for (;;) {
        }
    }

    env[0] = 1;
    vhci_create_fn_t create = (vhci_create_fn_t)r_osi_funcs_p[9];
    uint32_t result = create(1, 1);
    *(vhci_word_t *)(env + 4) = result;
    return result;
}
