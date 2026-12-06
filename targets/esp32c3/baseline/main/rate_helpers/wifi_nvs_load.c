/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/nvs.h"

extern const uint8_t *g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_nvs_validate_sta_sae_identifier(void);
extern int wifi_nvs_validate_sta_password(void);
extern int wifi_nvs_validate_sta_listen_interval(void);
extern int wifi_nvs_validate_country(void);
extern int wifi_nvs_validate_ap_ssid(void);
extern int wifi_nvs_validate_ap_password(void);
extern int wifi_nvs_validate_ap_chan(void);
extern int wifi_nvs_validate_ap_num(void);
extern int ieee80211_adjust_2nd_chan(void);
extern int wifi_nvs_validate_lr_info(void);
extern int wifi_nvs_commit(void);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4 &&
               sizeof(int) == 4, "wifi_nvs_load requires ILP32");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__,
               "wifi_nvs_load requires little endian");

/*
 * Byte offsets into struct wifi_nvs_cfg_item / struct wifi_nvs. The body
 * keeps the retail address arithmetic and load helpers so it compiles to
 * the same code (its fixture does not discriminate every branch yet).
 */
enum {
    CFG_COUNT = WIFI_NVS_CFG_ITEMS,
    CFG_STRIDE = sizeof(struct wifi_nvs_cfg_item),
    CFG_INDEX = offsetof(struct wifi_nvs_cfg_item, index),
    CFG_TYPE = offsetof(struct wifi_nvs_cfg_item, type),
    CFG_LENGTH = offsetof(struct wifi_nvs_cfg_item, length),
    CFG_MIN = offsetof(struct wifi_nvs_cfg_item, min),
    CFG_MAX = offsetof(struct wifi_nvs_cfg_item, max),
    CFG_DEFAULT = offsetof(struct wifi_nvs_cfg_item, default_value),
    CFG_DEST = offsetof(struct wifi_nvs_cfg_item, dest),
    NVS_HANDLE = offsetof(struct wifi_nvs, nvs_handle),
    SCRATCH_SIZE = 1024             /* blob items missing from NVS are filled with 0xff */
};

/* Use representation copies for the raw retail object layouts. */
#define DEFINE_LOAD(name, type)                                      \
    static inline type name(const uint8_t *p)                        \
    {                                                                \
        type value;                                                  \
        __builtin_memcpy(&value, p, sizeof value);                    \
        return value;                                                \
    }

DEFINE_LOAD(load_u16, uint16_t)
DEFINE_LOAD(load_u32, uint32_t)
DEFINE_LOAD(load_i32, int32_t)
DEFINE_LOAD(load_dest, uint8_t *)

#undef DEFINE_LOAD

