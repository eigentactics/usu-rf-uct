/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const char *s_meshcop_instance_name;

extern void *esp_openthread_get_instance(void);
extern uint32_t otBorderAgentEphemeralKeyGetState(void *instance);
extern const char *otBorderAgentEphemeralKeyStateToString(uint32_t state);
extern uint32_t esp_openthread_publish_meshcope_mdns(const char *instance_name);
extern uint32_t esp_openthread_remove_meshcope_mdns(void);
extern uint32_t esp_log_timestamp(void);

/* Capture the RV32 a0 value forwarded by the original tail call. */
extern uint32_t esp_log(uint32_t level, const char *tag, const char *format, ...);

uint32_t esp_openthread_border_ephemeralkey_callback(void)
{
    void *instance = esp_openthread_get_instance();
    uint32_t state = otBorderAgentEphemeralKeyGetState(instance);

    if (state == 2)
        return esp_openthread_publish_meshcope_mdns(s_meshcop_instance_name);

    if (state == 1)
        return esp_openthread_remove_meshcope_mdns();

    uint32_t timestamp = esp_log_timestamp();
    const char *state_name = otBorderAgentEphemeralKeyStateToString(state);
    const char *tag = "OPENTHREAD"; /* Retail .LC0. */

    /* Retail: esp_log(2, .LC0, .LC4, timestamp, .LC0, state name). */
    return esp_log(2, tag, "W (%lu) %s: EphemeralKeyState changed: %s\n", timestamp, tag, state_name);
}
