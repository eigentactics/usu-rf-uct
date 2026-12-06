/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"

extern const uint8_t *g_osi_funcs_p;

/*
 * The body keeps the retail byte loads and OSI slot offsets (identical
 * codegen; its fixture does not yet discriminate the range checks). Item
 * offsets are those of struct wifi_nvs_cfg_item.
 */
#define ITEM_LENGTH   offsetof(struct wifi_nvs_cfg_item, length)
#define ITEM_MIN      offsetof(struct wifi_nvs_cfg_item, min)
#define ITEM_MAX      offsetof(struct wifi_nvs_cfg_item, max)
#define ITEM_DEFAULT  offsetof(struct wifi_nvs_cfg_item, default_value)

typedef int (*nvs_get_u8_fn)(uint32_t, const char *, uint8_t *);
typedef int (*nvs_get_i8_fn)(uint32_t, const char *, int8_t *);
typedef int (*nvs_get_u16_fn)(uint32_t, const char *, uint16_t *);
typedef int (*nvs_get_blob_fn)(uint32_t, const char *, void *, size_t *);
typedef void *(*zalloc_fn)(size_t);
typedef void (*free_fn)(void *);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uintptr_t osi_slot(size_t offset)
{
    return (uintptr_t)load_le32(g_osi_funcs_p + offset);
}

static uint32_t nvs_handle(void)
{
    return load_le32((const uint8_t *)&g_wifi_nvs->nvs_handle);
}

/*
 * Return non-zero when value differs from what NVS holds for item index
 * (always 0 with WIFI_STORAGE_RAM). A missing or out-of-range scalar
 * compares against the item's default.
 */
int wifi_nvs_compare_cfg_diff(uint8_t index, const void *value)
{
    if (g_ic.storage != 0)
        return 0;

    const uint8_t *item = (const uint8_t *)&g_wifi_nvs_cfg[index];
    const char *key = (const char *)item;

    switch (item[offsetof(struct wifi_nvs_cfg_item, type)]) {
    case WIFI_NVS_TYPE_U8: {
        uint8_t stored = 0;
        int rc = ((nvs_get_u8_fn)osi_slot(280))(nvs_handle(), key, &stored);

        if (rc != 0 ||
            (int32_t)stored < (int32_t)load_le32(item + ITEM_MIN) ||
            stored > load_le16(item + ITEM_MAX))
            stored = (uint8_t)load_le32(item + ITEM_DEFAULT);

        return *(const uint8_t *)value != stored;
    }

    case WIFI_NVS_TYPE_I8: {
        int8_t stored = 0;
        int rc = ((nvs_get_i8_fn)osi_slot(272))(nvs_handle(), key, &stored);

        if (rc != 0 ||
            (int32_t)stored < (int32_t)load_le32(item + ITEM_MIN) ||
            (int32_t)stored > (int32_t)load_le16(item + ITEM_MAX))
            stored = (int8_t)(uint8_t)load_le32(item + ITEM_DEFAULT);

        return *(const int8_t *)value != stored;
    }

    case WIFI_NVS_TYPE_U16: {
        uint16_t stored = 0;
        int rc = ((nvs_get_u16_fn)osi_slot(288))(nvs_handle(), key, &stored);

        if (rc != 0 ||
            (int32_t)stored < (int32_t)load_le32(item + ITEM_MIN) ||
            stored > load_le16(item + ITEM_MAX))
            stored = (uint16_t)load_le32(item + ITEM_DEFAULT);

        return load_le16((const uint8_t *)value) != stored;
    }

    case WIFI_NVS_TYPE_STR:
    case WIFI_NVS_TYPE_BLOB: {
        size_t len = load_le16(item + ITEM_LENGTH);
        void *stored = ((zalloc_fn)osi_slot(372))(len);
        if (stored == NULL)
            return 1;

        /*
         * Retail copies len bytes starting at the default_value field itself
         * (not through it) when the key is missing; for long items this reads
         * past the 52-byte entry into the following table entries.
         */
        if (((nvs_get_blob_fn)osi_slot(308))(nvs_handle(), key, stored, &len) != 0)
            memcpy(stored, item + ITEM_DEFAULT, len);

        int different = memcmp(stored, value, len) != 0;
        ((free_fn)osi_slot(176))(stored);
        return different;
    }

    default:
        return 1;
    }
}
