/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern volatile uintptr_t lld_scan_env;
extern volatile uintptr_t p_lld_env;
extern unsigned char rwip_rf[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uintptr_t r_ke_msg_alloc(uint32_t id, uint32_t dest,
                                uint32_t src, uint32_t size);
extern void r_lld_ext_scan_dynamic_pti_process_eco(uintptr_t env,
                                                   uint32_t mode);

/* Capture the raw a0 result on paths that return directly after these calls. */
extern uintptr_t log_x1_a0(uint32_t code, uint32_t value)
    __asm__("r_ble_log_internal_x1");
extern uintptr_t log_x2_a0(uint32_t code, uint32_t value, uint32_t flags)
    __asm__("r_ble_log_internal_x2");
extern uintptr_t msg_send_a0(uintptr_t msg) __asm__("r_ke_msg_send");

/* Retain the external memcpy calls even for constant lengths. */
extern void *copy_bytes(void *dst, const void *src, size_t size)
    __asm__("memcpy");

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

uintptr_t r_lld_scan_process_pkt_rx_adv_rep_hack(
    uint32_t scan_index, uint32_t report_tag, uint32_t rx_index,
    const void *packet_info)
{
    const uintptr_t info = (uintptr_t)packet_info;
    const uintptr_t env = load32(lld_scan_env + (scan_index << 2));
    uintptr_t a0_result = r_emi_get_mem_addr_by_offset(0x1000);
    const uint32_t rx_offset = rx_index * 20u;
    const uint8_t initial_state = load8(env + 110);
    const uint16_t data_offset = load16(a0_result + rx_offset + 18);
    const uint32_t header_offset = rx_offset + 2;
    uint16_t header;

    if (initial_state == 255)
        goto reset;

    a0_result = r_emi_get_mem_addr_by_offset(0x1000) + header_offset;
    header = load16(a0_result);

    if ((header & 0x10u) != 0 && (load8(env + 109) & 4u) == 0) {
        uint16_t status;
        uint8_t flags;

        a0_result = r_emi_get_mem_addr_by_offset(0x1000);
        status = load16(a0_result + rx_offset + 16);
        flags = load8(env + 109);
        if ((status & 0x300u) != 0 || (flags & 0x10u) != 0) {
            store8(env + 110, 255);
            a0_result = log_x2_a0(0x40a1013fu,
                                  ((uint32_t)status << 16) | header, flags);
            goto check_state;
        }
    }

    if (load8(env + 109) == 21 || (load16(info + 6) & 0x200u) != 0) {
        const uint16_t address_offset =
            (uint16_t)(data_offset + load8(info + 2));
        uintptr_t address = r_emi_get_mem_addr_by_offset(address_offset);

        copy_bytes((void *)(env + 98), (const void *)address, 6);

        a0_result = r_emi_get_mem_addr_by_offset(0x1000) + header_offset;
        store8(env + 89, (load16(a0_result) >> 6) & 1u);

        a0_result = r_emi_get_mem_addr_by_offset(0x1000) + header_offset;
        if ((load16(a0_result) & 0x40u) == 0) {
            const uint8_t filter = load8(env + 112);
            if (filter == 0 || (load8(env + 103) & 0xc0u) == 0xc0u) {
                const uint32_t flags = load8(env + 109);
                store8(env + 110, 255);
                a0_result = log_x1_a0(0x40a10140u,
                                      ((uint32_t)filter << 24) |
                                      (flags << 16) | header);
                goto check_state;
            }
        }
    }

    if (load8(info + 8) != 255) {
        uint16_t value;

        store8(env + 88, (header >> 7) & 1u);
        a0_result = r_emi_get_mem_addr_by_offset(0x1000);
        value = load16(a0_result + rx_offset + 14);
        store8(env + 107, (header & 0x10u) != 0);
        store16(env + 90, value);
    }

    if (load8(env + 61) != 1) {
        typedef int8_t (*rssi_convert_fn)(uint8_t);
        const uintptr_t msg = r_ke_msg_alloc(513, 0, 255, 44);
        const rssi_convert_fn convert =
            (rssi_convert_fn)(uintptr_t)load32((uintptr_t)rwip_rf + 32);
        const uintptr_t rx_base = r_emi_get_mem_addr_by_offset(0x1000);
        const uint8_t raw_rssi = (uint8_t)load16(rx_base + rx_offset + 6);
        uint8_t state;
        uint8_t data_length;

        store8(env + 116, (uint8_t)convert(raw_rssi));
        copy_bytes((void *)msg, (const void *)(env + 88), 44);

        state = load8(env + 110);
        if (state == 2)
            r_lld_ext_scan_dynamic_pti_process_eco(env, 2);
        else if (state == 0)
            r_lld_ext_scan_dynamic_pti_process_eco(env, 3);

        data_length = load8(info + 5);
        store8(msg + 32, data_length);
        if (data_length != 0) {
            uintptr_t data_address;
            uint8_t current_rx;
            uintptr_t base;

            store16(msg + 34, data_offset);
            data_address = r_emi_get_mem_addr_by_offset(data_offset);
            store32(msg + 36, (uint32_t)data_address);
            store8(msg + 40, load8(info + 4));

            current_rx = load8(p_lld_env + 216);
            base = r_emi_get_mem_addr_by_offset(0x1000);
            store16(base + (uint32_t)current_rx * 20u + 18, 0);
        }

        store8(msg + 20, load8(lld_scan_env + 13));
        a0_result = msg_send_a0(msg);
    }

check_state:
    if (load8(env + 110) != 255)
        goto finish;

reset:
    store16(env + 54, 1651);
    store8(env + 61, 0);
    store8(env + 62, 0);

finish:
    store8(env + 63, (uint8_t)report_tag);
    return a0_result;
}
