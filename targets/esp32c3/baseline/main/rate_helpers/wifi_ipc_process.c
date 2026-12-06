/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);

typedef int (*ipc_callback_t)(void *);

/*
 * The IPC descriptor at request arg2: the callback, its argument, and a
 * word that, when nonzero, makes an asynchronous request free the
 * argument after the call. Asynchronous (WIFI_IOCTL_IPC_ASYNC) requests
 * own the descriptor and free it too.
 */
struct wifi_ipc_cfg {
    ipc_callback_t fn;               /* +0 */
    void *arg;                       /* +4 */
    uint32_t free_arg;               /* +8 */
};

_Static_assert(offsetof(struct wifi_ipc_cfg, free_arg) == 8, "free_arg");

static void ipc_free(void *ptr)
{
    void (*release)(void *);
    memcpy(&release, &g_osi_funcs_p->_free, sizeof release);
    release(ptr);
}

int wifi_ipc_process(void *arg)
{
    struct wifi_ioctl_req *message = arg;
    struct wifi_ipc_cfg *entry;
    ipc_callback_t callback;
    void *payload;
    int result;

    memcpy(&entry, &message->arg2, sizeof entry);
    if (entry != NULL)
        memcpy(&callback, &entry->fn, sizeof callback);

    if (entry == NULL || callback == NULL) {
        wifi_log(1, 2, 1, "invalid ipc cfg");
        return ESP_ERR_INVALID_ARG;
    }

    memcpy(&payload, &entry->arg, sizeof payload);
    result = callback(payload);

    if (message->arg.u8 == WIFI_IOCTL_IPC_ASYNC) {
        uint32_t flags;

        memcpy(&payload, &entry->arg, sizeof payload);
        if (payload != NULL) {
            memcpy(&flags, &entry->free_arg, sizeof flags);
            if (flags != 0)
                ipc_free(payload);
        }

        ipc_free(entry);
        memset(&message->arg2, 0, sizeof(void *));
    }

    return result;
}
