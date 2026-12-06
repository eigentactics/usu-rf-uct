/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_lld_env;
extern uint8_t lld_adv_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint8_t *(*map_fn)(uint32_t);
typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t *map_address(uint32_t address)
{
    return ((map_fn)r_plf_funcs_p[47])(address);
}

static inline uint16_t read_halfword(const void *address)
{
    return *(const volatile alias_u16 *)address;
}

uint32_t r_lld_adv_pkt_rx_send_scan_req_evt_hack(void *arg)
{
    const uint32_t activity = (uint32_t)(uintptr_t)arg;
    const uint32_t rx_offset =
        20u * ((const uint8_t *)p_lld_env)[216];
    const uint32_t header_offset = rx_offset + 4u;
    const uint8_t *base = map_address(0x1000u);

    if ((read_halfword(base + header_offset) & 15u) == 3u) {
        const uintptr_t slot =
            (uintptr_t)lld_adv_env + (uint32_t)(activity << 2);
        const uintptr_t env = *(const alias_u32 *)slot;

        if (((const uint8_t *)env)[138] != 0u) {
            _Alignas(4) uint8_t packet_addresses[12];
            _Alignas(4) uint8_t scanner_address[6];
            void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
            uint8_t address_type;
            uint8_t address_last;

            base = map_address(0x1000u);
            const uint16_t packet_address = read_halfword(base + rx_offset + 18u);
            const uint8_t *packet = map_address(packet_address);
            copy_bytes(packet_addresses, packet, sizeof packet_addresses);
            const uint8_t packet_last = ((const volatile uint8_t *)packet)[5];

            base = map_address(0x1000u);
            const uint16_t list_address = read_halfword(base + rx_offset + 14u);

            if (list_address != 0u) {
                const uint8_t *resolved =
                    map_address((uint16_t)(list_address + 24u));
                copy_bytes(scanner_address, resolved, sizeof scanner_address);
                address_last = ((const volatile uint8_t *)resolved)[5];

                const uint8_t *list = map_address(0x0c60u);
                const uint8_t index =
                    (uint8_t)(((uint32_t)list_address - 0x0c60u) / 52u);
                const uint16_t entry = read_halfword(list + 52u * index);

                base = map_address(0x1000u);
                const uint16_t header = read_halfword(base + header_offset);
                address_type = (uint8_t)(entry & 1u);
                if ((header & 0x80u) != 0u && (packet_last & 0xc0u) == 0x40u)
                    address_type |= 2u;
            } else {
                base = map_address(0x1000u);
                const uint16_t header = read_halfword(base + header_offset);
                address_type = (uint8_t)((header >> 6) & 1u);
                address_last = packet_last;
                for (size_t i = 0; i < sizeof scanner_address; ++i)
                    scanner_address[i] = packet_addresses[i];
            }

            uint8_t *message =
                ((alloc_fn)r_modules_funcs_p[50])(514u, 0u, 255u, 8u);
            message[0] = (uint8_t)activity;
            message[1] = address_type;
            scanner_address[5] = address_last;
            copy_bytes(message + 2, scanner_address, sizeof scanner_address);
            return ((send_fn)r_modules_funcs_p[56])(message);
        }
    }

    return ((report_fn)r_plf_funcs_p[2])(0u, "lld_adv.c", 0x8dbu);
}
