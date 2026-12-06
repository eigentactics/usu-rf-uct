/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The enable byte is at offset 8 from the symbol itself. */
extern uint8_t sdk_cfg_priv_opts[];
extern void **r_modules_funcs_p;
_Alignas(4) extern uint8_t nvds_env[];

typedef uint32_t (*nvds_lookup_fn)(uint32_t, uint8_t *, uint32_t *);
typedef void (*nvds_read_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_nvds_get(uint32_t tag, uint32_t length_addr, uint32_t data_addr)
{
    if (sdk_cfg_priv_opts[8] == 0)
        return 7;

    uint8_t *length = (uint8_t *)(uintptr_t)length_addr;
    struct {
        uint8_t header[4];
        uint32_t record_addr;
    } record;

    nvds_lookup_fn lookup = (nvds_lookup_fn)r_modules_funcs_p[560 / 4];
    uint32_t status = lookup(tag, record.header, &record.record_addr);
    if (status != 0) {
        *length = 0;
        return status;
    }

    uint32_t size = record.header[2];
    if (*length < size)
        return 4;

    nvds_read_fn read;
    __builtin_memcpy(&read, nvds_env, sizeof read);
    read(record.record_addr + 3u, size, data_addr);
    *length = record.header[2];
    return 0;
}
