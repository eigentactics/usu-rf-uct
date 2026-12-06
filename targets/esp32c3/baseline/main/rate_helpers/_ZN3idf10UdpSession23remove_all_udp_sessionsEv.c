/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t _ZN3idf10UdpSession14s_session_listE[];
extern void _ZN3idf10UdpSession5CloseEv(void *session);

uint32_t _ZN3idf10UdpSession23remove_all_udp_sessionsEv(void)
{
    for (;;) {
        uint32_t head;
        memcpy(&head, _ZN3idf10UdpSession14s_session_listE, sizeof head);
        if (head == 0)
            return 0;

        _ZN3idf10UdpSession5CloseEv((void *)(uintptr_t)head);
    }
}
