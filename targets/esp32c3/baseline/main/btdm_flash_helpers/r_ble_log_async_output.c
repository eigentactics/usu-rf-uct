/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind ble_log_async_output_lc0 to the original object's .LC0.
 * The disassembly gives the relocation target but not the literal's bytes.
 */
extern const char ble_log_async_output_lc0[] __asm__("w59_ble_log_async_output_LC0");

typedef uint32_t word32 __attribute__((__may_alias__));

extern volatile word32 ble_log_env;
extern volatile word32 ble_log_async_env;

extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t ble_log_async_length_get(const void *, uint32_t, uint32_t);
extern uint32_t ble_log_async_addr_copy(uint32_t, void *, uint32_t,
                                        const void *, uint32_t);

static uint32_t load_word(uintptr_t addr)
{
    return *(const volatile word32 *)addr;
}

static void store_word(uintptr_t addr, uint32_t value)
{
    *(volatile word32 *)addr = value;
}

static uint8_t load_byte(uintptr_t addr)
{
    return *(const volatile unsigned char *)addr;
}

static void store_byte(uintptr_t addr, uint8_t value)
{
    *(volatile unsigned char *)addr = value;
}

static uintptr_t get_slot(uintptr_t env, uint32_t slot_offset)
{
    uintptr_t table = load_word(env + 12u);
    return load_word(table + slot_offset);
}

uint32_t r_ble_log_async_output(uint32_t record_size, const void *record,
                                uint32_t extra_size, const void *extra,
                                uint32_t reset_write_pos)
{
    uint32_t result = record_size;
    uint32_t index = 0;
    uint32_t selector = load_byte(ble_log_env);

    if (selector & 0x80u)
        selector |= UINT32_C(0xffffff00);

    while (selector != 0) {
        index = (index + 1u) & 0xffu;
        selector = (selector >> 1) | (selector & UINT32_C(0x80000000));
        if (index > 2u)
            result = r_assert_param(index, 3u, ble_log_async_output_lc0, 276u);
    }

    uint32_t slot_offset = index * 4u;
    uintptr_t slot = get_slot(ble_log_async_env, slot_offset);

    if ((load_byte(slot + 24u) & 2u) == 0)
        return result;

    if (load_byte(slot + 16u) != 0) {
        uint32_t incoming = load_word((uintptr_t)record + 4u);
        uint32_t previous = load_word(slot + 12u);
        result = r_assert_param(previous, incoming, ble_log_async_output_lc0,
                                284u);
    }

    uintptr_t env = ble_log_async_env;
    slot = get_slot(env, slot_offset);
    store_byte(slot + 16u, 1u);

    uint32_t tag = load_word((uintptr_t)record + 4u);
    uint32_t write_pos = load_word(slot);
    uint32_t read_pos = load_word(slot + 4u);
    store_word(slot + 12u, tag);
    uint32_t capacity = load_word(slot + 8u);

    int has_extra = extra_size != 0 && extra != 0;
    uint32_t length_word = record_size + 2u;
    if (has_extra)
        length_word += extra_size;

    uint32_t needed = (uint16_t)length_word;
    uint8_t no_discard = load_byte(env);
    uint32_t room = read_pos - write_pos;
    if (write_pos >= read_pos)
        room += capacity;

    if (needed >= room) {
        if (no_discard != 0)
            goto clear_busy;

        const void *buffer = (const void *)(uintptr_t)load_word(slot + 20u);
        uint32_t tail_room = capacity - write_pos;
        do {
            read_pos += ble_log_async_length_get(buffer, read_pos, capacity);
            if (read_pos >= capacity)
                read_pos -= capacity;

            room = write_pos >= read_pos
                 ? tail_room + read_pos
                 : read_pos - write_pos;
        } while (needed >= room);

        store_word(slot + 4u, read_pos);
    }

    result = ble_log_async_addr_copy(
        capacity, (void *)(uintptr_t)load_word(slot + 20u),
        write_pos, &length_word, 2u);
    result = ble_log_async_addr_copy(
        capacity, (void *)(uintptr_t)load_word(slot + 20u),
        result, record, record_size);

    if (has_extra && reset_write_pos == 1u) {
        store_word(slot, 0u);
    } else {
        if (has_extra) {
            result = ble_log_async_addr_copy(
                capacity, (void *)(uintptr_t)load_word(slot + 20u),
                result, extra, extra_size);
        }
        store_word(slot, result);
    }

clear_busy:
    slot = get_slot(ble_log_async_env, slot_offset);
    store_byte(slot + 16u, 0u);
    return result;
}
