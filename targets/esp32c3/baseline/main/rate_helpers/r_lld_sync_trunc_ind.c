/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t lld_sync_env[];

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*sync_fn)(void *, uint32_t);
typedef uint32_t (*send_fn)(void *);

uint32_t r_lld_sync_trunc_ind(void *arg)
{
    uint32_t index = (uint32_t)(uintptr_t)arg;
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200u / 4u];
    uint8_t *msg = alloc(516u, 0u, 255u, 28u);

    uint32_t offset = index << 2;
    uint32_t env = *(const alias_u32 *)(const void *)(lld_sync_env + offset);
    sync_fn sync = (sync_fn)r_ip_funcs_p[360u / 4u];
    sync((void *)(uintptr_t)env, 2u);

    msg[0] = (uint8_t)index;
    msg[11] = 127u;
    *(alias_u16 *)(void *)(msg + 12) = 639u;

    void **modules = r_modules_funcs_p;
    msg[14] = 0u;
    return ((send_fn)modules[224u / 4u])(msg);
}
