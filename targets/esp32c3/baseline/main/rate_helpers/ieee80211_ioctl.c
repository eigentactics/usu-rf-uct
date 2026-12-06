/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int current_task_is_wifi_task(void);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern int wifi_get_init_state(void);
extern uint8_t wifi_is_stop_in_progress(void);
extern int pp_post(int, void *);

/* The direct path consumes the value left in RV32 register a0. */
extern int ioctl_process_rv32(void *) __asm__("ieee80211_ioctl_process");

/* pp_post() signal this file posts Wi-Fi task requests with. */
#define PP_SIG_IOCTL 6

static void ioctl_free(void *request)
{
    g_osi_funcs_p->_free(request);
}

int ieee80211_ioctl(struct wifi_ioctl_req *req)
{
    uint8_t flags;
    int result;

    if (req == NULL)
        return ESP_ERR_INVALID_ARG;

    if (req->cmd > WIFI_IOCTL_CMD_MAX) {
        ioctl_free(req);
        return ESP_ERR_INVALID_ARG;
    }

    req->flags = 0;
    if (current_task_is_wifi_task() == 0)
        req->flags |= WIFI_IOCTL_F_POSTED;

    if (req->cmd != WIFI_IOCTL_IPC || req->arg.u8 != WIFI_IOCTL_IPC_ASYNC)
        req->flags |= WIFI_IOCTL_F_WAIT;

    if ((req->flags & (WIFI_IOCTL_F_POSTED | WIFI_IOCTL_F_WAIT)) ==
        (WIFI_IOCTL_F_POSTED | WIFI_IOCTL_F_WAIT)) {
        void *sem = g_osi_funcs_p->_wifi_thread_semphr_get();
        memcpy(&req->sem, &sem, sizeof sem);
        if (sem == NULL) {
            ioctl_free(req);
            wifi_log(1, 2, 2, "ioctl: failed to get wifi thread sem");
            return ESP_ERR_NO_MEM;
        }
    }

    flags = req->flags;
    if ((flags & WIFI_IOCTL_F_POSTED) == 0) {
        result = ioctl_process_rv32(req);
        if ((flags & WIFI_IOCTL_F_WAIT) == 0)
            return 0;
        ioctl_free(req);
        return result;
    }

    result = wifi_api_lock();
    if (result != 0) {
        ioctl_free(req);
        return result;
    }

    if (wifi_get_init_state() != WIFI_INIT_STATE_INITED &&
        req->cmd != WIFI_IOCTL_INIT && req->cmd != WIFI_IOCTL_DEINIT) {
        wifi_api_unlock();
        ioctl_free(req);
        return ESP_ERR_WIFI_NOT_INIT;
    }

    if (wifi_is_stop_in_progress() != 0 && req->cmd != WIFI_IOCTL_STOP &&
        req->cmd != WIFI_IOCTL_SET_RXCB) {
        wifi_api_unlock();
        ioctl_free(req);
        return ESP_ERR_WIFI_STOP_STATE;
    }

    if (pp_post(PP_SIG_IOCTL, req) != 0) {
        wifi_log(1, 2, 2, "ioctl: failed to post WiFi task %d", (int)req->cmd);
        wifi_api_unlock();
        ioctl_free(req);
        return ESP_ERR_WIFI_POST;
    }

    wifi_api_unlock();
    if ((flags & WIFI_IOCTL_F_WAIT) == 0)
        return 0;

    {
        void *sem;
        memcpy(&sem, &req->sem, sizeof sem);
        if (g_osi_funcs_p->_semphr_take(sem, UINT32_MAX) == 1)
            memcpy(&result, &req->result, sizeof result);
    }

    ioctl_free(req);
    return result;
}
