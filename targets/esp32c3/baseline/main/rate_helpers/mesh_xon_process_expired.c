/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_packet_lifetime;
extern void **g_osi_funcs_p;

typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef int64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_clock_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static uint32_t mesh_load_word(const unsigned char *p)
{
    return *(const volatile mesh_word *)p;
}

uint32_t mesh_xon_process_expired(void *entry, void *expired,
                                  uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (!entry || !expired) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi && osi[83]) {
                static const char tag[] = "mesh";
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t stamp = ((mesh_log_clock_fn)osi[85])();
                log(3u, tag, "I (%d) %s: %s %u null args\n", stamp, tag,
                    "mesh_schedule.c",
                    entry ? 0xa84u : 0xa83u);
            }
        }
        return 0x4008u;
    }

    const unsigned char *p = entry;
    volatile mesh_word *result = expired;
    uint32_t flags = mesh_load_word(p + 40);
    *result = 0;
    if ((flags & 1u) == 0)
        return 0;

    uint64_t now = (uint64_t)((mesh_clock_fn)g_osi_funcs_p[66])();
    uint32_t now_hi = (uint32_t)(now >> 32);
    uint32_t saved_hi = mesh_load_word(p + 28);
    int earlier = (now_hi ^ UINT32_C(0x80000000)) <
                  (saved_hi ^ UINT32_C(0x80000000));
    if (now_hi == saved_hi)
        earlier = (uint32_t)now < mesh_load_word(p + 24);

    now = (uint64_t)((mesh_clock_fn)g_osi_funcs_p[66])();
    uint32_t saved_lo = mesh_load_word(p + 24);
    saved_hi = mesh_load_word(p + 28);

    uint64_t elapsed;
    if (earlier)
        /* Retail complements only the low word before adding (hi:~lo + 1), so this
         * is now + hi:0 + 2^32 - lo, not now + hi:lo - lo. */
        elapsed = now + (((uint64_t)saved_hi << 32) | (uint32_t)~saved_lo) + 1u;
    else
        elapsed = now - (((uint64_t)saved_hi << 32) | saved_lo);

    uint32_t lifetime = g_mesh_packet_lifetime;
    if ((elapsed >> 63) == 0 && (elapsed >> 10) > lifetime)
        *result = 1;

    return 0;
}
