/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* This translation unit targets little-endian RV32 ILP32. */
typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern unsigned char *volatile ble_log_async_env;
extern uint32_t ble_log_async_timestamp_get(const void *base,
                                            uint32_t offset,
                                            uint32_t capacity);
extern uint32_t ble_log_async_length_get(const void *base,
                                         uint32_t offset,
                                         uint32_t capacity);

/* Model the output callback's a0 result as a raw RV32 word. */
typedef uint32_t (*output_fn)(uint32_t count, const void *data,
                              uint32_t metadata_size,
                              uint32_t *metadata, uint32_t part);

static uint8_t load8(uintptr_t address)
{
    return *(const volatile unsigned char *)address;
}

static uint16_t load16(uintptr_t address)
{
    return *(const volatile u16_alias *)address;
}

static uint32_t load32(uintptr_t address)
{
    return *(const volatile u32_alias *)address;
}

static void store8(uintptr_t address, uint8_t value)
{
    *(volatile unsigned char *)address = value;
}

static void store16(uintptr_t address, uint16_t value)
{
    *(volatile u16_alias *)address = value;
}

static void store32(uintptr_t address, uint32_t value)
{
    *(volatile u32_alias *)address = value;
}

uintptr_t ble_log_async_flush(void *context)
{
    const uintptr_t ctx = (uintptr_t)context;
    uintptr_t result = ctx;
    int selected = -1;
    uint32_t checksum;

    for (unsigned i = 0; i < 3; ++i) {
        uintptr_t table = load32((uintptr_t)ble_log_async_env + 12);
        uintptr_t ring = load32(table + 4u * i);

        if ((load8(ring + 24) & 1u) == 0) {
            store8(ctx + 46 + i, 0);
            continue;
        }

        uint32_t read = load32(ring + 4);
        store32(ctx + 16 + 4u * i, read);
        uint32_t limit = load32(ring);
        store32(ctx + 4 + 4u * i, limit);
        if (read == limit) {
            store8(ctx + 46 + i, 0);
            continue;
        }

        store8(ctx + 46 + i, 1);
        if (selected == -1)
            selected = (int)i;

        uintptr_t base = load32(ring + 20);
        uint32_t capacity = load32(ring + 8);
        uint32_t timestamp =
            ble_log_async_timestamp_get((const void *)base, read, capacity);
        store32(ctx + 28 + 4u * i, timestamp);
        result = ble_log_async_length_get((const void *)base, read, capacity);
        store16(ctx + 40 + 2u * i, (uint16_t)result);
    }

    while (selected != -1) {
        uint32_t oldest = load32(ctx + 28 + 4u * (unsigned)selected);
        for (unsigned i = (unsigned)selected + 1; i < 3; ++i) {
            if (load8(ctx + 46 + i) != 0) {
                uint32_t timestamp = load32(ctx + 28 + 4u * i);
                if (timestamp < oldest) {
                    oldest = timestamp;
                    selected = (int)i;
                }
            }
        }

        unsigned i = (unsigned)selected;
        uintptr_t table = load32((uintptr_t)ble_log_async_env + 12);
        uint32_t read = load32(ctx + 16 + 4u * i);
        uintptr_t ring = load32(table + 4u * i);
        uintptr_t output = load32(ctx);
        uint32_t capacity = load32(ring + 8);
        output_fn emit = (output_fn)(uintptr_t)load32(output + 4);
        uintptr_t base = load32(ring + 20);
        uint32_t length = load16(ctx + 40 + 2u * i);
        uint32_t tail = capacity - read;

        uint32_t scan_length =
            ble_log_async_length_get((const void *)base, read, capacity);
        uint32_t pos = read;
        uint32_t sum = 0;
        for (uint16_t n = 0; (uint32_t)n != scan_length; ++n) {
            sum += load8(base + pos);
            uint32_t next = pos + 1u;
            pos = next < capacity ? next : next - capacity;
        }

        store32((uintptr_t)&checksum, sum);
        uint32_t end = read + length;
        if (tail < length) {
            emit(tail, (const void *)(base + read), 0, 0, 1);
            uintptr_t head = load32(ring + 20);
            result = emit(end - capacity, (const void *)head, 4, &checksum, 2);
        } else {
            result = emit(length, (const void *)(base + read), 4, &checksum, 2);
        }

        uint32_t ring_capacity = load32(ring + 8);
        store32(ring + 4, end < ring_capacity ? end : end - ring_capacity);

        table = load32((uintptr_t)ble_log_async_env + 12);
        ring = load32(table + 4u * i);
        capacity = load32(ring + 8);
        uint32_t next = end < capacity ? end : end - capacity;
        uint32_t limit = load32(ctx + 4 + 4u * i);
        store32(ctx + 16 + 4u * i, next);

        if (next == limit) {
            store8(ctx + 46 + i, 0);
        } else {
            base = load32(ring + 20);
            uint32_t timestamp =
                ble_log_async_timestamp_get((const void *)base, next, capacity);
            store32(ctx + 28 + 4u * i, timestamp);
            result = ble_log_async_length_get((const void *)base, next, capacity);
            store16(ctx + 40 + 2u * i, (uint16_t)result);
        }

        if (load8(ctx + 46) != 0)
            selected = 0;
        else if (load8(ctx + 47) != 0)
            selected = 1;
        else if (load8(ctx + 48) != 0)
            selected = 2;
        else
            break;
    }

    return result;
}
