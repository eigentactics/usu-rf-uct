/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *g_config_data;
extern int32_t sc_get_data_len(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t);
extern void *sc_sync_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t sync_halfword __attribute__((__may_alias__));

static uint8_t sync_read8(uintptr_t addr)
{
    return *(const uint8_t *)addr;
}

static uint16_t sync_read16(uintptr_t addr)
{
    return *(const sync_halfword *)addr;
}

static void sync_write8(uintptr_t addr, uint8_t value)
{
    *(uint8_t *)addr = value;
}

static void sync_write16(uintptr_t addr, uint16_t value)
{
    *(sync_halfword *)addr = value;
}

uint32_t sc_try_to_sync_pos(uint32_t slot, uint32_t arg1, uint32_t arg2,
                            uint32_t arg3, uint32_t hint)
{
    const int32_t len = sc_get_data_len(slot, arg1, arg2, arg3, hint);
    const uintptr_t base = (uintptr_t)g_config_data;
    const uintptr_t history = base + slot * 1248u;
    const uintptr_t pending = base + 0x9ecu + slot * 36u;
    const uintptr_t state = base + slot * 20u;
    uint32_t result = UINT32_MAX;
    uint32_t best_pos = UINT32_MAX;
    uint32_t span = 8;
    unsigned best_count = 0;
    unsigned threshold = 0;
    unsigned relaxed = 0;

    for (;;) {
        for (uint32_t pos = 0; (int32_t)pos < len; pos += 8u) {
            unsigned count = 0;
            unsigned grade = 100;
            uint32_t j;
            const uintptr_t candidate = history + 4u * pos;

            for (j = 0; j < 8; ++j) {
                const uintptr_t src = pending + 4u * j;
                const uintptr_t dst = candidate + 4u * j;

                if (sync_read8(src + 2) == 0)
                    continue;

                if (relaxed) {
                    if (sync_read8(dst + 46) <= 1) {
                        ++count;
                        grade = 1;
                    }
                } else {
                    const uint16_t old_value = sync_read16(dst + 44);
                    if (old_value == 0)
                        continue;
                    if (sync_read16(src) != old_value)
                        break;

                    const unsigned weight = sync_read8(dst + 46);
                    ++count;
                    if (weight < grade)
                        grade = weight;
                }
            }

            if (count > best_count) {
                best_count = count;
                best_pos = pos;
                span = j;
                threshold = grade;
            }
        }

        if (best_count != 0 || relaxed)
            break;
        relaxed = 1;
    }

    if (best_count == 0 && hint == UINT32_MAX)
        goto cleanup;

    uint32_t pos = hint;
    if (pos != UINT32_MAX) {
        pos -= 8u;
        if ((int32_t)pos < 0)
            pos = (uint32_t)(len / 8) * 8u;
    }

    if (best_count == 0 || (relaxed && hint != UINT32_MAX)) {
        threshold = 2;
    } else {
        const unsigned cap = best_count == 1 ? 10 :
                             best_count == 2 ? 20 : 30;
        if (threshold > cap)
            threshold = cap;

        if (pos == UINT32_MAX) {
            pos = best_pos;
        } else if (pos == best_pos) {
            threshold += 2;
            span = 8;
        } else if (best_count != 1 && !relaxed) {
            pos = best_pos;
        }
    }

    if (pos != UINT32_MAX) {
        const uint32_t end = pos + span;
        uintptr_t dst = history + 4u * pos;
        uintptr_t src = pending;

        for (uint32_t i = pos + 1u;
             (int32_t)i <= (int32_t)end && i != pos + 9u &&
             (int32_t)i < len;
             ++i, dst += 4, src += 4) {
            if (sync_read8(dst + 46) >= threshold)
                continue;

            const unsigned weight = sync_read8(src + 2);
            if (weight == 0)
                continue;

            sync_write16(dst + 44, sync_read16(src));
            sync_write8(dst + 46, (uint8_t)(weight > threshold
                                             ? threshold
                                             : threshold + 1u - weight));
            const unsigned previous_end = sync_read8(state + 4);
            sync_write8(state + 6, 1);
            result = 0;
            if ((int32_t)previous_end < (int32_t)i)
                sync_write8(state + 4, (uint8_t)i);
        }
    }

cleanup:
    sync_write8(state + 8, 0);
    sc_sync_memset((void *)(pending - 4u), 0, 36);
    return result;
}
