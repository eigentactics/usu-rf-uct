/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char ke_env[];

/* Declare the tested or forwarded results as raw RV32 a0 values. */
extern uint32_t r_ke_event_clear(uint32_t events);
extern uint32_t r_ke_time_past(uint32_t time);
extern void r_rwip_timer_10ms_set(uint32_t time);
extern void *r_co_list_pop_front(void *list);
extern void r_ke_msg_send_basic(uint16_t id, uint16_t dest, uint16_t src);
extern void r_ke_free(void *ptr);

static uint32_t load_u32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint32_t r_ke_timer_schedule(void)
{
    unsigned char *const list = ke_env + 0x10;

    for (;;) {
        uint32_t clear_result = r_ke_event_clear(4);
        unsigned char *head;
        memcpy(&head, list, sizeof head);
        if (head == 0)
            return clear_result;

        if (r_ke_time_past(load_u32(head + 8) - UINT32_C(1)) == 0) {
            r_rwip_timer_10ms_set(load_u32(head + 8));
            if (r_ke_time_past(load_u32(head + 8)) == 0)
                return 0;
            r_rwip_timer_10ms_set(UINT32_MAX);
        }

        unsigned char *timer = r_co_list_pop_front(list);
        uint16_t dest = load_u16(timer + 6);
        uint16_t id = load_u16(timer + 4);
        r_ke_msg_send_basic(id, dest, 255);
        r_ke_free(timer);
    }
}
