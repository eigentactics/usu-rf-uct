/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint32_t words[4];
    uint8_t zone;
} mld_ipv6_addr_t;

/* Keep the original external calls, including the fixed-size copies. */
extern void *mld_copy(void *, const void *, size_t) __asm__("memcpy");
extern int32_t esp_openthread_multicast_listener_add(
    const mld_ipv6_addr_t *, const mld_ipv6_addr_t *, uint32_t);
extern int32_t esp_openthread_multicast_listener_remove(
    const mld_ipv6_addr_t *, const mld_ipv6_addr_t *, uint32_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

/* Retail .LC0. */
static const char mld_log_tag[] = "OPENTHREAD";

uint32_t handle_mldv2_input(uint32_t ip6_header, uint32_t report,
                           uint32_t length, uint32_t listener_arg)
{
    if (length < 8u)
        return 0;

    const uint8_t *header = (const uint8_t *)(uintptr_t)report;
    const uint16_t record_count =
        (uint16_t)(((uint32_t)header[6] << 8) | header[7]);
    uintptr_t record_addr = (uintptr_t)report + 8u;
    uint16_t remaining = (uint16_t)(length - 8u);
    mld_ipv6_addr_t source;
    mld_ipv6_addr_t group;

    mld_copy(source.words, (const void *)((uintptr_t)ip6_header + 8u), 16u);
    source.zone = 0;

    for (uint16_t i = 0; remaining >= 20u && i < record_count; ++i) {
        const uint8_t *record = (const uint8_t *)record_addr;
        const unsigned int type = record[0];
        const unsigned int sources_nonzero = record[2] | record[3];

        if (sources_nonzero == 0u && (type == 4u || type == 3u)) {
            mld_copy(group.words, record + 4, 16u);
            group.zone = 0;

            int32_t result;
            if (type == 4u) {
                result = esp_openthread_multicast_listener_add(
                    &group, &source, listener_arg);
            } else {
                result = esp_openthread_multicast_listener_remove(
                    &group, &source, listener_arg);
            }

            if (result != 0) {
                uint32_t timestamp = esp_log_timestamp();
                /* Retail: esp_log(1, .LC0, add ? .LC1 : .LC2, timestamp, .LC0). */
                esp_log(1, mld_log_tag,
                        type == 4u ? "E (%lu) %s: Failed to add backbone multicast listener\n"
                                   : "E (%lu) %s: Failed to remove backbone multicast listener\n",
                        timestamp, mld_log_tag);
            }
        } else {
            uint32_t timestamp = esp_log_timestamp();
            int logged_type = record[0];
            /* Retail: esp_log(2, .LC0, .LC3, timestamp, .LC0, record[0]). */
            esp_log(2, mld_log_tag, "W (%lu) %s: Dropping unsupported mldv2 record of type %d\n",
                    timestamp, mld_log_tag, logged_type);
        }

        unsigned int stride = 4u * (5u + record[1]);
        record_addr += stride;
        remaining = (uint16_t)(remaining - stride);
    }

    return 0;
}
