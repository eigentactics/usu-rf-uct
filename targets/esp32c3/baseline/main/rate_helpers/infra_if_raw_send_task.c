/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct raw_pcb;
struct pbuf;
struct ip_addr;

extern int8_t raw_sendto(struct raw_pcb *, struct pbuf *,
                         const struct ip_addr *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t infra_if_raw_send_task(uint32_t arg)
{
    const unsigned char *ctx = (const unsigned char *)(uintptr_t)arg;
    struct pbuf *p = (struct pbuf *)(uintptr_t)load_le32(ctx + 24);
    struct raw_pcb *pcb = (struct raw_pcb *)(uintptr_t)load_le32(ctx + 28);

    if (raw_sendto(pcb, p, (const struct ip_addr *)ctx) == 0)
        return 0;

    uint32_t timestamp = esp_log_timestamp();
    esp_log(2, "OPENTHREAD", "W (%lu) %s: Failed to send ND6 message\n", timestamp, "OPENTHREAD");
    return UINT32_MAX;
}
