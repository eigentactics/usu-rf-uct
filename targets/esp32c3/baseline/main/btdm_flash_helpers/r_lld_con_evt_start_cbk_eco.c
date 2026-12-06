/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these four names to the corresponding locations in the pinned
 * lld_con.o. The relocation targets are object-local, so the replacement
 * link must expose aliases for them. In particular, the two table aliases
 * must refer to the live tables, not to copies.
 */
extern volatile uint8_t lld_con_eco_anchor1[] __asm__("w59_lld_con_LANCHOR1");  /* .LANCHOR1 */
extern volatile uint8_t lld_con_eco_anchor2[] __asm__("w59_lld_con_LANCHOR2");  /* .LANCHOR2 */
extern const char lld_con_eco_anchor4[] __asm__("w59_lld_con_LANCHOR4");        /* .LANCHOR4 */
extern const char lld_con_eco_assert_file[] __asm__("w59_lld_con_LC0");     /* .LC0 */

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x4(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern int ets_printf(const char *, ...);
extern volatile int32_t g_bt_plf_log_level;
extern void r_lld_con_llcp_ind_info_clear(uint32_t link);
extern void r_lld_con_evt_start_cbk(void *context);
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern void r_lld_cca_con_evt_start_handle(void *context);
extern uint32_t ble_con_evt_status_update(uint32_t link, uint32_t status);

typedef uint16_t eco_u16 __attribute__((__may_alias__));
typedef uint32_t eco_u32 __attribute__((__may_alias__));

static inline uint32_t read8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static inline uint32_t read16(uintptr_t addr)
{
    return *(volatile const eco_u16 *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile const eco_u32 *)addr;
}

static inline void write8(uintptr_t addr, uint32_t value)
{
    *(volatile uint8_t *)addr = (uint8_t)value;
}

static inline void write16(uintptr_t addr, uint32_t value)
{
    *(volatile eco_u16 *)addr = (uint16_t)value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile eco_u32 *)addr = value;
}

static void toggle_emi_bit(uint32_t field, uint32_t mask)
{
    uint32_t first = read16(r_emi_get_mem_addr_by_offset(0x400u) + field);
    uint32_t second = read16(r_emi_get_mem_addr_by_offset(0x400u) + field);
    uintptr_t dest = r_emi_get_mem_addr_by_offset(0x400u) + field;

    write16(dest, (second & ~mask) | (~first & mask));
}

static void apply_start_flags(uintptr_t ctx)
{
    uint32_t link = read8(ctx + 142u);
    uintptr_t flags_addr = (uintptr_t)lld_con_eco_anchor2 + 4u * link + 2u;
    uint32_t field = 90u * link + 24u;

    if ((read8(flags_addr) & 0x80u) == 0u) {
        uint32_t slot;
        uint32_t subslot;
        uintptr_t dest;

        toggle_emi_bit(field, 0x2000u);
        slot = read8(ctx + 142u);
        subslot = read8(ctx + 144u);
        dest = r_emi_get_mem_addr_by_offset(0x400u) + field + 4u;
        write16(dest, 0x1400u + 14u * (uint8_t)(9u * slot + subslot));
    }

    if ((read8(flags_addr) & 0x40u) == 0u)
        toggle_emi_bit(field, 0x1000u);

    if ((read16(ctx + 132u) & 0x0800u) != 0u) {
        uint32_t word = read16(r_emi_get_mem_addr_by_offset(0x400u) + field);
        uintptr_t dest = r_emi_get_mem_addr_by_offset(0x400u) + field;

        write16(dest, word & ~0x4000u);
    } else if ((read8(flags_addr) & 0x80u) == 0u) {
        uint32_t word = read16(r_emi_get_mem_addr_by_offset(0x400u) + field);
        uintptr_t dest = r_emi_get_mem_addr_by_offset(0x400u) + field;

        write16(dest, word | 0x4000u);
    }

    {
        uint32_t flags = read8(flags_addr);
        uint32_t context_flags = read16(ctx + 132u);
        uint32_t current_link = read8(ctx + 142u);

        r_ble_log_internal_x4(0x40c30103u, flags >> 7,
                              (flags >> 6) & 1u,
                              (context_flags >> 11) & 1u,
                              (flags << 8) | current_link);
    }

    write16(ctx + 132u, read16(ctx + 132u) & 0x77ffu);
}

