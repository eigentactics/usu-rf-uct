/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_timer_info[64];
extern void mesh_free(void *, const char *, int);

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef void (*timer_handler_fn)(void *);
typedef timer_handler_fn timer_handler_slot __attribute__((__may_alias__));

static const char timer_log_tag[] = "mesh";
static const char timer_process_name[] = "mesh_timer_do_process";

static log_write_fn timer_get_logger(void ***table_out)
{
    if (g_log_level <= 2)
        return 0;

    void **table = g_osi_funcs_p;
    if (!table)
        return 0;

    *table_out = table;
    return (log_write_fn)table[83];
}

uint32_t mesh_timer_do_process(void *arg, void *unused,
                               uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (!arg) {
        void **table;
        log_write_fn log = timer_get_logger(&table);
        if (log) {
            uint32_t timestamp = ((log_timestamp_fn)table[85])();
            log(3, timer_log_tag, "I (%d) %s: %s %u null args\n",
                (int32_t)timestamp, timer_log_tag, "mesh_timer.c", 97u);
        }
        return 0x4008u;
    }

    uint8_t id = *(const uint8_t *)arg;
    uintptr_t base = (uintptr_t)mesh_timer_info;
    uint8_t index = id;
    uintptr_t entry = base + 8u * index;

    if (*(const uint8_t *)entry == id) {
        if (index > 8u) {
            void **table;
            log_write_fn log = timer_get_logger(&table);
            if (log) {
                uint32_t timestamp = ((log_timestamp_fn)table[85])();
                log(3, timer_log_tag,
                    "I (%d) %s: no timer handle, timer_index:%d\n",
                    (int32_t)timestamp, timer_log_tag, (int)index);
            }
            goto release;
        }
    } else {
        /* The scan address advances independently of the byte-sized index. */
        uintptr_t scan = base;
        index = 0;
        while (*(const uint8_t *)scan != id) {
            scan += 8u;
            ++index;
        }
        entry = base + 8u * index;
    }

    {
        timer_handler_fn handler = *(const timer_handler_slot *)(entry + 4u);
        if (handler)
            handler(arg);
    }

release:
    mesh_free(arg, timer_process_name, 116);
    return 0;
}
