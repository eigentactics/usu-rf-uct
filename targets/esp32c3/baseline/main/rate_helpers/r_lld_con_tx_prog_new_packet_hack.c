/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t g_bt_plf_log_level[];
extern void *sdk_cfg_priv_opts;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*slot_fn)(uint32_t);

static inline uint8_t load8(uint32_t addr)
{
    return *(volatile uint8_t *)(uintptr_t)addr;
}

static inline uint16_t load16(uint32_t addr)
{
    return *(volatile alias_u16 *)(uintptr_t)addr;
}

static inline uint32_t load32(uint32_t addr)
{
    return *(volatile alias_u32 *)(uintptr_t)addr;
}

static inline void store8(uint32_t addr, uint8_t value)
{
    *(volatile uint8_t *)(uintptr_t)addr = value;
}

static inline void store16(uint32_t addr, uint16_t value)
{
    *(volatile alias_u16 *)(uintptr_t)addr = value;
}

static inline void store32(uint32_t addr, uint32_t value)
{
    *(volatile alias_u32 *)(uintptr_t)addr = value;
}

static inline uint32_t map_addr(uint32_t addr)
{
    void **table = r_plf_funcs_p;
    return ((slot_fn)((void *volatile *)table)[188 / 4])(addr);
}

static inline uint32_t ip_call(unsigned offset, uint32_t arg)
{
    void **table = r_ip_funcs_p;
    return ((slot_fn)((void *volatile *)table)[offset / 4])(arg);
}

static inline unsigned data_ready(uint32_t env, uint32_t data, uint16_t flags)
{
    if (!(flags & 0x10u) || data == 0)
        return 0;
    return load16(env + 130u) != 0 || load32(data) != 0;
}

