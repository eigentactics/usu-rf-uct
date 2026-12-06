/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct IcmpSession;

extern struct IcmpSession *_ZN3idf11IcmpSession19s_icmp_session_listE;
extern void _ZN3idf11IcmpSession5CloseEv(struct IcmpSession *session);

uint32_t _ZN3idf11IcmpSession24remove_all_icmp_sessionsEv(void)
{
    for (;;) {
        struct IcmpSession *head = _ZN3idf11IcmpSession19s_icmp_session_listE;
        if (head == 0)
            return 0;

        _ZN3idf11IcmpSession5CloseEv(head);
    }
}
