/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uintptr_t (*platform_fn)(uintptr_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_fn)(void *, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void (*status_fn)(uint32_t, uint32_t, uint32_t);

static inline uint8_t *load_env(uintptr_t slot)
{
    return (uint8_t *)(uintptr_t)*(const alias_u32 *)slot;
}

uint32_t f_hci_le_set_phy_cmd_handler(void *link_arg, uint32_t cmd_arg,
                                     uint32_t opcode)
{
    uint32_t link = (uint32_t)(uintptr_t)link_arg;
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)cmd_arg;
    uintptr_t slot = (uintptr_t)llc_env + (link << 2);
    platform_fn first = (platform_fn)r_plf_funcs_p[56 / 4];
    uint8_t *initial_env = load_env(slot);
    uint32_t feature_2m = 0;
    uint32_t feature_coded = 0;
    uint32_t status = 12;
    uint8_t *env;

    uintptr_t cfg = first((uintptr_t)link_arg);
    cfg = ((platform_fn)r_plf_funcs_p[56 / 4])(cfg);
    if (link < ((const uint8_t *)cfg)[13]) {
        env = load_env(slot);
        if (env != 0)
            feature_2m = env[49] & 1u;
    }

    cfg = ((platform_fn)r_plf_funcs_p[56 / 4])(cfg);
    cfg = ((platform_fn)r_plf_funcs_p[56 / 4])(cfg);
    if (link < ((const uint8_t *)cfg)[13]) {
        env = load_env(slot);
        if (env != 0)
            feature_coded = (env[49] >> 3) & 1u;
    }

    cfg = ((platform_fn)r_plf_funcs_p[56 / 4])(cfg);
    if (link >= ((const uint8_t *)cfg)[13])
        goto complete;

    env = load_env(slot);
    if (env == 0 || (env[68] & 3u) == 3u)
        goto complete;

    if (initial_env[69] & 64u) {
        status = 58;
        goto complete;
    }

    uint32_t all_phys = cmd[2];
    uint32_t tx_any = all_phys & 1u;
    uint32_t rx_any = all_phys & 2u;
    uint32_t rx = rx_any ? 0u : cmd[4];
    uint32_t tx = tx_any ? 0u : cmd[3];

    if ((!rx_any && rx == 0) || (!tx_any && tx == 0)) {
        status = 18;
        goto complete;
    }

    uint32_t supported = 1u | (feature_2m << 1) | (feature_coded << 2);
    if ((rx | tx) & ~7u) {
        status = 17;
        goto complete;
    }

    if ((!rx_any && !(rx & supported)) ||
        (!tx_any && !(tx & supported))) {
        status = 26;
        goto complete;
    }

    uint32_t task = (link << 8) | 1u;
    uint8_t *msg = ((alloc_fn)r_modules_funcs_p[200 / 4])(270, task, task, 20);
    msg[4] = 9;
    ((init_fn)r_ip_funcs_p[1668 / 4])(msg, link, 0);
    *(alias_u32 *)msg = (uint32_t)(uintptr_t)r_ip_funcs_p[1612 / 4];

    all_phys = cmd[2];
    msg[11] = (uint8_t)((all_phys & 2u) ? supported : (cmd[4] & supported));
    msg[10] = (uint8_t)((all_phys & 1u) ? supported : (cmd[3] & supported));
    *(alias_u16 *)(msg + 16) = *(const alias_u16 *)(cmd + 6);
    msg[14] = 1;
    ((send_fn)r_modules_funcs_p[224 / 4])(msg);
    initial_env[69] |= 64u;
    status = 0;

complete:
    ((status_fn)r_ip_funcs_p[1588 / 4])(link, opcode, status);
    return 0;
}
