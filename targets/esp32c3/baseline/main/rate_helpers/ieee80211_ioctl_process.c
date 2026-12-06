/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_mesh_is_root;
extern void wifi_log(int, int, int, const char *, ...);
extern int pm_wake_up(void);
extern int pm_wake_done(void);

static int mesh_nonroot(void)
{
    return g_ic.mesh_enabled != 0 && g_mesh_is_root == 0;
}

static int skips_pm_wake(uint8_t cmd)
{
    return (cmd >= 52 && cmd <= 54) || (cmd >= 57 && cmd <= 81);
}

int ieee80211_ioctl_process(void *arg)
{
    struct wifi_ioctl_req *req = arg;
    int result = -1;

    if (req == NULL) {
        /* The original logs, then attempts to access the null request. */
        wifi_log(1, 2, 1, "ioctl_process: invalid arg");
        return ESP_ERR_INVALID_ARG;
    }

    uint8_t cmd = req->cmd;
    if (cmd <= WIFI_IOCTL_CMD_MAX) {
        if (req->handler != NULL) {
            if (!mesh_nonroot() || !skips_pm_wake(cmd))
                (void)pm_wake_up();

            /* The handler is reloaded after the wake hook. */
            result = req->handler(req);

            /* The handler may have changed the mesh state or command. */
            if (!mesh_nonroot() || !skips_pm_wake(req->cmd))
                (void)pm_wake_done();
        }
    }

    uint8_t flags = req->flags;
    req->result = result;

    if ((flags & WIFI_IOCTL_F_WAIT) == 0) {
        g_osi_funcs_p->_free(req);
    } else if ((flags & (WIFI_IOCTL_F_POSTED | WIFI_IOCTL_F_WAIT)) ==
               (WIFI_IOCTL_F_POSTED | WIFI_IOCTL_F_WAIT)) {
        if (req->sem != NULL) {
            g_osi_funcs_p->_semphr_give(req->sem);
        } else {
            wifi_log(1, 2, 2, "ioctl_process: wifi thread sem NULL, potential bug, type=%d",
                     (unsigned int)req->cmd);
        }
    }

    return result;
}
