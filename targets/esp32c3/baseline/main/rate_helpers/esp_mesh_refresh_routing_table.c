/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_route_table[80];
extern uint8_t mesh_multi_recv_ack[240];
extern void **g_osi_funcs_p;

extern int32_t esp_mesh_get_child_idx(const uint8_t *);
extern void esp_mesh_check_multi_redundant_ack(int32_t, const uint8_t *);
extern void esp_mesh_monitor_nonassociated_children(const uint8_t *,
                                                    const uint8_t *);
extern uint32_t esp_mesh_get_ap_assoc_expire(void);
extern uint32_t esp_mesh_is_rt_change_debug(void);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern uint32_t esp_mesh_remove_nonassociated_children(int32_t, uint32_t,
                                                       uint32_t);
extern uint32_t esp_mesh_process_redundant_subchildren(int32_t, uint32_t,
                                                      uint32_t);
extern uint32_t esp_mesh_combine_multi_redundant_ack(uint32_t, uint32_t,
                                                     int32_t, const uint8_t *,
                                                     uint32_t, uint32_t);
extern void mesh_free(void *, const char *, unsigned);

/* Use the linked routines even when the copy or fill size is constant. */
extern void *route_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *route_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t (*log_time_fn)(void);
typedef uint64_t (*route_time_fn)(void);
typedef void (*route_log_fn)(unsigned, const char *, const char *, ...);

enum {
    OSI_ROUTE_TIME = 264 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_TIME = 340 / 4
};

