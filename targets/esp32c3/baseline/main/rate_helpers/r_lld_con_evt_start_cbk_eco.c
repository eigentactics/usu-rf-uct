/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t lld_con_fake_rx[];
extern uint8_t g_bt_plf_log_level[];

extern uint32_t r_lld_con_evt_start_cbk(uint32_t);
extern uint32_t ble_con_evt_status_update(uint32_t, uint32_t);
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))
#define U16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define U32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))

typedef uint32_t (*call_u32)(uint32_t);
typedef void (*call_void)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*warn_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint32_t em_address(uint32_t offset)
{
    return ((call_u32)r_plf_funcs_p[188 / 4])(offset);
}

static uint32_t toggle_control_bit(uint32_t control_offset, uint16_t mask)
{
    uint32_t base = em_address(0x400);
    uint16_t first = U16(base + control_offset);
    base = em_address(0x400);
    uint16_t second = U16(base + control_offset);
    uint16_t value = (uint16_t)((second & ~mask) | ((first ^ mask) & mask));
    base = em_address(0x400);
    U16(base + control_offset) = value;
    return base;
}

uint32_t r_lld_con_evt_start_cbk_eco(uint32_t event)
{
    uint32_t a0 = event;

    if (event == 0)
        goto start_event;

    if (U16(event + 132) & 0x8000u) {
        uint32_t link = U8(event + 142);
        uintptr_t fake_flags = (uintptr_t)lld_con_fake_rx + 4u * link + 2u;
        uint32_t control_offset = 90u * link + 24u;

        if (!(U8(fake_flags) & 0x80u)) {
            a0 = toggle_control_bit(control_offset, 0x2000u);

            uint32_t tx_link = U8(event + 142);
            uint32_t tx_slot = U8(event + 144);
            uint32_t index = (uint8_t)(9u * tx_link + tx_slot);
            uint16_t descriptor = (uint16_t)(0x1400u + 14u * index);
            a0 = em_address(0x400);
            U16(a0 + control_offset + 4u) = descriptor;
        }

        if (!(U8(fake_flags) & 0x40u))
            a0 = toggle_control_bit(control_offset, 0x1000u);

        if (U16(event + 132) & 0x0800u) {
            a0 = em_address(0x400);
            uint16_t value = U16(a0 + control_offset);
            a0 = em_address(0x400);
            U16(a0 + control_offset) = (uint16_t)(value & 0xbfffu);
        } else if (!(U8(fake_flags) & 0x80u)) {
            a0 = em_address(0x400);
            uint16_t value = U16(a0 + control_offset);
            a0 = em_address(0x400);
            U16(a0 + control_offset) = (uint16_t)(value | 0x4000u);
        }

        uint16_t flags = U16(event + 132);
        U16(event + 132) = (uint16_t)(flags & 0x77ffu);
    }

    {
        uint32_t info = ((call_u32)r_ip_funcs_p[2332 / 4])(a0);
        uint32_t entry = info + 2u * U8(event + 142);
        uint32_t kind = U8(entry + 61u);

        if (kind == 0 || U8(event + 70) != kind)
            goto check_instant;

        uint16_t pending_count = U16(event + 126);
        uint16_t event_count = (uint16_t)(U16(event + 124) + pending_count);
        uint16_t distance = (uint16_t)(event_count - U16(event + 68) + 1u);
        uint32_t index = U8(entry + 60u);
        if (distance > 0x7ffeu)
            goto check_instant;

        uint32_t base = em_address(0x1400);
        uint32_t descriptor_offset = 14u * index;
        if (U16(base + descriptor_offset) & 0x8000u)
            goto check_instant;

        base = em_address(0x1400);
        uint16_t payload = U16(base + descriptor_offset + 4u);
        base = em_address(0x1400);
        uint16_t header = U16(base + descriptor_offset + 2u);

        uint32_t field_offset;
        uint32_t opcode;
        switch (U8(entry + 61u)) {
        case 1:
            field_offset = 10;
            opcode = 0;
            break;
        case 2:
            field_offset = 6;
            opcode = 1;
            break;
        case 3:
            field_offset = 3;
            opcode = 24;
            break;
        default:
            ((warn_fn)r_plf_funcs_p[12 / 4])(U8(event + 142), 0, "lld_con.c", 1606);
            field_offset = 0;
            opcode = 0;
            break;
        }

        uint16_t field = (uint16_t)(payload + field_offset);
        if (payload != 0 && (header & 3u) == 3u &&
            U8(em_address(payload)) == opcode) {
            uint16_t instant = (uint16_t)(U16(event + 114) + 9u + event_count);
            uint32_t dst = em_address(field);
            U8(dst) = (uint8_t)instant;
            U8(dst + 1u) = (uint8_t)(instant >> 8);
            U16(event + 68) = instant;
        } else {
            if ((int32_t)U32(g_bt_plf_log_level) > 0) {
                uint32_t src = em_address(payload);
                unsigned actual_opcode = U8(src);
                src = em_address(field);
                unsigned high = U8(src + 1u);
                unsigned low = U8(src);
                unsigned instant = U16(event + 68);
                unsigned pending_kind = U8(event + 70);
                ets_printf("llcp check: %u %u %u %u %u\n", (unsigned)event_count, actual_opcode,
                           (high << 8) | low, pending_kind, instant);
            }
            ((call_void)r_ip_funcs_p[2004 / 4])(U8(event + 142));
        }
    }

check_instant:
    {
        uint32_t kind = U8(event + 70);
        if (kind != 0) {
            uint16_t instant = U16(event + 68);
            uint16_t distance = (uint16_t)(U16(event + 124) - instant);
            if (distance <= 0x7ffeu && kind == 3) {
                uint8_t mode = U8(event + 53);
                uint32_t link = U8(event + 142);
                uint32_t enabled = (uint8_t)(mode - 2u) <= 1u;

                if (link > 11u)
                    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_con.c", 0x29bb);

                uint32_t reg = 0x6003132cu + 4u * link;
                uint32_t value = U32(reg);
                U32(reg) = (value & 0xfffffff0u) | (enabled ? 14u : 0u);

                if (link > 11u)
                    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_con.c", 0x295a);

                value = U32(reg);
                U32(reg) = (value & 0xdfffffffu) | (enabled << 29);
            }
        }
    }

start_event:
    a0 = r_lld_con_evt_start_cbk(event);
    a0 = ((call_u32)r_plf_funcs_p[240 / 4])(a0);
    if (U8(a0 + 25u) == 2u)
        ((call_void)r_ip_funcs_p[2524 / 4])(event);

    return ble_con_evt_status_update(U8(event + 142), 1);
}
