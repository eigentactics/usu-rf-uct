/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
_Alignas(4) extern uint8_t mesh_nwk_mbox[12];
extern const char *nwk_event_id2str(uint32_t event_id);

typedef int32_t (*queue_send_fn)(void *, const void *, uint32_t);
typedef uint32_t (*queue_pending_fn)(void *);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static const char mesh_tag[] = "mesh";
static const char source_file[] = "mesh_parent.c";
static const char null_args_format[] = "I (%d) %s: %s %u null args\n";
static const char push_failed_format[] =
    "I (%d) %s: %d[nwk]push to nwk q fail, pending[%d], state:%s\n";

static inline uint32_t load_word(const void *address)
{
    uint32_t word;
    __builtin_memcpy(&word, address, sizeof word);
    return word;
}

static inline void *load_nwk_queue(void)
{
    return (void *)(uintptr_t)load_word(mesh_nwk_mbox);
}

static void log_null_args(unsigned line)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    log_write_fn write_log = (log_write_fn)osi[83];
    if (write_log == 0)
        return;

    uint32_t timestamp = ((log_timestamp_fn)osi[85])();
    write_log(3u, mesh_tag, null_args_format,
              (int32_t)timestamp, mesh_tag, source_file, line);
}

uint32_t esp_mesh_push_to_nwk_queue(uint32_t arg)
{
    if (arg == 0) {
        log_null_args(0x20deu);
        return 0x4008u;
    }

    void *queue = load_nwk_queue();
    if (queue == 0) {
        log_null_args(0x20dfu);
        return 0x4008u;
    }

    const void *item = (const void *)(uintptr_t)arg;
    uint32_t event_id = load_word(item);
    void **osi = g_osi_funcs_p;
    queue_send_fn send = (queue_send_fn)osi[event_id == 39u ? 28 : 27];

    if (send(queue, item, 0u) == 1)
        return 0;

    if (g_log_level > 2u) {
        osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn write_log = (log_write_fn)osi[83];
            if (write_log != 0) {
                uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                queue = load_nwk_queue();
                uint32_t pending = 0;
                if (queue != 0)
                    pending = ((queue_pending_fn)g_osi_funcs_p[30])(queue);

                const char *state = nwk_event_id2str(load_word(item));
                write_log(3u, mesh_tag, push_failed_format,
                          (int32_t)timestamp, mesh_tag, 0x20ef,
                          (int32_t)pending, state);
            }
        }
    }

    return 0x400cu;
}
