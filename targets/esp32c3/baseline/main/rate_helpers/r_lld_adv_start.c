/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint8_t lld_adv_env[];
extern uint8_t rwip_rf[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* The firmware declares these storage symbols as byte arrays but
   accesses their aligned slots as RV32 words. */
typedef uint32_t adv_word_t __attribute__((__may_alias__));
typedef uint16_t adv_half_t __attribute__((__may_alias__));

typedef uint32_t (*adv_get1_t)(uint32_t);
typedef uint32_t (*adv_get2_t)(uint32_t, uint32_t);
typedef uint32_t (*adv_get3_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*adv_rf_power_t)(int32_t, uint32_t);
typedef void (*adv_call1_t)(uint32_t);
typedef void (*adv_call2_t)(uint32_t, uint32_t);
typedef void (*adv_call3_t)(uint32_t, uint32_t, uint32_t);
typedef void (*adv_assert_t)(uint32_t, const char *, uint32_t);

static inline void *adv_entry(void ***table, unsigned byte_offset)
{
    void **entries = *(void **volatile *)table;
    return ((void *volatile *)entries)[byte_offset / 4u];
}

static inline void adv_assert(unsigned line)
{
    ((adv_assert_t)adv_entry(&r_plf_funcs_p, 8))(0, "lld_adv.c", line);
}

static inline uint32_t adv_exchange_base(void)
{
    return ((adv_get1_t)adv_entry(&r_plf_funcs_p, 188))(1024);
}

static inline volatile adv_half_t *adv_exchange_half(uint32_t address)
{
    return (volatile adv_half_t *)(uintptr_t)address;
}

static inline void adv_exchange_write(uint32_t offset, uint16_t value)
{
    uint32_t base = adv_exchange_base();
    *adv_exchange_half(base + offset) = value;
}

static inline uint16_t adv_param_half(const uint8_t *p)
{
    uint32_t high = p[1];
    return (uint16_t)((high << 8) | p[0]);
}

uint32_t r_lld_adv_start(uint32_t index, uint32_t params_addr)
{
    uint32_t slot_addr = (uint32_t)(uintptr_t)lld_adv_env + 4u * index;
    volatile adv_word_t *slot = (volatile adv_word_t *)(uintptr_t)slot_addr;

    if (*slot != 0)
        return 12;

    uint32_t env_addr =
        ((adv_get2_t)adv_entry(&r_modules_funcs_p, 288))(156, 0);
    *slot = env_addr;
    if (env_addr == 0) {
        adv_assert(3554);
        return 12;
    }

    uint8_t *env = (uint8_t *)(uintptr_t)env_addr;
    const uint8_t *params = (const uint8_t *)(uintptr_t)params_addr;
    uint32_t cs_offset = 90u * index;

    /* The indirect call at this site receives the allocator result in a0. */
    uint32_t time =
        ((adv_get1_t)adv_entry(&r_ip_funcs_p, 612))(env_addr);
    void *(*volatile clear_env)(void *, int, size_t) = memset;
    clear_env(env, 0, 156);

    ((adv_call2_t)adv_entry(&r_ip_funcs_p, 1916))(index, params_addr);
    uint32_t setup_result =
        ((adv_get3_t)adv_entry(&r_ip_funcs_p, 1920))(index, params_addr, time);
    ((adv_call2_t)adv_entry(&r_ip_funcs_p, 1924))(index, params_addr);

    adv_exchange_write(cs_offset + 22, 0x8027);

    int32_t power = (int8_t)env[141];
    if (power != 127) {
        adv_call2_t set_power =
            (adv_call2_t)adv_entry(&r_modules_funcs_p, 508);
        uint32_t rf_entry = *(const volatile adv_word_t *)(rwip_rf + 24);
        uint32_t power_code = ((adv_rf_power_t)(uintptr_t)rf_entry)(power, 0);
        set_power(index, power_code);
    }

    adv_exchange_write(cs_offset + 24, 0);
    ((adv_call2_t)adv_entry(&r_ip_funcs_p, 480))(index, setup_result);

    uint16_t descriptor = (uint16_t)(0x1400u + 14u * (uint8_t)(9u * env[135]));
    adv_exchange_write(cs_offset + 28, descriptor);
    adv_exchange_write(cs_offset + 12, 0xbed6);
    adv_exchange_write(cs_offset + 14, 0x8e89);
    adv_exchange_write(cs_offset + 16, 0x5555);
    adv_exchange_write(cs_offset + 18, 0x0055);
    adv_exchange_write(cs_offset + 40, 0);
    adv_exchange_write(cs_offset + 42, 0);

    uint16_t properties = *(const adv_half_t *)(env + 116);
    adv_exchange_write(cs_offset + 32, (uint16_t)((properties >> 1) & 8u));

    uint32_t field144 = (uint32_t)env[144] << 4;
    uint32_t field142 = env[142];
    if (field144 & ~UINT32_C(0x30))
        adv_assert(398);

    uint32_t field142_shifted = field142 << 2;
    if (field142_shifted & ~UINT32_C(0x0c))
        adv_assert(399);
    if (field142 & ~UINT32_C(0x03))
        adv_assert(400);

    adv_exchange_write(cs_offset + 4,
                       (uint16_t)(field144 | field142_shifted | field142));

    uint32_t control = ((uint32_t)params[30] & 1u) << 7;
    if (index & ~UINT32_C(0x1f))
        adv_assert(230);

    adv_exchange_write(cs_offset + 2, (uint16_t)(0x0800u | control | index));
    adv_exchange_write(cs_offset + 6, adv_param_half(params));
    adv_exchange_write(cs_offset + 8, adv_param_half(params + 2));
    adv_exchange_write(cs_offset + 10, adv_param_half(params + 4));

    uint32_t field29 = (uint32_t)params[29] << 5;
    if (field29 & ~UINT32_C(0xe0))
        adv_assert(1601);

    uint32_t field_offset = cs_offset + 38;
    uint32_t read_base = adv_exchange_base();
    uint16_t old_field = *adv_exchange_half(read_base + field_offset);
    uint32_t write_base = adv_exchange_base();
    adv_call3_t schedule = (adv_call3_t)adv_entry(&r_ip_funcs_p, 1928);
    *adv_exchange_half(write_base + field_offset) =
        (uint16_t)(((uint32_t)old_field & ~UINT32_C(0xe0)) | field29);

    schedule(index, params_addr, time);
    ((adv_call1_t)adv_entry(&r_ip_funcs_p, 404))(env_addr);
    return 0;
}
