/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

_Alignas(4) static const char duty_type_strings[] =
    "request\0"
    "request|master\0\0"
    "suggest\0"
    "suggest|master\0\0"
    "demand\0\0"
    "demand|master\0\0\0"
    "accept\0\0"
    "alternate\0\0\0"
    "dictate\0"
    "reject\0\0"
    "request|demand";

_Alignas(4) static const char unknown_duty_type[] = "unknown";

uint32_t dutytype2str(uint32_t type)
{
    unsigned offset;

    switch (type) {
    case 1:   offset = 0x00; break;
    case 2:   offset = 0x18; break;
    case 4:   offset = 0x30; break;
    case 5:   offset = 0x6c; break;
    case 8:   offset = 0x48; break;
    case 16:  offset = 0x50; break;
    case 32:  offset = 0x5c; break;
    case 64:  offset = 0x64; break;
    case 129: offset = 0x08; break;
    case 130: offset = 0x20; break;
    case 132: offset = 0x38; break;
    default:  return (uint32_t)(uintptr_t)unknown_duty_type;
    }

    return (uint32_t)(uintptr_t)(duty_type_strings + offset);
}
