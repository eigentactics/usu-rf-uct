/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pAPListHead;
extern void *pAPListTral;
extern void *SC_TAG;
extern void **g_osi_funcs_p;
extern uint32_t sc_smartconfig_restart(uint32_t);

typedef void *(*alloc_fn)(size_t, size_t);
typedef uint32_t (*timestamp_fn)(void);
typedef void (*log_fn)(int, const char *, const char *, ...);

static uint32_t __attribute__((used, noinline))
sc_init_sniffer_glob_impl(uint32_t entry_a0)
{
    uint32_t result = entry_a0;
    void *volatile *head_slot = &pAPListHead;

    if (*head_slot == NULL) {
        alloc_fn alloc = (alloc_fn)g_osi_funcs_p[368 / 4];
        void *head = alloc(92, 1);

        result = (uint32_t)(uintptr_t)head;
        *head_slot = head;

        /* The original stores this word before rechecking the head. */
        __asm__ volatile ("sw zero, 88(%0)" : : "r"(head) : "memory");
    }

    void *head = *head_slot;
    if (head != NULL) {
        pAPListTral = head;
        return result;
    }

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        log_fn log_write = (log_fn)osi[332 / 4];
        if (log_write != NULL) {
            const char *tag = SC_TAG;
            uint32_t timestamp = ((timestamp_fn)osi[340 / 4])();

            log_write(1, tag, "E (%d) %s: sc:malloc err:%s,%d\n",
                      (int32_t)timestamp, (const char *)SC_TAG,
                      "sc_init_sniffer_glob", 73);
        }
    }

    return sc_smartconfig_restart(0);
}

uint32_t __attribute__((naked)) sc_init_sniffer_glob(void)
{
    /* When the head already exists, the original leaves a0 unchanged. */
    __asm__("tail sc_init_sniffer_glob_impl");
}
