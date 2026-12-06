/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char lld_con_env[];
extern unsigned char sdk_cfg_priv_opts[];
extern int32_t g_bt_plf_log_level;

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_con_tx_prog_new_packet_coex(void *env);
extern void r_lld_con_llcp_ind_info_clear(uint32_t link_id);
extern int ets_printf(const char *format, ...);

/* Capture the value left in a0, even if the SDK declares the logger void. */
extern uint32_t r_ble_log_internal_x2(uint32_t event, uint32_t arg1,
                                     uint32_t arg2);

/*
 * Resolve these aliases to the original lld_con.o anchor addresses when
 * linking. .LANCHOR1 must refer to the live writable controller state.
 * The disassembly does not contain the format string at .LANCHOR3.
 */
extern unsigned char tx_ind_state[] __asm__("w59_lld_con_LANCHOR1");
extern const char tx_diag_format[] __asm__("w59_lld_con_LANCHOR3");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t p)
{
    return *(volatile unsigned char *)p;
}

static inline uint16_t load16(uintptr_t p)
{
    return *(volatile alias_u16 *)p;
}

static inline uint32_t load32(uintptr_t p)
{
    return *(volatile alias_u32 *)p;
}

static inline void store8(uintptr_t p, uint8_t v)
{
    *(volatile unsigned char *)p = v;
}

static inline void store16(uintptr_t p, uint16_t v)
{
    *(volatile alias_u16 *)p = v;
}

static inline void store32(uintptr_t p, uint32_t v)
{
    *(volatile alias_u32 *)p = v;
}

static inline unsigned data_ready(uintptr_t env, uintptr_t data,
                                  uint16_t flags)
{
    if (!(flags & 0x10u) || !data)
        return 0;
    if (load16(env + 130))
        return 1;
    return load32(data) != 0;
}

