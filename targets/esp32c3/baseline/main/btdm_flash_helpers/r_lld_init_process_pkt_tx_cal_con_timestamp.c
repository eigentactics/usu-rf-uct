/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *lld_init_env;
extern const unsigned char co_rate_to_phy[];
extern const unsigned char sdk_cfg_priv_opts[];
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uintptr_t r_assert_err(uint32_t condition, const char *file,
                              uint32_t line);
extern const char lld_init_timestamp_assert_file[]
    __asm__("w59_lld_init_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load_u8(uintptr_t addr)
{
    return *(const volatile unsigned char *)addr;
}

static inline uint16_t load_u16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load_u32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

uint32_t r_lld_init_process_pkt_tx_cal_con_timestamp(uint32_t index)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    const uintptr_t env = (uintptr_t)lld_init_env;
    const uint8_t rate = load_u8(env + 78u);
    const uint8_t phy = load_u8((uintptr_t)co_rate_to_phy + rate);
    const uintptr_t entry = load_u32(env + (index << 2));
    const uint8_t slot = load_u8(entry + 82u);
    const uintptr_t emi = r_emi_get_mem_addr_by_offset(1024u);
    const uint8_t option = load_u8((uintptr_t)sdk_cfg_priv_opts + 54u);
    const uint32_t base = load_u32(env + 84u);
    const uint32_t delay = (uint32_t)load_u16(emi + 90u * slot + 68u) << 2;

    if (option != 0u) {
        uint32_t adjustment = 1u;
        if (load_u8(env + 89u) != 0u)
            adjustment = 2u + (load_u8(env + 78u) > 1u);

        return (base + delay + (adjustment << 2)) & mask;
    }

    const uintptr_t timing = env + 10u * phy;
    const uint32_t offset = (uint32_t)load_u16(timing + 4u) << 1;
    const uint32_t period = (uint32_t)load_u16(timing + 2u) << 2;
    if (period == 0u)
        (void)r_assert_err(0u, lld_init_timestamp_assert_file, 148u);

    const uint32_t phase = (base - offset) & mask;
    /* RV32 REMU returns its dividend when the divisor is zero. */
    const uint32_t remainder = period != 0u ? phase % period : phase;
    uint32_t timestamp = (base + period - remainder) & mask;

    if (((timestamp - base) & mask) < delay)
        timestamp = (timestamp + ((uint32_t)load_u16(timing + 2u) << 2)) & mask;

    return timestamp;
}
