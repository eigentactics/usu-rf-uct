/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/nvs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Byte stores keep the retail code shape (identical codegen); the fields
 * are those of struct wifi_nvs_cfg_item.
 */
static void store_le16(uint8_t *dst, uint16_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
}

static void store_le32(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
    dst[2] = (uint8_t)(value >> 16);
    dst[3] = (uint8_t)(value >> 24);
}

int wifi_nvs_cfg_item_init(const char *name, uint8_t index, uint8_t type,
                           uint16_t length, int min, uint16_t max,
                           uint32_t default_value, void *dest)
{
    uint8_t *item;

    if (index > 90) {
        wifi_log(1, 1, 1, "invalid wifi nvs key index %d", (unsigned)index);
        return 258;
    }

    if ((int)max < min) {
        wifi_log(1, 1, 1, "nvs invalid min %d max %d", min, (int)max);
        return 258;
    }

    item = memcpy((uint8_t *)g_wifi_nvs_cfg + (size_t)index * sizeof(struct wifi_nvs_cfg_item),
                  name, sizeof ((struct wifi_nvs_cfg_item *)0)->key);
    item[offsetof(struct wifi_nvs_cfg_item, index)] = index;
    item[offsetof(struct wifi_nvs_cfg_item, type)] = type;
    store_le16(item + offsetof(struct wifi_nvs_cfg_item, length), length);
    store_le32(item + offsetof(struct wifi_nvs_cfg_item, min), (uint32_t)min);
    store_le16(item + offsetof(struct wifi_nvs_cfg_item, max), max);
    /* reserved_2a is left unchanged. */
    store_le32(item + offsetof(struct wifi_nvs_cfg_item, default_value), default_value);
    store_le32(item + offsetof(struct wifi_nvs_cfg_item, dest), (uint32_t)(uintptr_t)dest);

    return 0;
}
