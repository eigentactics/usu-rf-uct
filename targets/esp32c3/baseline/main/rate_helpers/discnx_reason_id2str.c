/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;

_Alignas(4) static const char reason_strings[] =
    "auth expire\0\0\0\0\0"             /* 0x000 */
    "too many\0\0\0\0"                  /* 0x010 */
    "cyclic\0\0"                        /* 0x01c */
    "idle\0\0\0\0"                      /* 0x024 */
    "leaf\0\0\0\0"                      /* 0x02c */
    "different id\0\0\0\0"              /* 0x034 */
    "root conflict\0\0\0"               /* 0x044 */
    "beacon timeout\0\0"                /* 0x054 */
    "parent stopped\0\0"                /* 0x064 */
    "scan fail\0\0\0"                   /* 0x074 */
    "ie unknown\0\0"                    /* 0x080 */
    "waive root\0\0"                    /* 0x08c */
    "assoc leave\0"                     /* 0x098 */
    "no parent found\0"                 /* 0x0a4 */
    "parent worse\0\0\0\0"              /* 0x0b4 */
    "empty password\0\0"                /* 0x0c4 */
    "router unencrypted\0\0"           /* 0x0d4 */
    "parent unencrypted\0\0"           /* 0x0e8 */
    "non-authenticated STA\0\0\0"       /* 0x0fc */
    "handshake timeout\0\0\0"          /* 0x114 */
    "MIC failure\0"                     /* 0x128 */
    "4-way handshake timeout\0"        /* 0x134 */
    "disassoc due to inactivity";      /* 0x14c */

uint32_t discnx_reason_id2str(uint32_t reason)
{
    unsigned offset;

    switch (reason) {
    case 1:   offset = 0x0a4; break;
    case 2:   offset = 0x000; break;
    case 4:   offset = 0x14c; break;
    case 5:   offset = 0x010; break;
    case 6:   offset = 0x0fc; break;
    case 8:   offset = 0x098; break;
    case 14:  offset = 0x128; break;
    case 15:  offset = 0x134; break;
    case 100: offset = 0x01c; break;
    case 101: offset = 0x024; break;
    case 102: offset = 0x02c; break;
    case 103: offset = 0x034; break;
    case 104: offset = 0x044; break;
    case 105: offset = 0x064; break;
    case 106: offset = 0x074; break;
    case 107: offset = 0x080; break;
    case 108: offset = 0x08c; break;
    case 109: offset = 0x0b4; break;
    case 110: offset = 0x0c4; break;
    case 111:
        /* The original reads only the low byte of this symbol. */
        offset = *(const volatile unsigned char *)&g_mesh_is_root
                     ? 0x0d4 : 0x0e8;
        break;
    case 200: offset = 0x054; break;
    case 204: offset = 0x114; break;
    default:  offset = 0x00c; break;
    }

    return (uint32_t)(uintptr_t)(reason_strings + offset);
}
