/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t lld_adv_env[];
extern uint8_t lld_exp_sync_pos_tab[];
extern void *sdk_cfg_priv_opts;

/* Keep the four calls to the external memcpy symbol. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline void store8(uintptr_t address, uint8_t value)
{
    *(volatile uint8_t *)address = value;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline void store32(uintptr_t address, uint32_t value)
{
    *(volatile alias_u32 *)address = value;
}

static inline uint16_t read_exchange_halfword(uint32_t offset)
{
    typedef uintptr_t (*map_fn)(uint32_t);
    uintptr_t base = ((map_fn)r_plf_funcs_p[188 / 4])(0x1000u);
    return load16(base + offset);
}

static inline void report_assertion(uint32_t line)
{
    typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", line);
}

static inline int32_t sign_extend16(uint16_t value)
{
    return (int32_t)(value ^ 0x8000u) - 0x8000;
}

uint32_t r_lld_adv_pkt_rx_connect_post(uint32_t adv_index,
                                      uint32_t packet_address,
                                      uint32_t third_address,
                                      uint32_t second_address,
                                      void *first_address,
                                      void *connection_flag)
{
    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(void *);

    uint32_t entry = 20u * load8((uintptr_t)p_lld_env + 216u);
    void *message = ((alloc_fn)r_modules_funcs_p[200 / 4])(519, 0, 255, 60);
    uintptr_t out = (uintptr_t)message;
    uintptr_t packet = (uintptr_t)packet_address;
    uintptr_t adv_slot = (uintptr_t)lld_adv_env + 4u * adv_index;
    uintptr_t options = (uintptr_t)&sdk_cfg_priv_opts;

    uint32_t clock = read_exchange_halfword(entry + 10u);
    if ((clock & 0xf000u) != 0)
        report_assertion(1000);
    clock = (clock << 16) | read_exchange_halfword(entry + 8u);

    uint32_t fine_count = read_exchange_halfword(entry + 12u);
    uint32_t phy = read_exchange_halfword(entry + 6u) >> 14;
    uint32_t sync_pos = load16((uintptr_t)lld_exp_sync_pos_tab + 2u * phy);
    uint16_t phase_bits = (uint16_t)(624u - (fine_count & 1023u) -
                                     2u * sync_pos);
    if ((load8(options + 60u) & 8u) != 0 && phy >= 2u)
        phase_bits = (uint16_t)(phase_bits - 2u * load16(options + 62u));

    int32_t phase = sign_extend16(phase_bits);
    if ((uint16_t)(phase + 1249) > 1873u)
        report_assertion(1886);

    while (phase < 0) {
        phase_bits = (uint16_t)(phase_bits + 625u);
        phase = sign_extend16(phase_bits);
        clock = (clock - 1u) & 0x0fffffffu;
    }

    store8(out + 53u, 1);
    store8(out, (uint8_t)adv_index);
    store8(out + 1u, 0);

    uintptr_t adv = load32(adv_slot);
    uint8_t channel_selection = 1;
    if ((load16(adv + 116u) & 16u) != 0)
        channel_selection = (uint8_t)((read_exchange_halfword(entry + 4u) >> 5) & 1u);
    store8(out + 54u, channel_selection);

    adv = load32(adv_slot);
    uint8_t adv_value = 0;
    if (load16(adv + 120u) != 0)
        adv_value = load8(adv + 134u);
    store8(out + 56u, adv_value);

    store16(out + 2u, load16(packet + 12u));
    store16(out + 4u, load16(packet + 14u));
    store16(out + 6u, load16(packet + 16u));
    store8(out + 8u, load8(packet + 18u));
    store8(out + 27u, load8(packet + 19u));
    store16(out + 28u, load16(packet + 20u));
    store16(out + 30u, load16(packet + 22u));
    store16(out + 32u, load16(packet + 24u));
    store16(out + 34u, load16(packet + 26u));
    copy_bytes((void *)(out + 36u), (const void *)(packet + 28u), 5);

    uint8_t packed = load8(packet + 33u);
    store8(out + 41u, packed & 31u);
    store8(out + 42u, packed >> 5);
    copy_bytes((void *)(out + 9u), first_address, 6);
    copy_bytes((void *)(out + 15u), (const void *)(uintptr_t)second_address, 6);
    copy_bytes((void *)(out + 21u), (const void *)(uintptr_t)third_address, 6);

    store32(out + 48u, clock);
    store16(out + 44u, phase_bits);
    store8(out + 55u, (uint8_t)(uintptr_t)connection_flag);
    store8(out + 52u, (uint8_t)(read_exchange_halfword(entry + 6u) >> 14));

    return ((send_fn)r_modules_funcs_p[224 / 4])(message);
}
