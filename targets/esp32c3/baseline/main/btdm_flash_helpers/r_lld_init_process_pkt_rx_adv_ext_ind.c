/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void *p_lld_env;
extern uint32_t init_rx_aux_data;

extern uint32_t r_emi_get_mem_addr_by_offset(uint32_t);
extern uint32_t r_assert_err(uint32_t, const char *, uint32_t);
extern uint32_t r_lld_calc_aux_rx(void *, uint32_t, uint32_t);

/* Keep these copies as external calls, even when the size is constant. */
extern void *rx_ext_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t rx_ext_u16 __attribute__((__may_alias__));
typedef uint32_t rx_ext_u32 __attribute__((__may_alias__));

static inline uint8_t rx_ext_load8(uint32_t address)
{
    return *(const volatile uint8_t *)(uintptr_t)address;
}

static inline uint16_t rx_ext_load16(uint32_t address)
{
    return *(const volatile rx_ext_u16 *)(uintptr_t)address;
}

static inline uint32_t rx_ext_load32(uint32_t address)
{
    return *(const volatile rx_ext_u32 *)(uintptr_t)address;
}

static inline uint16_t rx_ext_load_le_bytes(uint32_t address)
{
    uint16_t high = rx_ext_load8(address + 1u);
    uint16_t low = rx_ext_load8(address);
    return (uint16_t)((high << 8) | low);
}

uint32_t r_lld_init_process_pkt_rx_adv_ext_ind(uint32_t index,
                                               uint32_t packet_address)
{
    uint32_t env_table = rx_ext_load32((uint32_t)(uintptr_t)lld_init_env);
    uint32_t env = rx_ext_load32(env_table + (index << 2));
    volatile uint8_t *state = (volatile uint8_t *)(uintptr_t)env;
    uint32_t slot = rx_ext_load8((uint32_t)(uintptr_t)p_lld_env + 216u);
    uint32_t desc_offset = 20u * slot;
    uint32_t result = r_emi_get_mem_addr_by_offset(0x1000u);
    uint16_t flags = rx_ext_load16(result + desc_offset + 16u);
    uint32_t offset = 0;

    result = r_emi_get_mem_addr_by_offset(0x1000u);
    if ((rx_ext_load16(result + desc_offset + 4u) & 0x0fu) != 7u)
        return r_assert_err(0, "lld_init.c", 710);

    state[61] = 0;
    if (flags & 0x0100u) {
        result = r_emi_get_mem_addr_by_offset(packet_address);
        result = (uint32_t)(uintptr_t)
            rx_ext_copy((void *)(uintptr_t)(env + 50u),
                        (const void *)(uintptr_t)result, 6);
        offset = 6;
    }
    if (flags & 0x0200u)
        offset += 6;
    if (flags & 0x0400u)
        offset += 1;

    if ((flags & 0x1800u) == 0x1800u) {
        /* The AuxPtr supplies only the low 24 bits of this argument. */
        uint32_t aux = 0;

        result = r_emi_get_mem_addr_by_offset((uint16_t)(packet_address + offset));
        *(volatile rx_ext_u16 *)(uintptr_t)(env + 56u) =
            rx_ext_load_le_bytes(result);

        result = r_emi_get_mem_addr_by_offset((uint16_t)(packet_address + offset + 2u));
        rx_ext_copy(&aux, (const void *)(uintptr_t)result, 3);
        init_rx_aux_data = aux;

        result = r_emi_get_mem_addr_by_offset(0x1000u);
        if (rx_ext_load16(result + desc_offset + 2u) & 0x0200u) {
            state[61] = 2;
        } else if (((aux >> 21) & 7u) <= 2u) {
            result = r_lld_calc_aux_rx((void *)(uintptr_t)(env + 64u),
                                       slot, aux);
            if (result != 0)
                state[61] = 1;
        }
        offset += 5;
    } else if (flags & 0x0800u) {
        result = r_emi_get_mem_addr_by_offset((uint16_t)(packet_address + offset));
        *(volatile rx_ext_u16 *)(uintptr_t)(env + 58u) =
            rx_ext_load_le_bytes(result);
        offset += 2;
    }

    if (flags & 0x2000u)
        offset += 18;
    if (flags & 0x4000u) {
        result = r_emi_get_mem_addr_by_offset((uint16_t)(packet_address + offset));
        state[60] = rx_ext_load8(result);
    }

    return result;
}
