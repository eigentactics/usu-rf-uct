/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"

#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern const uint8_t *g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * The body keeps the retail load helpers and OSI slot offsets (identical
 * codegen; its fixture does not yet discriminate every log/error path).
 * Item offsets are those of struct wifi_nvs_cfg_item.
 */
#define ITEM_LENGTH offsetof(struct wifi_nvs_cfg_item, length)
#define NVS_HANDLE(nvs) nvs_load32(&(nvs)->nvs_handle)

typedef uint16_t nvs_halfword __attribute__((__may_alias__));
typedef uint32_t nvs_word __attribute__((__may_alias__));

typedef int (*nvs_set_u8_fn)(uint32_t, const char *, uint8_t);
typedef int (*nvs_set_i8_fn)(uint32_t, const char *, int8_t);
typedef int (*nvs_set_u16_fn)(uint32_t, const char *, uint16_t);
typedef int (*nvs_set_blob_fn)(uint32_t, const char *, void *, size_t);

static inline uint16_t nvs_load16(const void *p)
{
    return *(const nvs_halfword *)p;
}

static inline uint32_t nvs_load32(const void *p)
{
    return *(const nvs_word *)p;
}

static inline uint8_t *nvs_item_dest(const uint8_t *item)
{
    return (uint8_t *)(uintptr_t)nvs_load32(item + offsetof(struct wifi_nvs_cfg_item, dest));
}

#define NVS_SLOT(type, offset) \
    ((type)(uintptr_t)nvs_load32(g_osi_funcs_p + (offset)))

int wifi_nvs_set(uint8_t index, uintptr_t value, uint8_t persist)
{
    uint8_t *item;
    const char *key;
    uint8_t type;
    int rc;

    if (index >= WIFI_NVS_CFG_ITEMS) {
        wifi_log(1, 258, 2, "wifi_nvs_set: wrong index\n");
        return ESP_ERR_INVALID_ARG;
    }

    if (g_wifi_menuconfig.nvs_enable == 0)
        persist = 0;

    item = (uint8_t *)&g_wifi_nvs_cfg[index];
    key = (const char *)item;
    type = item[offsetof(struct wifi_nvs_cfg_item, type)];

    switch (type) {
    case WIFI_NVS_TYPE_U8:
        *nvs_item_dest(item) = (uint8_t)value;
        if (!persist)
            return 0;
        rc = NVS_SLOT(nvs_set_u8_fn, 276)(
            NVS_HANDLE(g_wifi_nvs), key, *nvs_item_dest(item));
        break;

    case WIFI_NVS_TYPE_I8:
        *nvs_item_dest(item) = (uint8_t)value;
        if (!persist)
            return 0;
        rc = NVS_SLOT(nvs_set_i8_fn, 268)(
            NVS_HANDLE(g_wifi_nvs), key, (int8_t)*nvs_item_dest(item));
        break;

    case WIFI_NVS_TYPE_U16: {
        uint16_t v = (uint16_t)value;
        *(nvs_halfword *)nvs_item_dest(item) = v;
        if (!persist)
            return 0;
        rc = NVS_SLOT(nvs_set_u16_fn, 284)(
            NVS_HANDLE(g_wifi_nvs), key, v);
        break;
    }

    case WIFI_NVS_TYPE_STR:
        if (value == 0) {
            wifi_log(1, 258, 2, "wifi_nvs_set: wrong value\n");
            return ESP_ERR_INVALID_ARG;
        }
        strncpy((char *)nvs_item_dest(item), (const char *)value,
                nvs_load16(item + ITEM_LENGTH));
        nvs_item_dest(item)[(ptrdiff_t)nvs_load16(item + ITEM_LENGTH) - 1] = 0;
        goto persist_blob;

    case WIFI_NVS_TYPE_BLOB:
        if (value == 0) {
            wifi_log(1, 258, 2, "wifi_nvs_set: wrong value\n");
            return ESP_ERR_INVALID_ARG;
        }
        memcpy(nvs_item_dest(item), (const void *)value, nvs_load16(item + ITEM_LENGTH));

    persist_blob:
        if (!persist)
            return 0;
        rc = NVS_SLOT(nvs_set_blob_fn, 304)(
            NVS_HANDLE(g_wifi_nvs), key,
            nvs_item_dest(item), nvs_load16(item + ITEM_LENGTH));
        break;

    default:
        wifi_log(1, 258, 2, "wifi_nvs_set: unknow type=%d index=%d\n",
                 (unsigned)type, (unsigned)item[offsetof(struct wifi_nvs_cfg_item, index)]);
        return ESP_ERR_WIFI_NVS;
    }

    if (rc != 0)
        wifi_log(1, 258, 2, "wifi_nvs_set fail, index=%d ret=%d\n",
                 (unsigned)index, rc);

    return rc;
}
