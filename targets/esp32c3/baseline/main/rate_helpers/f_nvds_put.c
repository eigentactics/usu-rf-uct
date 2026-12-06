/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const volatile uint8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");
extern uint8_t nvds_env[];
extern uint8_t nvds_temp_buf[];
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;

typedef uint32_t nvds_word __attribute__((__may_alias__));

typedef uint32_t (*scan_fn)(uint32_t, uint8_t *, uint32_t *);
typedef void (*read_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*write_fn)(uint32_t, uint32_t, const uint8_t *);
typedef void (*compact_fn)(uint32_t, uint8_t *);
typedef uint8_t *(*alloc_fn)(uint32_t);
typedef void (*free_fn)(void *);

static uint32_t load_word(const uint8_t *p)
{
    return *(const volatile nvds_word *)p;
}

static void store_word(uint8_t *p, uint32_t value)
{
    *(volatile nvds_word *)p = value;
}

uint32_t f_nvds_put(uint32_t tag, uint32_t length, uint32_t data_address)
{
    uint8_t header[3];
    uint8_t old_data[256];
    uint32_t cursor = 4;
    uint32_t retained = 0;
    uint32_t offset;
    const uint8_t *data = (const uint8_t *)(uintptr_t)data_address;

    if (sdk_cfg_priv_opts_bytes[8] == 0)
        return 7;

    for (;;) {
        scan_fn scan = (scan_fn)r_modules_funcs_p[152];

        offset = cursor;
        if (scan(offset, header, &cursor) != 0)
            break;

        if ((header[1] & 5u) != 4u)
            continue;

        if (header[0] != tag) {
            retained += (uint32_t)header[2] + 3u;
            continue;
        }

        if ((header[1] & 2u) == 0)
            return 5;

        read_fn read_data = (read_fn)(uintptr_t)load_word(nvds_env);
        read_data(offset + 3u, header[2], old_data);

        if (header[2] == length && memcmp(data, old_data, length) == 0)
            return 0;

        uint8_t flags = (uint8_t)(header[1] & ~4u);
        write_fn write_data = (write_fn)(uintptr_t)load_word(nvds_env + 4);
        write_data(offset + 1u, 1u, &flags);
    }

    if (load_word(nvds_env + 16) < offset + 6u + length) {
        alloc_fn allocate = (alloc_fn)r_osi_funcs_p[30];
        uint8_t *scratch = allocate(2048u);
        store_word(nvds_temp_buf, (uint32_t)(uintptr_t)scratch);
        if (scratch == NULL)
            return 3;

        compact_fn compact = (compact_fn)r_modules_funcs_p[149];
        compact(retained, scratch);

        void **osi = r_osi_funcs_p;
        void *to_free = (void *)(uintptr_t)load_word(nvds_temp_buf);
        ((free_fn)osi[31])(to_free);

        uint32_t capacity = load_word(nvds_env + 16);
        store_word(nvds_temp_buf, 0);
        offset = retained + 4u;
        if (capacity - 1u < offset + length + 3u)
            return 3;
    }

    write_fn write_data = (write_fn)(uintptr_t)load_word(nvds_env + 4);
    write_data(offset + 3u, length, data);

    write_data = (write_fn)(uintptr_t)load_word(nvds_env + 4);
    header[0] = (uint8_t)tag;
    header[1] = 6;
    header[2] = (uint8_t)length;
    write_data(offset, 3u, header);
    return 0;
}
