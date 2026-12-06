/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t co_rate_to_phy[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

/* This symbol is accessed by address, not loaded as a pointer. */
extern uint8_t llc_sdk_cfg_bytes[] __asm__("sdk_cfg_priv_opts");

/* Keep the three copies as external calls even at fixed sizes. */
extern void *llc_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t llc_u16 __attribute__((__may_alias__));
typedef uint32_t llc_u32 __attribute__((__may_alias__));

#define U16_AT(base, offset) (*(llc_u16 *)((base) + (offset)))
#define U32_AT(base, offset) (*(llc_u32 *)((base) + (offset)))
#define ENTRY(table, offset, result, ...) \
    ((result (*)(__VA_ARGS__))((table)[(offset) / 4u]))

uint32_t r_llc_start(void *link, uint32_t params_addr, uint32_t features_addr)
{
    const uint32_t id = (uint32_t)(uintptr_t)link;
    uint8_t *params = (uint8_t *)(uintptr_t)params_addr;
    const uint8_t *features = (const uint8_t *)(uintptr_t)features_addr;

    const uint8_t *limits =
        ENTRY(r_plf_funcs_p, 56, const uint8_t *, void)();
    if (id >= limits[13])
        return 9;

    uint8_t *slot = llc_env + 4u * id;
    uint32_t existing = U32_AT(slot, 0);
    if (existing != 0) {
        ENTRY(r_plf_funcs_p, 12, void,
              uint32_t, uint32_t, const char *, uint32_t)(
            id, existing, "llc.c", 292);
        return 255;
    }

    uint8_t *env =
        ENTRY(r_modules_funcs_p, 288, uint8_t *, uint32_t, uint32_t)(76, 0);
    U32_AT(slot, 0) = (uint32_t)(uintptr_t)env;
    if (env == NULL)
        return 7;

    ENTRY(r_modules_funcs_p, 340, void, uint32_t, uint32_t)(
        (id << 8) | 1u, 0);
    ENTRY(r_modules_funcs_p, 44, void, void *)(env + 40);

    uint8_t flags = env[68];
    env[69] = 0;
    U16_AT(env, 70) = 0;
    env[68] = flags & 0xf0u;

    U16_AT(env, 14) = U16_AT(params, 10);
    uint16_t value = U16_AT(params, 12);
    U16_AT(env, 66) = 0;
    env[73] = 0;
    U16_AT(env, 16) = value;
    U16_AT(env, 18) = U16_AT(params, 14);
    llc_memcpy(env + 8, params + 16, 5);

    const void *defaults = ENTRY(r_ip_funcs_p, 1252, const void *, void)();
    llc_memcpy(env + 48, defaults, 8);

    limits = ENTRY(r_plf_funcs_p, 56, const uint8_t *, void)();
    if (id < limits[13]) {
        uint8_t *current = (uint8_t *)(uintptr_t)U32_AT(slot, 0);
        if (current != NULL)
            current[48] &= 0xfbu;
    }

    U16_AT(env, 20) = 27;
    uint8_t rate = params[36];
    uint8_t phy = co_rate_to_phy[rate];
    uint16_t time = phy == 3 ? 2704 : 328;
    U16_AT(env, 24) = time;
    U16_AT(env, 26) = time;
    U16_AT(env, 30) = 519;
    U16_AT(env, 22) = 27;
    env[28] = phy;
    env[29] = phy;

    llc_memcpy(env + 32, features, 8);
    if (phy == 3) {
        value = U16_AT(env, 34);
        U16_AT(env, 34) = value < 2704 ? 2704 : value;
    }

    uint8_t role = params[37];
    value = U16_AT(env, 66);
    U32_AT(env, 0) = 0;
    U16_AT(env, 66) = (uint16_t)((value & 0xfffeu) | (role == 0));

    /* Offsets 23, 26, and 27 are padding left unwritten by the original. */
    _Alignas(uint32_t) uint8_t args[40];
    uint32_t first = U32_AT(params, 0);
    U32_AT(env, 4) = 0;
    args[36] = role;
    U32_AT(args, 0) = first;
    U16_AT(args, 4) = U16_AT(params, 4);
    args[6] = params[6];
    args[7] = params[7];
    U32_AT(args, 8) = U32_AT(params, 8);
    U32_AT(args, 12) = U32_AT(params, 12);
    U32_AT(args, 16) = U32_AT(params, 16);
    args[20] = params[20];
    args[21] = params[21];
    args[22] = params[22];
    U16_AT(args, 24) = U16_AT(params, 24);
    U32_AT(args, 28) = U32_AT(params, 28);
    U32_AT(args, 32) = U32_AT(params, 32);
    args[37] = rate;
    U16_AT(args, 38) = U16_AT(params, 38);

    uint32_t result =
        ENTRY(r_ip_funcs_p, 944, uint32_t, uint32_t, void *)(id, args);

    if (llc_sdk_cfg_bytes[56] != 0) {
        const uint8_t *cfg =
            ENTRY(r_plf_funcs_p, 240, const uint8_t *, void)();
        if (cfg[32] != 0)
            ENTRY(r_ip_funcs_p, 1556, void, uint32_t, uint32_t)(id, 3000);
    }

    if (llc_sdk_cfg_bytes[57] != 0) {
        const uint8_t *cfg =
            ENTRY(r_plf_funcs_p, 240, const uint8_t *, void)();
        if (cfg[24] != 0)
            ENTRY(r_ip_funcs_p, 1624, void, uint32_t)(id);
    }

    if (llc_sdk_cfg_bytes[55] != 0)
        ENTRY(r_ip_funcs_p, 1480, void, uint32_t)(id);

    return result;
}