uint32_t r_lld_con_tx_prog_new_packet_hack(uint32_t link, uint32_t opcode,
                                        uint32_t arg2, uint32_t arg3,
                                        uint32_t arg4, uint32_t arg5,
                                        uint32_t arg6)
{
    (void)arg2;
    (void)arg3;
    (void)arg4;
    (void)arg5;
    (void)arg6;

    uint32_t result = link;
    uint32_t link4 = link * 4u;
    uint32_t link9 = link * 9u;
    uint32_t env = load32((uint32_t)(uintptr_t)lld_con_env + link4);
    uint16_t flags = load16(env + 132u);
    uint32_t control = load32(env + 36u);
    uint32_t data = load32(env + 48u);
    unsigned ready = data_ready(env, data, flags);
    uint8_t queued = load8(env + 146u);

    while (queued <= 1u) {
        uint16_t payload;
        uint16_t length;
        unsigned kind;

        if (control != 0 &&
            !(opcode == 2u && ready && queued == 0u &&
              load8((uint32_t)(uintptr_t)&sdk_cfg_priv_opts + 66u) != 0)) {
            length = load8(control + 6u);
            payload = load16(control + 4u);
            kind = 3u;
            store32(env + 36u, 0);
            control = 0;
        } else {
            if (control == 0 && !ready)
                break;

            if (load16(env + 130u) == 0) {
                uint32_t next = load32(data);
                if (next != 0) {
                    uint16_t next_info = load16(next + 6u);
                    store32(env + 48u, next);
                    data = next;
                    store16(env + 130u, next_info & 0x03ffu);
                }
            }

            uint16_t info = load16(data + 6u);
            uint16_t remaining = load16(env + 130u);
            payload = load16(data + 4u);
            payload = (uint16_t)(payload - remaining + (info & 0x03ffu));
            kind = ((info >> 12) & 3u) == 1u ? 1u : 2u;
            length = load8(env + 140u);
            if (length > remaining)
                length = remaining;
            store16(data + 6u, (info & 0xcfffu) | 0x1000u);
            store16(env + 130u, (uint16_t)(remaining - length));
        }

        uint8_t ring_base = (uint8_t)(load8(env + 142u) * 9u);
        flags = load16(env + 132u);
        uint8_t ring_slot = load8(env + 145u);
        uint8_t index = (uint8_t)(ring_base + ring_slot);

        ready = data_ready(env, data, flags);
        if (flags & 0x40u)
            length = (uint16_t)(length + 4u);

        unsigned more = (flags & 0x2000u) ? 0u : (ready | (flags & 1u));
        uint16_t header = (uint16_t)(((uint32_t)(uint8_t)length << 8) |
                                     (more << 4) | kind);
        uint32_t desc = (uint32_t)index * 14u;

        uint32_t mapped = map_addr(0x1400u);
        store16(mapped + desc + 2u, header);
        mapped = map_addr(0x1400u);
        store16(mapped + desc + 4u, payload);

        if (!(load16(env + 132u) & 0x2000u)) {
            mapped = map_addr(0x1400u);
            uint8_t other_index =
                (uint8_t)(ring_base + ((ring_slot + 1u) & 1u));
            uint32_t other_desc = (uint32_t)other_index * 14u;
            mapped += other_desc;
            if (!(load16(mapped) & 0x8000u)) {
                mapped = map_addr(0x1400u);
                uint16_t other_header = load16(mapped + other_desc + 2u);
                mapped = map_addr(0x1400u);
                store16(mapped + other_desc + 2u, other_header | 0x10u);
            }
        }

        if (kind == 3u) {
            uint32_t meta = ip_call(2332u, mapped);
            if (opcode == 2u) {
                meta += link4;
                store8(meta, 1);
                store8(meta + 1u, index);
                if (index == (uint32_t)load8(env + 144u) + link9)
                    store8(meta + 2u, 1);
            } else if (opcode == 0u || opcode == 1u || opcode == 24u) {
                uint8_t marker = opcode == 0u ? 1u : opcode == 1u ? 2u : 3u;
                unsigned field_offset = opcode == 0u ? 10u :
                                        opcode == 1u ? 6u : 3u;

                meta += link * 2u;
                store8(meta + 61u, marker);
                store8(meta + 60u, index);

                uint16_t field = (uint16_t)(payload + field_offset);
                uint32_t field_ptr = map_addr(field);
                uint16_t old_value = (uint16_t)(load8(field_ptr + 1u) << 8);
                old_value |= load8(field_ptr);
                uint16_t expected = load16(env + 68u);

                if (expected == old_value &&
                    load8(map_addr(payload)) == opcode) {
                    uint32_t next_value = load16(env + 126u);
                    next_value += load16(env + 124u);
                    next_value += load16(env + 114u);
                    uint16_t value = (uint16_t)(next_value + 9u);
                    if ((uint16_t)(value + 1u - expected) <= 0x7ffeu) {
                        field_ptr = map_addr(field);
                        store8(field_ptr, (uint8_t)value);
                        store8(field_ptr + 1u, (uint8_t)(value >> 8));
                        store16(env + 68u, value);
                    }
                } else {
                    if ((int32_t)load32((uint32_t)(uintptr_t)g_bt_plf_log_level) > 0) {
                        int sum = load16(env + 126u);
                        sum += load16(env + 124u);
                        int packet_opcode = load8(map_addr(payload));
                        int state = load16(env + 68u);
                        int detail = load8(env + 70u);
                        ets_printf("llcp prog: %u %u %u %u %u\n", sum, packet_opcode, (int)old_value,
                                   detail, state);
                    }
                    (void)ip_call(2004u, link);
                }
            }
        }

        ++queued;
        mapped = map_addr(0x1400u);
        uint16_t status = load16(mapped + desc);
        mapped = map_addr(0x1400u);
        store16(mapped + desc, status & 0x7fffu);

        store8(env + 145u, (uint8_t)((load8(env + 145u) + 1u) & 1u));
        result = ip_call(1932u, env);
        store8(env + 146u, (uint8_t)(load8(env + 146u) + 1u));
    }

    return result;
}
