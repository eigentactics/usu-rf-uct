/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_map_legacy_pdu_to_evt_type[];
extern void **r_plf_funcs_p;

/* Use the external routines even when their sizes are compile-time constants. */
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *scan_memset(void *, int, size_t) __asm__("memset");
extern int scan_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));
typedef uint32_t (*scan_translate_fn)(uint32_t);

static inline uint32_t scan_translate(uint32_t offset)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    void *entry = ((void *volatile *)table)[188u / 4u];
    return ((scan_translate_fn)entry)(offset);
}

static inline uint16_t scan_load16(uint32_t address)
{
    return *(const volatile scan_u16 *)(uintptr_t)address;
}

uint32_t r_lld_scan_process_pkt_rx_legacy_adv(uint32_t scan_index,
                                             uint32_t pdu_type,
                                             uint32_t rx_index,
                                             uint32_t info_address)
{
    if (pdu_type > 6u)
        return scan_index;

    uint32_t env_table = *(const volatile scan_u32 *)(const void *)lld_scan_env;
    uint32_t env_address =
        *(const volatile scan_u32 *)(uintptr_t)(env_table + 4u * scan_index);
    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)env_address;
    volatile uint8_t *info = (volatile uint8_t *)(uintptr_t)info_address;
    void *saved_addr = (void *)(uintptr_t)(env_address + 92u);
    uint8_t addr[6];

    uint32_t desc_offset = 20u * rx_index;
    uint32_t desc_base = scan_translate(0x1000u);
    uint16_t data_offset = scan_load16(desc_base + desc_offset + 18u);
    uint32_t data_address = scan_translate((uint16_t)(data_offset + info[3]));
    scan_memcpy(addr, (const void *)(uintptr_t)data_address, sizeof(addr));

    if (pdu_type == 4u) {
        int result = scan_memcmp(addr, saved_addr, sizeof(addr));
        if (result != 0) {
            env[110] = 0xffu;
            return (uint32_t)result;
        }
    }

    scan_memset((void *)(uintptr_t)(env_address + 88u), 0, 44u);

    uint32_t header_offset = desc_offset + 4u;
    uint16_t header;
    if (pdu_type == 1u) {
        desc_base = scan_translate(0x1000u);
        header = scan_load16(desc_base + header_offset);
        env[112] = (uint8_t)((header >> 7) & 1u);
        info[2] = 6u;
    } else {
        info[4] = 6u;
        info[3] = 0u;
        desc_base = scan_translate(0x1000u);
        header = scan_load16(desc_base + header_offset);
        info[5] = (uint8_t)((header >> 8) - info[4]);
    }

    env[109] = lld_scan_map_legacy_pdu_to_evt_type[pdu_type];
    if (pdu_type == 4u && env[63] == 6u)
        env[109] = 26u;

    *(volatile scan_u16 *)(uintptr_t)(env_address + 114u) = 0x7f04u;
    env[110] = 0u;
    env[113] = 0u;
    env[106] = 0u;

    desc_base = scan_translate(0x1000u);
    header = scan_load16(desc_base + header_offset);
    uint8_t address_type = (uint8_t)((header >> 6) & 1u);
    info[8] = address_type;
    env[111] = address_type;

    data_address = scan_translate((uint16_t)(data_offset + info[3]));
    return (uint32_t)(uintptr_t)
        scan_memcpy(saved_addr, (const void *)(uintptr_t)data_address, sizeof(addr));
}
