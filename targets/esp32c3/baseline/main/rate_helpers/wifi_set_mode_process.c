/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"
#include "net80211/config.h"

extern void wifi_stop_old_mode(uint8_t, uint8_t);
extern int wifi_mode_set(uint8_t);
extern void wifi_hw_mode_switch(uint32_t, uint32_t);
extern int _do_wifi_start(uint8_t);
extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

int wifi_set_mode_process(void *arg)
{
    const uint8_t new_mode = ((const uint8_t *)arg)[8];
    uint8_t nvs_mode = new_mode;
    uint8_t old_mode;
    uint8_t state;
    int rc;
    if (new_mode > 4) /* WIFI_MODE_NAN */
        return ESP_ERR_INVALID_ARG;
    old_mode = g_wifi_nvs->opmode;
    if (new_mode == old_mode) {
        if (wifi_nvs_compare_cfg_diff(0, &nvs_mode) == 0) /* item 0: "opmode" */
            return wifi_nvs_commit();
        goto persist;
    }
    state = g_ic.init_state;
    if (state <= 1) /* not started */
        goto persist;
    if (state == 2)
        wifi_stop_old_mode(old_mode, new_mode);
    rc = wifi_mode_set(new_mode);
    if (rc != 0) {
        wifi_mode_set(old_mode);
        _do_wifi_start(old_mode);
        wifi_log(1, 3, 1, "Set mode failed with error %d. Restored old mode %d",
                 rc, (unsigned int)old_mode);
        return rc;
    }
    wifi_hw_mode_switch(old_mode, new_mode);
    if ((new_mode & 0xfdU) == 1 && (old_mode & 0xfdU) != 1) { /* STA added */
        rc = _do_wifi_start(1);
        if (rc != 0)
            goto rollback_start;
    }
    if ((new_mode == 2 || new_mode == 3) &&
        old_mode != 2 && old_mode != 3) { /* SoftAP added */
        rc = _do_wifi_start(2);
        if (rc != 0)
            goto rollback_start;
    }
persist:
    g_wifi_nvs->opmode = nvs_mode;
    rc = wifi_nvs_set(WIFI_NVS_ITEM_OPMODE, nvs_mode, g_ic.storage == 0);
    if (rc != 0)
        return rc;
    return wifi_nvs_commit();
rollback_start:
    wifi_stop_old_mode(new_mode, old_mode);
    wifi_mode_set(old_mode);
    wifi_hw_mode_switch(new_mode, old_mode);
    _do_wifi_start(old_mode);
    wifi_log(1, 3, 1, "Set mode failed with error %d. Restored old mode %d",
             rc, (unsigned int)old_mode);
    return rc;
}
