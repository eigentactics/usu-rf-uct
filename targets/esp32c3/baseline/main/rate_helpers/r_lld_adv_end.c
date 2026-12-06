/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*remove_event_fn)(void *, uint32_t);
typedef void (*release_fn)(uint32_t);
typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_msg_fn)(void *);
typedef uint32_t (*free_env_fn)(void *);

uint32_t r_lld_adv_end(uint32_t index, uint32_t notify, uint32_t status)
{
    alias_u32 *slot = (alias_u32 *)((uintptr_t)lld_adv_env + (index << 2));
    uint8_t *env = (uint8_t *)(uintptr_t)*slot;

    if (env == 0)
        return index;

    ((remove_event_fn)r_ip_funcs_p[1720 / 4])(env, 0);
    if (env[149] != 0)
        ((remove_event_fn)r_ip_funcs_p[1720 / 4])(env + 52, 0);

    if ((*(const alias_u16 *)(env + 116) & 8u) != 0)
        ((release_fn)r_ip_funcs_p[1828 / 4])(2);

    if (notify != 0) {
        uint8_t *msg =
            ((alloc_msg_fn)r_modules_funcs_p[200 / 4])(519, 0, 255, 60);

        msg[0] = (uint8_t)index;
        msg[1] = (uint8_t)status;
        msg[53] = 0;

        uint8_t detail = 0;
        if (status != 0 && *(const alias_u16 *)(env + 120) != 0)
            detail = env[134];
        msg[56] = detail;

        ((send_msg_fn)r_modules_funcs_p[224 / 4])(msg);
    }

    uint32_t result =
        ((free_env_fn)r_modules_funcs_p[272 / 4])((void *)(uintptr_t)*slot);
    *slot = 0;
    return result;
}
