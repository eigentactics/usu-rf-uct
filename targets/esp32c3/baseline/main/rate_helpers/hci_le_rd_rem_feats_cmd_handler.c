/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

typedef const uint8_t *(*platform_get_fn)(uintptr_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_fn)(uint8_t *, uint32_t, uint32_t);
typedef void (*send_fn)(uint8_t *);
typedef void (*status_fn)(uint32_t, uint32_t, uint32_t);

uint32_t hci_le_rd_rem_feats_cmd_handler(void *arg0, uint32_t unused,
                                       uint32_t opcode)
{
    uint32_t link = (uint32_t)(uintptr_t)arg0;
    const volatile word_alias *slot =
        (const volatile word_alias *)((uintptr_t)llc_env + (link << 2));
    volatile uint8_t *saved_env = (volatile uint8_t *)(uintptr_t)*slot;
    const volatile uint8_t *cfg;
    const volatile uint8_t *current_env;
    uint32_t status = 12;

    (void)unused;
    cfg = ((platform_get_fn)r_plf_funcs_p[14])((uintptr_t)arg0);
    if (link >= cfg[13])
        goto report;

    current_env = (const volatile uint8_t *)(uintptr_t)*slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u)
        goto report;

    if ((saved_env[69] & 4u) != 0) {
        status = 58;
        goto report;
    }

    cfg = ((platform_get_fn)r_plf_funcs_p[14])((uintptr_t)cfg);
    if (link < cfg[13]) {
        current_env = (const volatile uint8_t *)(uintptr_t)*slot;
        if (current_env != 0 && (current_env[48] & 8u) != 0)
            goto start;
    }

    if ((*(const volatile half_alias *)(saved_env + 66) & 0x81u) == 0) {
        status = 26;
        goto report;
    }

start:
    {
        uint32_t task = (link << 8) | 1u;
        uint8_t *msg = ((alloc_fn)r_modules_funcs_p[50])(263, task, task, 12);

        ((volatile uint8_t *)msg)[4] = 4;
        ((init_fn)r_ip_funcs_p[417])(msg, link, 0);
        ((volatile uint8_t *)msg)[8] = 1;
        *(volatile word_alias *)msg = (uint32_t)(uintptr_t)r_ip_funcs_p[362];
        ((send_fn)r_modules_funcs_p[56])(msg);
        saved_env[69] = saved_env[69] | 4u;
        status = 0;
    }

report:
    ((status_fn)r_ip_funcs_p[397])(link, opcode, status);
    return 0;
}
