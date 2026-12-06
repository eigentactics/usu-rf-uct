/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_ps_device_duty;
extern uint8_t s_ps_device_duty_type;
extern uint8_t s_ps_parent_duty;
extern uint8_t s_ps_parent_duty_type;

extern int32_t mesh_ps_set_new_duty(void *, void *, uint8_t *, uint8_t *);
extern int32_t wifi_mesh_event_post(int32_t, const void *, size_t);

/* Preserve the explicit library calls even with built-in optimizations enabled. */
extern void *duty_event_memset(void *, int, size_t) __asm__("memset");
extern void *duty_event_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef const uint8_t *duty_byte_ptr __attribute__((__may_alias__));

uint32_t mesh_nwk_duty_post_event(void *duty, void *peer, void *context,
                                 void *unused)
{
    _Alignas(4) uint8_t peer_event[11] = {0};
    _Alignas(4) uint8_t nwk_event[47];

    (void)unused;
    duty_event_memset(nwk_event, 0, sizeof nwk_event);

    if (duty != NULL) {
        if (mesh_ps_set_new_duty(context, duty, NULL, NULL) == 0) {
            const uint8_t *bytes = duty;

            duty_event_memcpy(peer_event, peer, 6);
            peer_event[6] = bytes[0];
            peer_event[9] = **(const duty_byte_ptr *)(bytes + 4);
            peer_event[10] = **(const duty_byte_ptr *)(bytes + 8);
            peer_event[8] = 1;
            (void)wifi_mesh_event_post(68, peer_event, sizeof peer_event);
        }
    } else {
        uint8_t *value = peer == NULL ? &s_ps_device_duty : &s_ps_parent_duty;
        uint8_t *type = peer == NULL ? &s_ps_device_duty_type
                                     : &s_ps_parent_duty_type;

        if (mesh_ps_set_new_duty(context, NULL, value, type) == 0) {
            nwk_event[6] = (uint8_t)(peer == NULL);
            nwk_event[7] = *value;
            nwk_event[8] = *type;
            (void)wifi_mesh_event_post(63, nwk_event, sizeof nwk_event);
        }
    }

    return 0;
}
