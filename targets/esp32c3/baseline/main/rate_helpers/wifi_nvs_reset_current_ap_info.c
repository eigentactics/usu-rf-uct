/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/config.h"
#include "net80211/nvs.h"

extern int wifi_nvs_set(uint8_t, uintptr_t, uint8_t);
extern int wifi_nvs_commit(void);

/* Keep both calls external rather than allowing builtin memset expansion. */
extern void *external_memset(void *, int, size_t) __asm__("memset");

#define NVS_APINFO_SIZE         sizeof(struct wifi_nvs_saved_ap)
#define NVS_APINFO_ERASED       offsetof(struct wifi_nvs_saved_ap, pmk)
#define APINFO                  offsetof(struct wifi_nvs, sta_apinfo)

/*
 * Clear the saved-AP slot selected by sta_apsw[1] and store sta.apinfo
 * (persisting it unless WIFI_STORAGE_RAM), flagging the PMK for reset.
 */
int wifi_nvs_reset_current_ap_info(void)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    size_t offset = (size_t)nvs->sta_apsw[1] * NVS_APINFO_SIZE;

    /* Byte offsets keep the retail address arithmetic (identical codegen). */
    external_memset((uint8_t *)nvs + APINFO + offset, 0, NVS_APINFO_SIZE);
    external_memset((uint8_t *)g_wifi_nvs + (APINFO + NVS_APINFO_ERASED) + offset, 255, 32u);

    uint8_t flag = (uint8_t)(g_ic.storage == 0);
    uintptr_t ap_info = (uintptr_t)g_wifi_nvs->sta_apinfo;
    g_ic.sta_security.reset_nvs_pmk = 1;

    int result = wifi_nvs_set(WIFI_NVS_ITEM_STA_APINFO, ap_info, flag);
    if (result != 0)
        return result;

    return wifi_nvs_commit();
}
