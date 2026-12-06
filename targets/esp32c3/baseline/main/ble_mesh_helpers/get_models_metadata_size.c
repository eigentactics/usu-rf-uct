/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t read_u8(uintptr_t address)
{
    return *(const unsigned char *)address;
}

static uint32_t read_le16(uintptr_t address)
{
    return read_u8(address) | (read_u8(address + 1u) << 8);
}

static uint32_t read_le32(uintptr_t address)
{
    return read_u8(address)
         | (read_u8(address + 1u) << 8)
         | (read_u8(address + 2u) << 16)
         | (read_u8(address + 3u) << 24);
}

static uint32_t model_list_size(uintptr_t models, uint32_t count,
                                uint32_t model_overhead)
{
    uint32_t size = 0;

    for (uintptr_t model = models + 4u; count != 0; --count, model += 12u) {
        uint32_t entry_count = read_u8(model);
        size += model_overhead;

        if (entry_count != 0) {
            uintptr_t entry = read_le32(model + 4u);
            do {
                size += read_le16(entry) + 4u;
                entry += 8u;
            } while (--entry_count != 0);
        }
    }

    return size;
}

uint16_t get_models_metadata_size(const void *composition)
{
    uintptr_t base = (uintptr_t)composition;
    uint32_t element_count = read_le32(base);
    if (element_count == 0)
        return 0;

    uintptr_t element = read_le32(base + 4u);
    uintptr_t end = element + 12u * element_count;
    uint16_t total = 0;

    do {
        uint32_t size = 2;
        uint32_t sig_count = read_u8(element);
        if (sig_count != 0)
            size += model_list_size(read_le32(element + 4u), sig_count, 3u);

        uint32_t vendor_count = read_u8(element + 1u);
        if (vendor_count != 0)
            size += model_list_size(read_le32(element + 8u), vendor_count, 5u);

        total = (uint16_t)(total + size);
        element += 12u;
    } while (element != end);

    return total;
}
