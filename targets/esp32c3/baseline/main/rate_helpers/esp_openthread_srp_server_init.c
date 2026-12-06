/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

typedef struct otInstance otInstance;
typedef struct otSrpServerHost otSrpServerHost;

typedef void (*SrpUpdateHandler)(uint32_t, const otSrpServerHost *,
                                 uint32_t, void *);

extern otInstance *esp_openthread_get_instance(void);
extern void otSrpServerSetEnabled(otInstance *, bool);
extern void handle_service_update(uint32_t, const otSrpServerHost *,
                                  uint32_t, void *);

/* The original tail call exposes the callee's outgoing a0 as the result. */
extern uint32_t otSrpServerSetServiceUpdateHandler(otInstance *,
                                                  SrpUpdateHandler, void *);

uint32_t esp_openthread_srp_server_init(void)
{
    otInstance *instance = esp_openthread_get_instance();
    otSrpServerSetEnabled(instance, true);

    instance = esp_openthread_get_instance();
    return otSrpServerSetServiceUpdateHandler(instance, handle_service_update,
                                             (void *)0);
}
