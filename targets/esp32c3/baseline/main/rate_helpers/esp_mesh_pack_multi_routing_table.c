/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_route_table[80];
extern void **g_osi_funcs_p;

extern uint32_t mesh_pack_rmv_announcement(uint32_t, uint16_t *,
                                           uint32_t, uint32_t);

/* Retain the retail memcpy calls, including calls with a zero size. */
extern void *route_copy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_mesh_pack_multi_routing_table(uint32_t, uint32_t);

/*
 * The supplied prototype names two arguments, but the retail entry also
 * consumes a2 as a state pointer. Forward all three incoming registers.
 * A caller that supplies only two arguments does not define that pointer.
 */
__asm__(
    ".pushsection .text.esp_mesh_pack_multi_routing_table,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl esp_mesh_pack_multi_routing_table\n"
    ".type esp_mesh_pack_multi_routing_table,@function\n"
    "esp_mesh_pack_multi_routing_table:\n"
    "tail mesh_pack_multi_routing_table_body\n"
    ".size esp_mesh_pack_multi_routing_table, "
        ".-esp_mesh_pack_multi_routing_table\n"
    ".popsection\n"
);

typedef void (*route_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*route_timestamp_fn)(void);

static const char route_tag[] = "mesh";
static const char route_file[] = "mesh_route.c";

static route_log_fn begin_route_log(uint32_t *timestamp)
{
    if (g_log_level <= 2)
        return NULL;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return NULL;

    route_log_fn log = (route_log_fn)osi[83];
    *timestamp = ((route_timestamp_fn)osi[85])();
    return log;
}

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void write_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static int route_limit(void)
{
    return g_mesh_topology != 0 ? 162 : 139;
}

