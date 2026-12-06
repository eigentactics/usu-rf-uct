/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t mbox_word_t __attribute__((__may_alias__));
typedef void (*mbox_release_fn)(void *);
typedef uint32_t (*mbox_timestamp_fn)(void);
typedef void (*mbox_log_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_free_mbox(uint32_t address)
{
    if (address == 0) {
        if (g_log_level > 2u) {
            void **ops = g_osi_funcs_p;
            if (ops != 0) {
                mbox_log_fn log = (mbox_log_fn)ops[83];
                if (log != 0) {
                    static const char tag[] = "mesh";
                    int timestamp = (int)((mbox_timestamp_fn)ops[85])();
                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        timestamp, tag, "mesh_utilities.c", 122u);
                }
            }
        }
        return 0x4008u;
    }

    volatile mbox_word_t *words = (volatile mbox_word_t *)(uintptr_t)address;
    volatile unsigned char *bytes = (volatile unsigned char *)words;
    uint32_t handle = words[0];

    if (handle != 0) {
        ((mbox_release_fn)g_osi_funcs_p[24])((void *)(uintptr_t)handle);
        words[0] = 0;
    }

    if ((bytes[8] & 1u) != 0) {
        handle = words[1];
        if (handle != 0) {
            ((mbox_release_fn)g_osi_funcs_p[20])((void *)(uintptr_t)handle);
            words[1] = 0;
        }
    }

    return 0;
}