static void update_pending_indication(uintptr_t ctx)
{
    uint32_t link = read8(ctx + 142u);
    uintptr_t entry = (uintptr_t)lld_con_eco_anchor1 + 2u * (link + 24u);
    uint32_t kind = read8(entry + 13u);
    uint32_t event;
    uint32_t delta;
    uint32_t slot;
    uint32_t field;
    uint32_t payload;
    uint32_t header;
    uint32_t displacement;
    uint32_t opcode;

    if (kind == 0u || read8(ctx + 70u) != kind)
        return;

    event = read16(ctx + 126u);
    event = (uint16_t)(event + read16(ctx + 124u));
    delta = (uint16_t)(event - read16(ctx + 68u) + 1u);
    slot = read8(entry + 12u);
    if (delta > 0x7ffeu)
        return;

    field = 14u * slot;
    if ((read16(r_emi_get_mem_addr_by_offset(0x1400u) + field) & 0x8000u)
        != 0u)
        return;

    payload = read16(r_emi_get_mem_addr_by_offset(0x1400u) + field + 4u);
    header = read16(r_emi_get_mem_addr_by_offset(0x1400u) + field + 2u) & 3u;

    switch (read8(entry + 13u)) {
    case 1u:
        displacement = 10u;
        opcode = 0u;
        break;
    case 2u:
        displacement = 6u;
        opcode = 1u;
        break;
    case 3u:
        displacement = 3u;
        opcode = 24u;
        break;
    default:
        r_assert_param(read8(ctx + 142u), 0u, lld_con_eco_assert_file, 1606u);
        displacement = 0u;
        opcode = 0u;
        break;
    }

    if (payload != 0u && header == 3u &&
        read8(r_emi_get_mem_addr_by_offset(payload)) == opcode) {
        uint32_t instant = (uint16_t)(read16(ctx + 114u) + 9u + event);
        uintptr_t dest =
            r_emi_get_mem_addr_by_offset((uint16_t)(payload + displacement));

        write8(dest, instant);
        write8(dest + 1u, instant >> 8);
        link = read8(ctx + 142u);
        write16(ctx + 68u, instant);
        r_ble_log_internal_x2(0x40a30105u, (instant << 16) | event,
                              (opcode << 16) | (slot << 8) | link);
        return;
    }

    if (g_bt_plf_log_level > 0) {
        uint32_t observed_opcode = read8(r_emi_get_mem_addr_by_offset(payload));
        uintptr_t src =
            r_emi_get_mem_addr_by_offset((uint16_t)(payload + displacement));
        uint32_t hi = read8(src + 1u);
        uint32_t lo = read8(src);
        uint32_t instant = read16(ctx + 68u);

        kind = read8(ctx + 70u);
        ets_printf(lld_con_eco_anchor4, event, observed_opcode,
                   (hi << 8) | lo, kind, instant);
    }

    link = read8(ctx + 142u);
    r_lld_con_llcp_ind_info_clear(link);
    kind = read8(ctx + 70u);
    {
        uint32_t instant = read16(ctx + 68u);

        r_ble_log_internal_x2(0x80a30106u, (instant << 16) | event,
                              (kind << 24) | (opcode << 16) |
                              (header << 8) | link);
    }
}

static void update_link_register(uintptr_t ctx)
{
    uint32_t kind = read8(ctx + 70u);
    uint32_t instant;
    uint32_t event;
    uint32_t mode;
    uint32_t link;
    uint32_t word;
    uintptr_t reg;

    if (kind == 0u)
        return;

    instant = read16(ctx + 68u);
    event = read16(ctx + 124u);
    if ((uint16_t)(event - instant) > 0x7ffeu || kind != 3u)
        return;

    mode = read8(ctx + 53u);
    link = read8(ctx + 142u);
    mode = (uint8_t)(mode - 2u) <= 1u;

    if (link > 11u)
        r_assert_err(0u, lld_con_eco_assert_file, 0x29bbu);

    reg = (uintptr_t)0x6003132cu + 4u * link;
    word = read32(reg);
    write32(reg, (word & ~0xfu) | (mode ? 0xeu : 0u));

    if (link > 11u)
        r_assert_err(0u, lld_con_eco_assert_file, 0x295au);

    word = read32(reg);
    write32(reg, (word & ~0x20000000u) | (mode ? 0x20000000u : 0u));
}

uint32_t r_lld_con_evt_start_cbk_eco(void *context)
{
    uintptr_t ctx = (uintptr_t)context;

    if (context != 0) {
        uint32_t link;
        uint32_t log_word;
        uint32_t packed;
        uintptr_t emi;

        if ((read16(ctx + 132u) & 0x8000u) != 0u)
            apply_start_flags(ctx);

        link = read8(ctx + 142u);
        log_word = read32(ctx + 4u);
        emi = r_emi_get_mem_addr_by_offset(0x400u);
        packed = read32(ctx + 8u) << 16;
        packed |= read16(emi + 90u * link) & 31u;
        r_ble_log_internal_x3(0x40430104u, log_word, packed, link);

        update_pending_indication(ctx);
        update_link_register(ctx);
    }

    r_lld_con_evt_start_cbk(context);
    if (read8(r_sdk_config_get_opts_ext() + 25u) == 2u)
        r_lld_cca_con_evt_start_handle(context);

    return ble_con_evt_status_update(read8(ctx + 142u), 1u);
}