static __attribute__((used, noinline))
uint32_t mesh_pack_multi_routing_table_body(uint32_t announcement,
                                            uint32_t header_address,
                                            uint32_t state_address)
{
    if (*(const uint8_t *)&g_mesh_is_root != 0)
        return 0;

    if (header_address == 0 || state_address == 0) {
        uint32_t timestamp;
        route_log_fn log = begin_route_log(&timestamp);
        if (log != NULL) {
            log(3, route_tag, "I (%d) %s: %s %u null args\n",
                timestamp, route_tag, route_file,
                header_address == 0 ? 751u : 752u);
        }
        return 0x4008;
    }

    uint8_t *state = (uint8_t *)(uintptr_t)state_address;
    volatile uint8_t *header = (volatile uint8_t *)(uintptr_t)header_address;
    uint16_t removed = 0;
    uint16_t total = 0;

    for (unsigned i = 0; i < 10; ++i) {
        if (read_le16(g_mesh_conn + 64 * i + 6) & 1)
            total = (uint16_t)(total + 1 + read_le16(mesh_route_table + 2 * i));
    }

    int limit = route_limit();
    uint16_t count = total;
    if (total <= limit) {
        state[6] &= 0x80;
    } else {
        unsigned page = (state[6] + 1u) & 0x7f;
        state[6] = (uint8_t)((state[6] & 0x80) | page);

        if ((int)total - read_le16(state + 8) > limit) {
            count = (uint16_t)limit;
            write_le16(state + 8, (uint16_t)(limit * page));
        } else {
            write_le16(state + 8, total);
            count = (uint16_t)((int)total - limit * ((int)page - 1));
            state[6] |= 0x7f;
        }

        uint32_t timestamp;
        route_log_fn log = begin_route_log(&timestamp);
        if (log != NULL) {
            log(3, route_tag,
                "I (%d) %s: [Multi-ACK]children_cnt:%d, rmv_children_cnt:%d, "
                "mesh_multi_send_ack[cidx:%d/%d, pidx:%d, offset:%d]\n",
                timestamp, route_tag, total, count, state[10],
                read_le16(state + 12), state[6] & 0x7f, read_le16(state + 8));
        }
    }

    unsigned page = state[6] & 0x7f;
    state[6] = (uint8_t)(page | ((page != 0 && page != 127) ? 0x80 : 0));

    uint32_t topology = g_mesh_topology;
    uint32_t packed = mesh_pack_rmv_announcement(announcement, &removed,
                                                  count, state[6]);
    if (packed == 0)
        return 0x4007;

    uint32_t tree_pointer = topology == 0 ? packed : 0;
    uint32_t other_pointer = topology != 0 ? packed : 0;
    uint32_t destination = packed + (topology == 0 ? 153u : 10u);
    uint32_t cursor = 0;
    int copied = 0;

    for (unsigned i = state[10]; i < 10; ++i) {
        const uint8_t *conn = g_mesh_conn + 64 * i;
        const uint8_t *route_count = mesh_route_table + 2 * i;
        const uint8_t *route_pointer = mesh_route_table + 40 + 4 * i;

        if (!(read_le16(conn + 6) & 1))
            continue;

        unsigned saved_child = state[10];
        if ((saved_child != 0 || read_le16(state + 12) != 0)
            && i == saved_child) {
            int allowed = (int)read_le16(route_count) - read_le16(state + 12);
            if (allowed > 0 && read_le32(route_pointer) != 0) {
                if (allowed > (int)count - copied)
                    allowed = (int)count - copied;

                uint32_t timestamp;
                route_log_fn log = begin_route_log(&timestamp);
                if (log != NULL) {
                    uint32_t address = read_le32(route_pointer)
                                     + 6u * read_le16(state + 12);
                    const uint8_t *mac = (const uint8_t *)(uintptr_t)address;
                    log(3, route_tag,
                        "I (%d) %s: [Multi-ACK]sub-child:"
                        "%02x:%02x:%02x:%02x:%02x:%02x, "
                        "sub_child_cnt:%d[%d]allow_count:%d\n",
                        timestamp, route_tag,
                        (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                        (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                        read_le16(route_count), copied, allowed);
                }

                uint32_t source = read_le32(route_pointer)
                                + 6u * read_le16(state + 12);
                uint32_t bytes = 6u * (uint32_t)allowed;
                route_copy((void *)(uintptr_t)(destination + cursor),
                           (const void *)(uintptr_t)source, bytes);
                copied += allowed;
                if (copied >= route_limit()) {
                    uint16_t next = (uint16_t)(read_le16(state + 12) + allowed);
                    state[10] = (uint8_t)i;
                    write_le16(state + 12, next);
                    break;
                }
                cursor += bytes;
            }
            write_le16(state + 12, 0);
            continue;
        }

        route_copy((void *)(uintptr_t)(destination + cursor), conn, 6);
        ++copied;
        if (copied >= route_limit()) {
            state[10] = (uint8_t)i;
            write_le16(state + 12, 0);
            break;
        }

        int allowed = read_le16(route_count);
        cursor += 6;
        if (allowed == 0)
            continue;

        uint32_t source = read_le32(route_pointer);
        if (source == 0)
            continue;

        if (allowed > (int)count - copied)
            allowed = (int)count - copied;
        uint32_t bytes = 6u * (uint32_t)allowed;
        route_copy((void *)(uintptr_t)(destination + cursor),
                   (const void *)(uintptr_t)source, bytes);
        copied += allowed;
        if (copied >= route_limit()) {
            state[10] = (uint8_t)i;
            write_le16(state + 12, (uint16_t)allowed);
            break;
        }
        cursor += bytes;
    }

    uint32_t result_pointer = g_mesh_topology != 0 ? other_pointer : tree_pointer;
    header[4] = (uint8_t)(result_pointer >> 8);
    header[5] = (uint8_t)(result_pointer >> 16);
    uint16_t removed_count = removed;
    header[3] = (uint8_t)result_pointer;
    header[1] = (uint8_t)removed_count;
    header[6] = (uint8_t)(result_pointer >> 24);
    header[2] = (uint8_t)(removed_count >> 8);
    return 0;
}
