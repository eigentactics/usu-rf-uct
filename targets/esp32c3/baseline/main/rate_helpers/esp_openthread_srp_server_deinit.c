/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

typedef struct otInstance otInstance;
typedef struct otSrpServerHost otSrpServerHost;
typedef void (*otSrpServerServiceUpdateHandler)(
    uint32_t, const otSrpServerHost *, uint32_t, void *);

extern otInstance *esp_openthread_get_instance(void);
extern void otSrpServerSetEnabled(otInstance *, bool);

/* The original tail call forwards a0 even though the API returns void. */
extern uint32_t srp_set_handler_raw(
    otInstance *, otSrpServerServiceUpdateHandler, void *)
    __asm__("otSrpServerSetServiceUpdateHandler");

uint32_t esp_openthread_srp_server_deinit(void)
{
    otSrpServerSetEnabled(esp_openthread_get_instance(), false);
    return srp_set_handler_raw(esp_openthread_get_instance(), 0, 0);
}
