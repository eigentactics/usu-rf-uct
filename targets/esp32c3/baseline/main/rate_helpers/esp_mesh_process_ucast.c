/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_conn[712];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint32_t mesh_xseqno;
extern void *mesh_conn_mutex;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern void esp_mesh_lookup_route(const void *, int8_t *, void *);
extern void esp_mesh_get_parent_bssid(void *);
extern uint32_t esp_mesh_available_txupQ_num(const void *, uint32_t);
extern uint32_t esp_mesh_send_block_start(uint32_t, uint32_t, void *, uint32_t);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_process_options(void *);
extern uint32_t esp_mesh_delivery_toSelf(void *);
extern uint32_t esp_mesh_delivery_toDS(void *);
extern uint32_t esp_mesh_push_to_tx_queue(void *, uint32_t);

/* Use the library entry points even for fixed-length copies and compares. */
extern void *ucast_copy(void *, const void *, size_t) __asm__("memcpy");
extern int ucast_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_query_fn)(void);
typedef uint32_t (*mesh_timeout_fn)(uint32_t);

enum {
    MESH_NOT_STARTED = 0x4004,
    MESH_BAD_ARGUMENT = 0x4008,
    MESH_NO_ROUTE = 0x400f,
    MESH_NO_WINDOW = 0x4012
};

#define FLAG_TO_ROOT    UINT32_C(0x00400000)
#define FLAG_OPTION_23  UINT32_C(0x00800000)
#define FLAG_OPTION_24  UINT32_C(0x01000000)
#define WARN_FLAGS_MASK UINT32_C(0x0100c000)
#define SEQ_RESERVED    UINT32_C(0x0fffffff)

#define ADDR_FMT "%02x:%02x:%02x:%02x:%02x:%02x"
#define WARN_PREFIX "W (%d) %s: [%s,%d] "
#define WARN_SUFFIX "xseqno:%d, len:%d, " ADDR_FMT "-->" ADDR_FMT \
                    ", %s[TA]" ADDR_FMT "\n"

static const char log_names[] = "mesh_main.c\0mesh";
static const char process_name[] = "esp_mesh_process_ucast";
static const char xmitter[] = "xmitter";
static const char forward[] = "forward";

static const char warn_child[] =
    WARN_PREFIX "<MESH_ERR_NO_ROUTE_FOUND>to child, discard, " WARN_SUFFIX;
static const char warn_root_no_route[] =
    WARN_PREFIX "<MESH_ERR_NO_ROUTE_FOUND>root, no route, discard, " WARN_SUFFIX;
static const char warn_root_dst[] =
    WARN_PREFIX "[ucast]invalid dst to root, " WARN_SUFFIX;
static const char warn_root_discard[] =
    WARN_PREFIX "<MESH_ERR_NO_ROUTE_FOUND>root, discard, " WARN_SUFFIX;

#define LOG_TAG (log_names + sizeof("mesh_main.c"))

static uint16_t read16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t read32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void write32(uint8_t *p, uint32_t x)
{
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
    p[2] = (uint8_t)(x >> 16);
    p[3] = (uint8_t)(x >> 24);
}

static int mesh_is_root_byte(void)
{
    return ((const uint8_t *)&g_mesh_is_root)[0] != 0;
}

static mesh_log_fn mesh_logger(void **osi)
{
    return osi ? (mesh_log_fn)osi[83] : (mesh_log_fn)0;
}

static uint32_t mesh_log_time(void **osi)
{
    return ((mesh_query_fn)osi[85])();
}

static void log_entry_error(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    mesh_log_fn log = mesh_logger(osi);
    if (!log)
        return;

    int time = (int)mesh_log_time(osi);
    if (line == 0)
        log(3, LOG_TAG, "I (%d) %s: mesh is not started\n", time, LOG_TAG);
    else
        log(3, LOG_TAG, "I (%d) %s: %s %u null args\n",
            time, LOG_TAG, log_names, line);
}

static void log_block_failure(const uint8_t *packet)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    mesh_log_fn log = mesh_logger(osi);
    if (log) {
        int time = (int)mesh_log_time(osi);
        int seq = (int)read32(packet + 38);
        log(3, LOG_TAG, "I (%d) %s: %d[block]start fail, no window for xsenqo:%d\n",
            time, LOG_TAG, 1023, seq);
    }
}

static void log_queue_not_started(void)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    mesh_log_fn log = mesh_logger(osi);
    if (log) {
        int time = (int)mesh_log_time(osi);
        int heap = (int)((mesh_query_fn)g_osi_funcs_p[46])();
        log(3, LOG_TAG, "I (%d) %s: %d[ucast]mesh isn't started, heap:%d\n",
            time, LOG_TAG, 1032, heap);
    }
}

static void log_route_warning(const uint8_t *desc, const uint8_t *packet,
                              const char *format, int line)
{
    void **osi = g_osi_funcs_p;
    mesh_log_fn log = mesh_logger(osi);
    if (!log)
        return;

    int time = (int)mesh_log_time(osi);
    int seq = (int)read32(packet + 38);
    int len = read16(desc + 4);
    unsigned dst[6], src[6];
    for (unsigned i = 0; i < 6; ++i) {
        dst[i] = packet[22 + i];
        src[i] = packet[28 + i];
    }

    const char *origin = esp_mesh_match_self(desc + 12) ? xmitter : forward;
    log(2, LOG_TAG, format, time, LOG_TAG, log_names, line, seq, len,
        src[0], src[1], src[2], src[3], src[4], src[5],
        dst[0], dst[1], dst[2], dst[3], dst[4], dst[5], origin,
        (unsigned)desc[12], (unsigned)desc[13], (unsigned)desc[14],
        (unsigned)desc[15], (unsigned)desc[16], (unsigned)desc[17]);
}

