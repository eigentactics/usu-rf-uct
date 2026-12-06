/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
    bool link_security_enabled;
    uint8_t priority;
} message_settings_t;

extern void *esp_openthread_get_instance(void);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern void esp_openthread_task_switching_lock_release(void);

extern uint8_t pbuf_free(void *p);
extern uint16_t pbuf_copy_partial(const void *p, void *dst,
                                  uint16_t length, uint16_t offset);
extern void *otUdpNewMessage(void *instance, const message_settings_t *settings);
extern int otMessageAppend(void *message, const void *data, uint16_t length);
extern void otMessageFree(void *message);
extern void otPlatInfraIfDhcp6PdClientHandleReceived(void *instance,
                                                    void *message,
                                                    uint32_t if_index);

static uint16_t pbuf_total_length(const void *p)
{
    const unsigned char *bytes = p;
    return (uint16_t)((uint16_t)bytes[8] | ((uint16_t)bytes[9] << 8));
}

uint32_t _ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt(
    uint32_t arg, uint32_t pcb, uint32_t pbuf, uint32_t addr, uint32_t port)
{
    (void)arg;
    (void)addr;

    void *instance = esp_openthread_get_instance();
    const message_settings_t settings = {false, 1};

    if (pbuf == 0)
        return (uint32_t)(uintptr_t)instance;

    void *p = (void *)(uintptr_t)pbuf;
    if (port != 547)
        return pbuf_free(p);

    uint16_t length = pbuf_total_length(p);
    if (length == 0)
        return pbuf_free(p);

    void *data = malloc(length);
    void *message = NULL;
    int error_line;

    if (data == NULL) {
        error_line = 300;
    } else {
        pbuf_copy_partial(p, data, length, 0);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        message = otUdpNewMessage(instance, &settings);

        if (message == NULL) {
            error_line = 305;
        } else if (otMessageAppend(message, data, pbuf_total_length(p)) != 0) {
            error_line = 306;
        } else {
            const unsigned char *pcb_bytes = (const void *)(uintptr_t)pcb;
            otPlatInfraIfDhcp6PdClientHandleReceived(instance, message,
                                                   pcb_bytes[48]);
            esp_openthread_task_switching_lock_release();
            free(data);
            return pbuf_free(p);
        }
    }

    esp_log(1, "OPENTHREAD", (error_line == 300 ? "E (%lu) %s: %s(%d): Failed to allocate buffer\n" : error_line == 305 ? "E (%lu) %s: %s(%d): Failed to allocate otMessage\n" : "E (%lu) %s: %s(%d): Failed to append to message\n"), esp_log_timestamp(), "OPENTHREAD", "dhcp6_pd_recv_cb", error_line);
    esp_log(1, "OPENTHREAD", "E (%lu) %s: Finished dhcp6_pd_recv_cb with some errors\n", esp_log_timestamp(), "OPENTHREAD");

    if (data != NULL)
        free(data);
    if (message != NULL)
        otMessageFree(message);

    return pbuf_free(p);
}
