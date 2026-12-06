/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern const char *opt_type2str(uint8_t type);
extern uint32_t esp_mesh_copy_mgmt_announce(void *, void *, void *);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_log_tag[] = "mesh";
static const char mesh_source_file[] = "mesh_main.c";
static const char not_started_fmt[] =
    "I (%d) %s: mesh is not started\n";
static const char null_args_fmt[] =
    "I (%d) %s: %s %u null args\n";
static const char queue_error_fmt[] =
    "E (%d) %s: [%s,%d] pandora\n\n";
static const char request_fmt[] =
    "I (%d) %s: <%s>receive request, len:%d, val:%p from "
    "%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char ack_fmt[] =
    "I (%d) %s: <%s>receive ack, from "
    "%02x:%02x:%02x:%02x:%02x:%02x, len:%d\n";
static const char depth_fmt[] =
    "W (%d) %s: [%s,%d] discard %s due to depth:%d>=[max layer:%d]"
    "from child:%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char discard_fmt[] =
    "W (%d) %s: [%s,%d] <%s>discard, len:%d, "
    "from child:%02x:%02x:%02x:%02x:%02x:%02x, "
    "src:%02x:%02x:%02x:%02x:%02x:%02x\n";

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static int option_length(const uint8_t *opt)
{
    return (int)opt[1] | ((int)opt[2] << 8);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static mesh_log_fn mesh_get_logger(void ***table)
{
    *table = g_osi_funcs_p;
    return *table ? (mesh_log_fn)(*table)[83] : (mesh_log_fn)0;
}

static uint32_t mesh_get_timestamp(void **table)
{
    return ((mesh_timestamp_fn)table[85])();
}

static void log_queue_error(int line)
{
    void **table;
    mesh_log_fn log = mesh_get_logger(&table);

    if (log) {
        uint32_t time = mesh_get_timestamp(table);
        log(1, mesh_log_tag, queue_error_fmt, time, mesh_log_tag,
            mesh_source_file, line);
    }
}

uint32_t mesh_process_mgmt_routing_table(void *option, void *value,
                                        uint32_t source_addr,
                                        uint32_t child_addr)
{
    const uint32_t log_level = g_log_level;
    uint8_t *opt = option;
    uint8_t *val = value;
    const uint8_t *src = (const uint8_t *)(uintptr_t)source_addr;
    const uint8_t *child = (const uint8_t *)(uintptr_t)child_addr;
    void **table;
    mesh_log_fn log;
    _Alignas(4) uint8_t event[184];

    /* Keep the original out-of-line memory calls. */
    void *(*volatile zero_memory)(void *, int, size_t) = memset;
    void *(*volatile copy_memory)(void *, const void *, size_t) = memcpy;

    if (!g_is_mesh_started) {
        if (log_level > 2 && (log = mesh_get_logger(&table)) != 0) {
            uint32_t time = mesh_get_timestamp(table);
            log(3, mesh_log_tag, not_started_fmt, time, mesh_log_tag);
        }
        return 0x4004u;
    }

    if (!opt) {
        if (log_level > 2 && (log = mesh_get_logger(&table)) != 0) {
            uint32_t time = mesh_get_timestamp(table);
            log(3, mesh_log_tag, null_args_fmt, time, mesh_log_tag,
                mesh_source_file, 1368u);
        }
        return 0x4008u;
    }

    zero_memory(event, 0, sizeof event);

    if (option_length(opt) == 0) {
        if (log_level > 2 && (log = mesh_get_logger(&table)) != 0) {
            uint32_t time = mesh_get_timestamp(table);
            const char *type = opt_type2str(opt[0]);
            log(3, mesh_log_tag, request_fmt, time, mesh_log_tag, type,
                option_length(opt), value, MAC_ARGS(src));
        }

        store_le32(event, 19);
        event[4] = 1;
        event[6] = 0;
        event[16] = 1;
        copy_memory(event + 10, src, 6);
        if (esp_mesh_push_to_nwk_queue(event, 0) != 0)
            log_queue_error(1381);
        return 0x4015u;
    }

    if (log_level > 2 && (log = mesh_get_logger(&table)) != 0) {
        uint32_t time = mesh_get_timestamp(table);
        const char *type = opt_type2str(opt[0]);
        log(3, mesh_log_tag, ack_fmt, time, mesh_log_tag, type,
            MAC_ARGS(src), option_length(opt));
    }

    if (!val)
        return 0x4015u;

    if (val[0] >= g_mesh_max_layer) {
        log = mesh_get_logger(&table);
        if (log) {
            uint32_t time = mesh_get_timestamp(table);
            const char *type = opt_type2str(opt[0]);
            log(2, mesh_log_tag, depth_fmt, time, mesh_log_tag,
                mesh_source_file, 1392, type, (int)val[0],
                (int)g_mesh_max_layer, MAC_ARGS(child));
        }
        return 0x4015u;
    }

    _Alignas(4) uint8_t announce[177];

    zero_memory(announce, 0, sizeof announce);
    if (esp_mesh_copy_mgmt_announce(opt, val, announce) == 0) {
        store_le32(event, 19);
        store_le32(announce + 4, (uint32_t)option_length(opt));
        copy_memory(announce + 8, src, 6);
        copy_memory(announce + 14, child, 6);
        copy_memory(event + 6, announce, sizeof announce);
        if (esp_mesh_push_to_nwk_queue(event, 0) != 0)
            log_queue_error(1405);
    } else {
        log = mesh_get_logger(&table);
        if (log) {
            uint32_t time = mesh_get_timestamp(table);
            const char *type = opt_type2str(opt[0]);
            log(2, mesh_log_tag, discard_fmt, time, mesh_log_tag,
                mesh_source_file, 1407, type, option_length(opt),
                MAC_ARGS(child), MAC_ARGS(src));
        }
    }

    return 0x4015u;
}
