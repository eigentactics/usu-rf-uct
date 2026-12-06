/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_netif_ra_enabled[];
extern uint8_t s_ra_txCount[];
extern uint8_t s_ra_moment_last[];

extern void second_netif_ra_send(void *arg);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void sys_timeout(uint32_t delay, void (*handler)(void *), void *arg);
extern uint32_t generate_random_time(uint32_t base, uint32_t variation);
extern int64_t esp_timer_get_time(void);
extern uint32_t esp_random(void);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

uint32_t notify_lwip_send_ra(uint32_t event)
{
    uint32_t delay;

    if (s_netif_ra_enabled[0] != 1 && event != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Invalid state for sending RA on the second netif\n", timestamp, "OPENTHREAD", "notify_lwip_send_ra", 168);
        return UINT32_MAX;
    }

    for (uintptr_t i = 0; i < 5; ++i) {
        sys_untimeout(second_netif_ra_send, (void *)i);
    }

    switch (event) {
    case 0:
        s_ra_txCount[0] = 0;
        s_netif_ra_enabled[0] = 1;
        delay = generate_random_time(10000, 2000);
        break;

    case 1:
        s_ra_txCount[0] = 0;
        delay = generate_random_time(10000, 2000);
        break;

    case 3:
        s_ra_txCount[0] = 0;
        delay = generate_random_time(750, 250);
        break;

    case 4: {
        uint32_t now = (uint32_t)esp_timer_get_time();
        uint32_t last = (uint32_t)s_ra_moment_last[0]
                      | ((uint32_t)s_ra_moment_last[1] << 8)
                      | ((uint32_t)s_ra_moment_last[2] << 16)
                      | ((uint32_t)s_ra_moment_last[3] << 24);

        delay = 500;
        if (now - last > UINT32_C(0x7a507)) {
            delay = esp_random() % 500u;
        }
        break;
    }

    default: {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Invalid state to notify lwip to send RA\n", timestamp, "OPENTHREAD");
        return UINT32_MAX;
    }
    }

    sys_timeout(delay, second_netif_ra_send, (void *)(uintptr_t)event);
    return 0;
}
