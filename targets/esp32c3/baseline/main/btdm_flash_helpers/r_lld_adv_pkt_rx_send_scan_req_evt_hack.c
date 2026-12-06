/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the assertion string only as .LC0. Expose
 * that literal from lld_adv.o under a link-visible name if it is local,
 * and set LLD_ADV_ASSERT_LITERAL_ASM to that name.
 */
#ifndef LLD_ADV_ASSERT_LITERAL_ASM
#define LLD_ADV_ASSERT_LITERAL_ASM "w59_lld_adv_LC0"
#endif
extern const char lld_adv_assert_literal[] __asm__(LLD_ADV_ASSERT_LITERAL_ASM);

extern uint8_t *p_lld_env;
extern uint8_t *lld_adv_env[];

extern uint8_t *r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                   const uint8_t *data);
extern uint8_t *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                               uint16_t length);

/* Capture the value left in a0 by either exit path. */
extern uintptr_t r_assert_err(uint32_t arg, const char *file, uint32_t line);
extern uintptr_t r_ke_msg_send(void *message);

/* Keep the explicit memcpy calls rather than expanding them as builtins. */
extern void *lld_adv_memcpy(void *dst, const void *src, size_t length)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint16_t read_halfword(const void *address)
{
    return *(const volatile alias_u16 *)address;
}

uintptr_t r_lld_adv_pkt_rx_send_scan_req_evt_hack(uint32_t activity)
{
    union {
        uint8_t bytes[12];
        struct {
            uint32_t first;
            uint16_t last;
        } prefix;
    } packet;
    union {
        uint8_t bytes[6];
        struct {
            uint32_t first;
            uint16_t last;
        } parts;
    } address;

    uint32_t rx_index = p_lld_env[216];
    uint32_t rx_offset = rx_index * 20u;
    uint8_t *base = r_emi_get_mem_addr_by_offset(0x1000);
    uint16_t header = read_halfword(base + rx_offset + 4u);

    r_ble_log_internal_x1(0x20a000e7u, (rx_index << 8) | activity);

    if ((header & 0x0fu) != 3u || lld_adv_env[activity][138] == 0)
        return r_assert_err(0, lld_adv_assert_literal, 0x8db);

    base = r_emi_get_mem_addr_by_offset(0x1000);
    uint16_t payload_offset = read_halfword(base + rx_offset + 18u);
    const uint8_t *payload = r_emi_get_mem_addr_by_offset(payload_offset);
    lld_adv_memcpy(packet.bytes, payload, 12);
    r_ble_log_internal_hex(0x20a000e8u, 12, packet.bytes);

    base = r_emi_get_mem_addr_by_offset(0x1000);
    uint16_t entry_offset = read_halfword(base + rx_offset + 14u);
    uint8_t address_type;

    if (entry_offset != 0) {
        const uint8_t *resolved =
            r_emi_get_mem_addr_by_offset((uint16_t)(entry_offset + 24u));
        lld_adv_memcpy(address.bytes, resolved, 6);

        base = r_emi_get_mem_addr_by_offset(0x0c60);
        uint8_t index = (uint8_t)(((uint32_t)entry_offset - 0x0c60u) / 52u);
        uint16_t entry_flags = read_halfword(base + (uint32_t)index * 52u);

        base = r_emi_get_mem_addr_by_offset(0x1000);
        header = read_halfword(base + rx_offset + 4u);
        address_type = (uint8_t)(entry_flags & 1u);
        if ((header & 0x80u) != 0 && (packet.bytes[5] & 0xc0u) == 0x40u)
            address_type |= 2u;
    } else {
        base = r_emi_get_mem_addr_by_offset(0x1000);
        uint32_t first = packet.prefix.first;
        header = read_halfword(base + rx_offset + 4u);
        address.parts.first = first;
        address.parts.last = packet.prefix.last;
        address_type = (uint8_t)((header >> 6) & 1u);
    }

    uint8_t *message = r_ke_msg_alloc(0x0202, 0, 0x00ff, 8);
    message[0] = (uint8_t)activity;
    message[1] = address_type;
    lld_adv_memcpy(message + 2, address.bytes, 6);
    return r_ke_msg_send(message);
}