static uint32_t discard_no_route(const uint8_t *desc, const uint8_t *packet,
                                 uint32_t flags, const char *format, int line)
{
    if ((flags & WARN_FLAGS_MASK) == FLAG_OPTION_24) {
        uint32_t seq = read32(packet + 38);
        if (seq != 0 && seq != SEQ_RESERVED)
            log_route_warning(desc, packet, format, line);
    }
    return MESH_NO_ROUTE;
}

static int valid_child(int index)
{
    return index >= 0 && index < g_mesh_ext_cfg[189];
}

static void set_parent(uint8_t *desc)
{
    desc[18] = 0;
    esp_mesh_get_parent_bssid(desc + 6);
}

static uint32_t option_bytes(const uint8_t *packet)
{
    return 4u * packet[15] - (g_mesh_topology ? 33u : 28u);
}

uint32_t esp_mesh_process_ucast(void *entry, void *unused,
                                uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    uint8_t *desc = entry;
    int parent_fallback = 0;

    if (!g_is_mesh_started) {
        log_entry_error(0);
        return MESH_NOT_STARTED;
    }
    if (!desc) {
        log_entry_error(902);
        return MESH_BAD_ARGUMENT;
    }

    uint8_t *packet = (uint8_t *)(uintptr_t)read32(desc);
    if (!packet) {
        log_entry_error(903);
        return MESH_BAD_ARGUMENT;
    }

    if (packet[14] & 0x20u) {
        set_parent(desc);
    } else {
        const unsigned direction = desc[18];
        const int explicit_route = direction == 1 || (read32(desc + 40) & 1u);

        if (explicit_route || direction == 0) {
            int8_t direct;
            _Alignas(4) uint8_t indirect[16];

            mesh_mutex_lock(mesh_conn_mutex, process_name,
                            explicit_route ? 921u : 973u);
            esp_mesh_lookup_route(packet + 22, &direct, indirect);

            int first = direct;
            if (valid_child(first) ||
                (valid_child((int8_t)indirect[0]) &&
                 read16(indirect + 2) != UINT16_MAX)) {
                desc[18] = 1;
                if (valid_child(first))
                    ucast_copy(desc + 6, g_mesh_conn + 64 * first, 6);

                int second = (int8_t)indirect[0];
                if (valid_child(second) && read16(indirect + 2) != UINT16_MAX)
                    ucast_copy(desc + 6, g_mesh_conn + 64 * second, 6);

                mesh_mutex_unlock(mesh_conn_mutex, process_name,
                                  explicit_route ? 941u : 994u);
            } else {
                mesh_mutex_unlock(mesh_conn_mutex, process_name,
                                  explicit_route ? 943u : 996u);
                if (!explicit_route)
                    return discard_no_route(desc, packet, read32(packet + 18),
                                            warn_child, 1001);

                if ((packet[14] & 0x10u) ||
                    (mesh_is_root_byte() && (read32(packet + 18) & FLAG_TO_ROOT)))
                    return MESH_NO_ROUTE;

                parent_fallback = 1;
                set_parent(desc);
            }
        }
    }

    if ((read32(desc + 40) & 1u) &&
        (read32(packet + 18) & FLAG_OPTION_24) && desc[18] == 0) {
        volatile uint32_t *seq_counter = &mesh_xseqno;
        uint32_t next = *seq_counter + 1u;
        if (next > SEQ_RESERVED - 1u)
            next = 1;
        *seq_counter = next;
        write32(packet + 38, *seq_counter);

        uint32_t queue = esp_mesh_available_txupQ_num(g_mesh_self_sta_addr, 0);
        if (queue == 0) {
            if ((read32(desc + 40) & 3u) != 1u ||
                esp_mesh_send_block_start(0, 0, desc, MESH_NO_WINDOW) == 0)
                return MESH_NO_WINDOW;

            log_block_failure(packet);
            *seq_counter = *seq_counter - 1u;
            return UINT32_MAX;
        }
        if (queue == MESH_NOT_STARTED) {
            *seq_counter = *seq_counter - 1u;
            log_queue_not_started();
            return MESH_NOT_STARTED;
        }
    }

    if (mesh_is_root_byte() && desc[18] == 0) {
        uint32_t flags = read32(packet + 18);
        if (!(flags & FLAG_TO_ROOT))
            return esp_mesh_delivery_toDS(desc);

        if (parent_fallback)
            return discard_no_route(desc, packet, flags, warn_root_no_route, 1050);

        if (ucast_compare(packet + 22, MESH_ZERO_ADDR, 6) != 0 ||
            !mesh_is_root_byte())
            return discard_no_route(desc, packet, flags, warn_root_discard, 1081);

        if (((flags & FLAG_OPTION_24) && option_bytes(packet) > 3u) ||
            ((flags & FLAG_OPTION_23) && option_bytes(packet) > 2u))
            return esp_mesh_process_options(desc);

        log_route_warning(desc, packet, warn_root_dst, 1074);
        return esp_mesh_delivery_toSelf(desc);
    }

    void **osi = g_osi_funcs_p;
    uint32_t timeout = ((mesh_timeout_fn)osi[40])(read32(desc + 36));
    return esp_mesh_push_to_tx_queue(&desc, timeout);
}