static const char route_function[] = "esp_mesh_refresh_routing_table";
static const char mesh_tag[] = "mesh";
static const char route_file[] = "mesh_route.c";
static const char pandora_format[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char depth_format[] =
    "W (%d) %s: [%s,%d] <routing table>redundant req/ack occurs in "
    "parent-child, unexpected depth:%d\n";
static const char redundant_format[] =
    "I (%d) %s: [cidx:%d]%02x:%02x:%02x:%02x:%02x:%02x, depth:%d, "
    "len:%d, capacity<new:%d, old:%d, last:%d>redundant_ms:%d(%d)<%s>\n";

static uint32_t read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t read_le32(const uint8_t *p)
{
    return read_le16(p) | (read_le16(p + 2) << 16);
}

static uint64_t read_le64(const uint8_t *p)
{
    return (uint64_t)read_le32(p) | ((uint64_t)read_le32(p + 4) << 32);
}

static void write_le16(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void write_le32(uint8_t *p, uint32_t v)
{
    write_le16(p, v);
    write_le16(p + 2, v >> 16);
}

static void write_le64(uint8_t *p, uint64_t v)
{
    write_le32(p, (uint32_t)v);
    write_le32(p + 4, (uint32_t)(v >> 32));
}

static uint64_t route_time(void)
{
    return ((route_time_fn)g_osi_funcs_p[OSI_ROUTE_TIME])();
}

static uint32_t expiry_ms(void)
{
    return esp_mesh_get_ap_assoc_expire() * UINT32_C(2000);
}

static void log_at(unsigned level, const char *format, unsigned line)
{
    void **osi = g_osi_funcs_p;
    route_log_fn log;

    if (osi == NULL || (log = (route_log_fn)osi[OSI_LOG]) == NULL)
        return;

    uint32_t timestamp = ((log_time_fn)osi[OSI_LOG_TIME])();
    log(level, mesh_tag, format, timestamp, mesh_tag, route_file, line);
}

static uint32_t refresh_request(const uint8_t *packet, const uint8_t *child)
{
    uint32_t depth, capacity, expected_depth, empty_length;

    if (g_mesh_topology == 0) {
        depth = packet[20];
        capacity = read_le16(packet + 171);
        expected_depth = packet[173];
        empty_length = 151;
    } else {
        depth = read_le16(packet + 20);
        capacity = read_le16(packet + 28);
        expected_depth = read_le16(packet + 30);
        empty_length = 8;
    }

    for (uint32_t i = 0; i < depth; ++i) {
        const uint8_t *address = packet + 21 + 6 * i;
        if (g_mesh_topology != 0) {
            if (i != 0)
                break;
            address = packet + 22;
        }
        esp_mesh_monitor_nonassociated_children(child, address);
    }

    int32_t idx = esp_mesh_get_child_idx(child);
    if (idx < 0 || idx >= g_mesh_ext_cfg[189])
        goto debug_result;

    uint8_t *conn = g_mesh_conn + 64 * (uint32_t)idx;
    if (!(read_le16(conn + 6) & 1u) ||
        read_le32(packet + 4) == empty_length || depth != expected_depth)
        goto debug_result;

    const uint8_t *route_capacity = mesh_route_table + 2 * (uint32_t)idx;
    if (read_le16(route_capacity) < capacity) {
        if (conn[40] == 0)
            route_memset(conn + 40, 0, 24);
        goto debug_result;
    }

    if (read_le64(conn + 48) == 0)
        write_le64(conn + 48, route_time());

    uint64_t probe = route_time();
    uint64_t start = read_le64(conn + 48);
    const uint64_t sign_bit = UINT64_C(0x8000000000000000);
    int time_went_back = (probe ^ sign_bit) < (start ^ sign_bit);

    uint64_t now = route_time();
    start = read_le64(conn + 48);

    /* In the backward-time branch, the original inverts only the low word. */
    uint64_t delta = time_went_back
        ? now + (start ^ UINT64_C(0xffffffff)) + UINT64_C(1)
        : now - start;
    uint32_t elapsed = (uint32_t)(delta >> 10);
    write_le32(conn + 56, elapsed);

    if (expiry_ms() < elapsed && g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        route_log_fn log;
        if (osi != NULL && (log = (route_log_fn)osi[OSI_LOG]) != NULL) {
            uint32_t timestamp = ((log_time_fn)osi[OSI_LOG_TIME])();
            unsigned mac0 = child[0], mac1 = child[1], mac2 = child[2];
            unsigned mac3 = child[3], mac4 = child[4], mac5 = child[5];
            uint32_t length = read_le32(packet + 4);
            uint32_t old_capacity = read_le16(route_capacity) + 1;
            uint32_t last_capacity = read_le16(conn + 42);
            uint32_t logged_elapsed = read_le32(conn + 56);
            uint32_t timeout = expiry_ms();
            const char *state = conn[40] != 0 ? "redundant" : "";

            log(3, mesh_tag, redundant_format, timestamp, mesh_tag, idx,
                mac0, mac1, mac2, mac3, mac4, mac5, depth, length, capacity,
                old_capacity, last_capacity, logged_elapsed, timeout, state);
        }
    }

    if (conn[40] != 0 && read_le16(conn + 42) == capacity) {
        elapsed = read_le32(conn + 56);
        if (expiry_ms() < elapsed)
            conn[40] = 0;
        return UINT32_C(0x4032);
    }

    write_le16(conn + 42, capacity);
    elapsed = read_le32(conn + 56);
    if (expiry_ms() < elapsed) {
        _Alignas(4) uint8_t message[184];

        write_le64(conn + 48, 0);
        route_memset(message + 4, 0, 180);
        write_le32(message, 19);
        message[4] = 1;
        message[6] = 1;
        write_le16(message + 8, capacity);
        route_memcpy(message + 10, child, 6);

        if (esp_mesh_push_to_nwk_queue(message, 0) != 0)
            log_at(1, pandora_format, 1641);
    }

debug_result:
    return esp_mesh_is_rt_change_debug() != 0 ? UINT32_C(0x4032) : 0;
}

uint32_t esp_mesh_refresh_routing_table(uint32_t arg)
{
    if (arg == 0) {
        if (g_log_level > 2)
            log_at(3, "I (%d) %s: %s %u null args\n", 1510);
        return UINT32_C(0x4008);
    }

    const uint8_t *packet = (const uint8_t *)(uintptr_t)arg;
    uint32_t kind = read_le32(packet);
    if (kind - 3u > 2u)
        return UINT32_C(0x4008);

    const uint8_t *child = packet + 14;
    int32_t idx = esp_mesh_get_child_idx(child);
    if (kind != 5)
        esp_mesh_check_multi_redundant_ack(idx, child);
    if (kind == 3)
        return refresh_request(packet, child);

    uint32_t result = 0;
    if (idx >= 0 && idx < g_mesh_ext_cfg[189]) {
        uint32_t depth, capacity, addresses;
        if (g_mesh_topology == 0) {
            addresses = read_le32(packet + 173);
            capacity = read_le16(packet + 171);
            depth = packet[20];
        } else {
            addresses = read_le32(packet + 30);
            capacity = read_le16(packet + 28);
            depth = read_le16(packet + 20);
        }

        if (kind == 4) {
            result = esp_mesh_remove_nonassociated_children(idx, addresses,
                                                            capacity);
        } else {
            if (depth > 23) {
                void **osi = g_osi_funcs_p;
                route_log_fn log;
                if (osi != NULL && (log = (route_log_fn)osi[OSI_LOG]) != NULL) {
                    uint32_t timestamp = ((log_time_fn)osi[OSI_LOG_TIME])();
                    log(2, mesh_tag, depth_format, timestamp, mesh_tag,
                        route_file, 1687u, depth);
                }
                log_at(1, pandora_format, 1690);
            }

            uint32_t descriptor = g_mesh_topology == 0
                ? packet[21 + 6 * (depth + 1)]
                : packet[22];
            uint32_t part = descriptor & 127u;

            if (part == 0) {
                result = esp_mesh_process_redundant_subchildren(idx, addresses,
                                                                capacity);
            } else {
                result = esp_mesh_combine_multi_redundant_ack(
                    part, descriptor >> 7, idx, child, addresses, capacity);
                if (part == 127) {
                    uint8_t *ack = mesh_multi_recv_ack + 24 * (uint32_t)idx;
                    result = esp_mesh_process_redundant_subchildren(
                        idx, read_le32(ack + 8), read_le16(ack + 12));
                    mesh_free((void *)(uintptr_t)read_le32(ack + 8),
                              route_function, 1720);
                    route_memset(ack, 0, 24);
                }
            }
        }
    }

    if (g_mesh_topology == 0)
        mesh_free((void *)(uintptr_t)read_le32(packet + 173),
                  route_function, 1737);
    else
        mesh_free((void *)(uintptr_t)read_le32(packet + 30),
                  route_function, 1739);

    return result;
}
