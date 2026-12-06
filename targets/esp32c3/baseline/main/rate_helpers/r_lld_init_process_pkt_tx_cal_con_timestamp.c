/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern uint8_t co_rate_to_phy[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* The relocation addresses byte 54 of the symbol itself. */
extern uint8_t sdk_cfg_priv_opts[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load_u8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load_u16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load_u32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

uint32_t r_lld_init_process_pkt_tx_cal_con_timestamp(void *arg)
{
    typedef uintptr_t (*get_base_fn)(uint32_t);
    typedef void (*report_fn)(uint32_t, const char *, uint32_t);
    typedef uint32_t (*timestamp_fn)(uint32_t, uint32_t, uint32_t);

    const uint32_t mask = UINT32_C(0x0fffffff);
    uintptr_t env = load_u32((uintptr_t)lld_init_env);
    uint32_t rate = load_u8(env + 78u);
    uint32_t phy = co_rate_to_phy[rate];
    uintptr_t entry = load_u32(env + ((uintptr_t)arg << 2));
    uint32_t slot = load_u8(entry + 82u);

    uintptr_t base = ((get_base_fn)r_plf_funcs_p[188u / 4u])(1024u);
    uint8_t use_ip = load_u8((uintptr_t)sdk_cfg_priv_opts + 54u);
    uint32_t timestamp = load_u32(env + 84u);
    uint32_t min_delta = (uint32_t)load_u16(base + 90u * slot + 68u) << 2;

    if (use_ip != 0u) {
        uint32_t units = 1u;
        if (load_u8(env + 89u) != 0u)
            units = 2u + (load_u8(env + 78u) > 1u);

        return ((timestamp_fn)r_ip_funcs_p[1132u / 4u])(
            timestamp, min_delta, units << 2);
    }

    uintptr_t params = env + 10u * phy;
    uint32_t offset = (uint32_t)load_u16(params + 4u) << 1;
    uint32_t period = (uint32_t)load_u16(params + 2u) << 2;
    uint32_t phase = (timestamp - offset) & mask;

    if (period == 0u)
        ((report_fn)r_plf_funcs_p[8u / 4u])(0u, "lld_init.c", 148u);

    /* RV32 REMU returns the dividend when the divisor is zero. */
    uint32_t remainder = period != 0u ? phase % period : phase;
    uint32_t result = (timestamp + period - remainder) & mask;

    if (((result - timestamp) & mask) < min_delta)
        result = (result + ((uint32_t)load_u16(params + 2u) << 2)) & mask;

    return result;
}
