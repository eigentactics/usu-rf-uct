/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern uint8_t s_wifi_stop_in_progress;

extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern void reset_cs_thres(void);
extern int wifi_stop_process(void *);
extern void wifi_log(int, int, int, const char *, ...);

/*
 * Wi-Fi MAC TX queue block status; named by the retail "TXQ_BLOCK=%x" log
 * below. pp's hal_mac_init/hal_mac_deinit and tx_a_frame use the same
 * register.
 */
#define WIFI_MAC_TXQ_BLOCK_REG 0x60033ca0u

/* wifi_stop_process stages, carried in arg.u8. */
enum {
    WIFI_STOP_STAGE_BEGIN = 0,
    WIFI_STOP_STAGE_DRAIN = 1, /* fails while TX queues are not empty */
    WIFI_STOP_STAGE_FINISH = 2,
};

#define WIFI_STOP_DRAIN_RETRIES 500
#define WIFI_STOP_DRAIN_DELAY_MS 10

/*
 * The retail wrapper stores the three fields in a different order for the
 * first stage than for the later two; volatile stores keep both orders.
 */
static inline __attribute__((always_inline)) void
wifi_stop_fill_begin(volatile struct wifi_ioctl_req *req)
{
    req->cmd = WIFI_IOCTL_STOP;
    req->handler = wifi_stop_process;
    req->arg.u8 = WIFI_STOP_STAGE_BEGIN;
}

static inline __attribute__((always_inline)) void
wifi_stop_fill_stage(volatile struct wifi_ioctl_req *req, uint8_t stage)
{
    req->cmd = WIFI_IOCTL_STOP;
    req->arg.u8 = stage;
    req->handler = wifi_stop_process;
}

int esp_wifi_stop(void)
{
    int result = wifi_api_lock();
    if (result != 0)
        return result;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_malloc(sizeof *req);
    if (req == NULL) {
        wifi_api_unlock();
        wifi_log(6, 2, 1, "wifi stop: out of memory!");
        return ESP_ERR_NO_MEM;
    }

    if (s_wifi_stop_in_progress != 0) {
        g_osi_funcs_p->_free(req);
        wifi_api_unlock();
        return ESP_ERR_WIFI_STOP_STATE;
    }

    s_wifi_stop_in_progress = 1;
    wifi_api_unlock();
    reset_cs_thres();

    wifi_stop_fill_begin(req);
    result = ieee80211_ioctl(req);

    if (result == ESP_ERR_WIFI_NOT_INIT)
        goto done;
    if (result == ESP_ERR_WIFI_NOT_STARTED) {
        result = ESP_OK;
        goto done;
    }

    for (uint32_t failures = 0; ; ) {
        req = g_osi_funcs_p->_wifi_malloc(sizeof *req);
        if (req == NULL) {
            wifi_log(6, 64, 1, "wifi stop stage2: out of memory!");
            result = ESP_ERR_NO_MEM;
            goto done;
        }

        wifi_stop_fill_stage(req, WIFI_STOP_STAGE_DRAIN);
        if (ieee80211_ioctl(req) == 0)
            break;

        ++failures;
        struct wifi_osi_funcs *osi = g_osi_funcs_p;
        osi->_task_delay((uint32_t)osi->_task_ms_to_tick(WIFI_STOP_DRAIN_DELAY_MS));

        if (failures == WIFI_STOP_DRAIN_RETRIES) {
            uint32_t reg = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_BLOCK_REG;
            wifi_log(6, 64, 2, "TX Q not empty: %d, TXQ_BLOCK=%x",
                     (unsigned int)failures, (unsigned int)reg);
            wifi_log(6, 64, 2, "force witi stop");
            break;
        }
    }

    req = g_osi_funcs_p->_wifi_malloc(sizeof *req);
    if (req == NULL) {
        wifi_log(1, 2, 1, "wifi stop stage3: out of memory!");
        result = ESP_ERR_NO_MEM;
    } else {
        wifi_stop_fill_stage(req, WIFI_STOP_STAGE_FINISH);
        result = ieee80211_ioctl(req);
    }

done:
    wifi_api_lock();
    s_wifi_stop_in_progress = 0;
    wifi_api_unlock();
    return result;
}
