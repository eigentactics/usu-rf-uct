/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void (*g_wdev_record_t1t4_cb)(void *, uint32_t);
extern void (*g_wdev_record_t2t3_cb)(void *, uint32_t);
extern void (*g_wdev_set_t1t4_cb)(void *);

void wdev_ftm_set_callbacks(void *record_t1t4, void *record_t2t3,
                            void *set_t1t4)
{
    g_wdev_record_t1t4_cb = (void (*)(void *, uint32_t))record_t1t4;
    g_wdev_record_t2t3_cb = (void (*)(void *, uint32_t))record_t2t3;
    g_wdev_set_t1t4_cb = (void (*)(void *))set_t1t4;
}