uint32_t r_lld_con_tx_prog_new_packet_hack(uint32_t link_id, uint32_t opcode)
{
    const uint32_t link_stride = link_id << 2;
    const uintptr_t env = load32((uintptr_t)lld_con_env + link_stride);
    uintptr_t control = load32(env + 36);
    uint16_t flags = load16(env + 132);
    uintptr_t data = load32(env + 48);
    unsigned ready = data_ready(env, data, flags);
    uint8_t programmed = load8(env + 146);
    uint32_t result = link_id;

    const uint32_t link_times_nine = link_id * 9u;
    const uint32_t mismatch_log = (opcode << 16) | link_id;
    const uint32_t update_log = (opcode << 8) | link_id;
    const uint32_t packet_log = (link_id << 16) | (opcode << 24);
    const uintptr_t ind = (uintptr_t)tx_ind_state;
    const uintptr_t instant_ind = ind + ((link_id + 24u) << 1);

    while (programmed <= 1u) {
        uint16_t length, payload;
        unsigned kind;

        if (!control && !ready)
            break;

        if (control &&
            !(opcode == 2u && ready && programmed != 1u &&
              load8((uintptr_t)sdk_cfg_priv_opts + 66))) {
            length = load8(control + 6);
            payload = load16(control + 4);
            kind = 3;
            control = 0;
            store32(env + 36, 0);
        } else {
            if (!load16(env + 130)) {
                const uintptr_t next = load32(data);
                if (next) {
                    const uint16_t next_meta = load16(next + 6);
                    store32(env + 48, next);
                    data = next;
                    store16(env + 130, next_meta & 0x03ffu);
                }
            }

            const uint16_t meta = load16(data + 6);
            const uint16_t remaining = load16(env + 130);
            payload = load16(data + 4);
            payload = (uint16_t)(payload - remaining + (meta & 0x03ffu));
            kind = ((meta >> 12) & 3u) == 1u ? 1u : 2u;
            const uint8_t limit = load8(env + 140);
            length = remaining < limit ? remaining : limit;

            store16(data + 6, (uint16_t)((meta & 0xcfffu) | 0x1000u));
            store16(env + 130, (uint16_t)(remaining - length));
        }

        const uint8_t ring_base = (uint8_t)(load8(env + 142) * 9u);
        const uint8_t producer = load8(env + 145);
        flags = load16(env + 132);
        const uint8_t index = (uint8_t)(ring_base + producer);
        ready = data_ready(env, data, flags);

        if (flags & 0x0040u)
            length = (uint16_t)(length + 4u);

        const unsigned more = (flags & 0x2000u)
                            ? 0u : (ready ? 1u : (flags & 1u));
        const uint16_t header =
            (uint16_t)(((uint32_t)(uint8_t)length << 8) | (more << 4) | kind);
        const uint32_t desc = (uint32_t)index * 14u;

        uintptr_t base = r_emi_get_mem_addr_by_offset(0x1400u);
        store16(base + desc + 2u, header);
        base = r_emi_get_mem_addr_by_offset(0x1400u);
        store16(base + desc + 4u, payload);

        if (!(load16(env + 132) & 0x2000u)) {
            base = r_emi_get_mem_addr_by_offset(0x1400u);
            const uint8_t other_index =
                (uint8_t)(ring_base + ((producer + 1u) & 1u));
            const uint32_t other_desc = (uint32_t)other_index * 14u;
            if (!(load16(base + other_desc) & 0x8000u)) {
                base = r_emi_get_mem_addr_by_offset(0x1400u);
                const uint16_t other_header = load16(base + other_desc + 2u);
                base = r_emi_get_mem_addr_by_offset(0x1400u);
                store16(base + other_desc + 2u, other_header | 0x0010u);
            }
        }

        if (kind == 3u) {
            if (opcode == 2u) {
                const uintptr_t entry = ind + link_stride;
                const uint8_t start = load8(env + 144);
                store8(entry, 1);
                store8(entry + 1, index);
                if (index == link_times_nine + start)
                    store8(entry + 2, 1);
            } else if (opcode == 0u || opcode == 1u || opcode == 24u) {
                const unsigned tag =
                    opcode == 0u ? 1u : (opcode == 1u ? 2u : 3u);
                const unsigned delta =
                    opcode == 0u ? 10u : (opcode == 1u ? 6u : 3u);
                const uint16_t instant_offset = (uint16_t)(payload + delta);

                store8(instant_ind + 13, (uint8_t)tag);
                store8(instant_ind + 12, index);

                base = r_emi_get_mem_addr_by_offset(instant_offset);
                const uint32_t hi = load8(base + 1);
                const uint32_t lo = load8(base);
                const uint16_t expected = load16(env + 68);
                const uint32_t wire_instant = (hi << 8) | lo;

                unsigned matches = 0;
                if (expected == wire_instant) {
                    base = r_emi_get_mem_addr_by_offset(payload);
                    matches = load8(base) == opcode;
                }

                if (matches) {
                    const uint32_t t126 = load16(env + 126);
                    const uint32_t t124 = load16(env + 124);
                    const uint32_t t114 = load16(env + 114);
                    const uint16_t updated = (uint16_t)(t124 + t126 + 9u + t114);

                    if ((uint16_t)(updated + 1u - expected) <= 0x7ffeu) {
                        base = r_emi_get_mem_addr_by_offset(instant_offset);
                        store8(base, (uint8_t)updated);
                        store8(base + 1, (uint8_t)(updated >> 8));
                        store16(env + 68, updated);
                        r_ble_log_internal_x2(
                            0x40a300fdu, ((uint32_t)updated << 16) | expected,
                            update_log);
                    }
                } else {
                    if (*(volatile int32_t *)&g_bt_plf_log_level > 0) {
                        const uint32_t t126 = load16(env + 126);
                        const uint32_t t124 = load16(env + 124);
                        base = r_emi_get_mem_addr_by_offset(payload);
                        const uint32_t actual_opcode = load8(base);
                        const uint32_t current = load16(env + 68);
                        const uint32_t state = load8(env + 70);
                        ets_printf(tx_diag_format, t124 + t126, actual_opcode,
                                   wire_instant, state, current);
                    }

                    const uint32_t current = load16(env + 68);
                    const uint32_t state = load8(env + 70);
                    base = r_emi_get_mem_addr_by_offset(payload);
                    const uint32_t actual_opcode = load8(base);
                    r_ble_log_internal_x2(
                        0x80a300feu, (current << 16) | wire_instant,
                        (actual_opcode << 24) | (state << 8) | mismatch_log);
                    r_lld_con_llcp_ind_info_clear(link_id);
                }
            }
        }

        base = r_emi_get_mem_addr_by_offset(0x1400u);
        const uint16_t status = load16(base + desc);
        base = r_emi_get_mem_addr_by_offset(0x1400u);
        store16(base + desc, status & 0x7fffu);

        const uint8_t current_producer = load8(env + 145);
        programmed = (uint8_t)(programmed + 1u);
        store8(env + 145, (uint8_t)((current_producer + 1u) & 1u));
        r_lld_con_tx_prog_new_packet_coex((void *)env);
        const uint8_t current_count = load8(env + 146);
        store8(env + 146, (uint8_t)(current_count + 1u));

        base = r_emi_get_mem_addr_by_offset(0x1400u);
        const uint32_t actual_header = load16(base + desc + 2u);
        result = r_ble_log_internal_x2(0x40e300ffu,
                                         packet_log | actual_header, index);
    }

    return result;
}