#define DEFINE_OSI(name, offset, result, args)                       \
    typedef result (*name##_fn) args;                                \
    static inline name##_fn name(void)                               \
    {                                                                \
        name##_fn fn;                                                \
        __builtin_memcpy(&fn, g_osi_funcs_p + (offset), sizeof fn);    \
        return fn;                                                   \
    }

DEFINE_OSI(osi_free,     176, void,  (void *))
DEFINE_OSI(osi_set_i8,   268, int,   (uint32_t, const char *, int8_t))
DEFINE_OSI(osi_get_i8,   272, int,   (uint32_t, const char *, int8_t *))
DEFINE_OSI(osi_set_u8,   276, int,   (uint32_t, const char *, uint8_t))
DEFINE_OSI(osi_get_u8,   280, int,   (uint32_t, const char *, uint8_t *))
DEFINE_OSI(osi_set_u16,  284, int,   (uint32_t, const char *, uint16_t))
DEFINE_OSI(osi_get_u16,  288, int,   (uint32_t, const char *, uint16_t *))
DEFINE_OSI(osi_set_blob, 304, int,   (uint32_t, const char *, void *, size_t))
DEFINE_OSI(osi_get_blob, 308, int,   (uint32_t, const char *, void *, size_t *))
DEFINE_OSI(osi_malloc,   344, void *, (size_t))

#undef DEFINE_OSI

static inline void store_scalar(const uint8_t *item, unsigned type,
                                uint32_t value)
{
    uint8_t *dest = load_dest(item + CFG_DEST);
    if (type == 2) {
        uint16_t word = (uint16_t)value;
        __builtin_memcpy(dest, &word, sizeof word);
    } else {
        *dest = (uint8_t)value;
    }
}

int wifi_nvs_load(int reset)
{
    uint8_t *scratch = osi_malloc()(SCRATCH_SIZE);
    if (scratch == NULL) {
        wifi_log(1, 0x101, 2, "wifi_nvs_load: no mem");
        return 0x101;
    }

    memset(scratch, 0xff, SCRATCH_SIZE);

    for (unsigned i = 0; i < CFG_COUNT; ++i) {
        const uint8_t *item = (const uint8_t *)g_wifi_nvs_cfg + i * CFG_STRIDE;
        const char *key = (const char *)item;

        if (item[CFG_INDEX] != i) {
            wifi_log(1, 0x102, 2, "wifi_nvs_load: index mismatch, i=%d index=%d\n", (int)i, (int)item[CFG_INDEX]);
            goto fail;
        }

        unsigned type = item[CFG_TYPE];
        if (type <= WIFI_NVS_TYPE_U16) {
            uint32_t enabled = g_wifi_menuconfig.nvs_enable;

            if (enabled && !reset) {
                int rc;
                int32_t value;

                if (type == 0) {
                    uint8_t v;
                    rc = osi_get_u8()(load_u32((const uint8_t *)g_wifi_nvs + NVS_HANDLE), key, &v);
                    if (rc == 0)
                        value = v;
                } else if (type == 1) {
                    int8_t v;
                    rc = osi_get_i8()(load_u32((const uint8_t *)g_wifi_nvs + NVS_HANDLE), key, &v);
                    if (rc == 0)
                        value = v;
                } else {
                    uint16_t v;
                    rc = osi_get_u16()(load_u32((const uint8_t *)g_wifi_nvs + NVS_HANDLE), key, &v);
                    if (rc == 0)
                        value = v;
                }

                if (rc == 0) {
                    store_scalar(item, type, (uint32_t)value);
                    if (value >= load_i32(item + CFG_MIN) &&
                        value <= (int32_t)load_u16(item + CFG_MAX))
                        continue;
                }
            } else if (enabled) {
                uint32_t value = load_u32(item + CFG_DEFAULT);
                uint32_t handle = load_u32((const uint8_t *)g_wifi_nvs + NVS_HANDLE);
                int rc;

                if (type == 0)
                    rc = osi_set_u8()(handle, key, (uint8_t)value);
                else if (type == 1)
                    rc = osi_set_i8()(handle, key, (int8_t)value);
                else
                    rc = osi_set_u16()(handle, key, (uint16_t)value);

                if (rc != 0)
                    goto fail;
            }

            store_scalar(item, type, load_u32(item + CFG_DEFAULT));
        } else if (type == WIFI_NVS_TYPE_STR || type == WIFI_NVS_TYPE_BLOB) {
            size_t length = load_u16(item + CFG_LENGTH);

            if (g_wifi_menuconfig.nvs_enable) {
                uint32_t handle = load_u32((const uint8_t *)g_wifi_nvs + NVS_HANDLE);
                if (reset) {
                    if (osi_set_blob()(handle, key, scratch, length) != 0)
                        goto fail;
                } else {
                    if (osi_get_blob()(handle, key, load_dest(item + CFG_DEST),
                                       &length) == 0)
                        continue;
                }
            }

            memcpy(load_dest(item + CFG_DEST), scratch,
                   load_u16(item + CFG_LENGTH));
        }
    }

    wifi_nvs_validate_sta_sae_identifier();
    wifi_nvs_validate_sta_password();
    wifi_nvs_validate_sta_listen_interval();
    wifi_nvs_validate_country();
    wifi_nvs_validate_ap_ssid();
    wifi_nvs_validate_ap_password();
    wifi_nvs_validate_ap_chan();
    wifi_nvs_validate_ap_num();

    /*
     * wifi_auth_mode_t 11 and 12 (WIFI_AUTH_DUMMY_1/2, formerly WPA3_EXT_PSK
     * and its mixed mode) become 6, WIFI_AUTH_WPA3_PSK. An open (0) or WEP (1)
     * SoftAP has no pairwise cipher; otherwise anything but TKIP (3), CCMP,
     * TKIP_CCMP (5), GCMP (8) or GCMP256 (9) becomes TKIP_CCMP
     * (wifi_cipher_type_t).
     */
    struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs->sta_minauth == 11 || nvs->sta_minauth == 12)
        nvs->sta_minauth = 6;

    unsigned mode = nvs->ap_authmode;
    if (mode == 11 || mode == 12) {
        nvs->ap_authmode = 6;
        mode = 6;
    }

    if (mode <= 1) {
        nvs->ap_p_cipher = 0;
    } else {
        unsigned cipher = nvs->ap_p_cipher;
        if (!(cipher >= 3 && cipher <= 5) && cipher != 8 && cipher != 9)
            nvs->ap_p_cipher = 5;
    }

    ieee80211_adjust_2nd_chan();
    wifi_nvs_validate_lr_info();
    if (g_wifi_menuconfig.nvs_enable)
        wifi_nvs_commit();

    osi_free()(scratch);
    return 0;

fail:
    osi_free()(scratch);
    return -1;
}
