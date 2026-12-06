/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ie[58];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_self_sta_addr[6];

extern uint32_t esp_mesh_copy_mgmt_announce(void *, void *, void *);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern uint32_t esp_mesh_get_total_children_num(void);
extern const char *opt_type2str(unsigned);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_main.c";

#define MAC_FORMAT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

uint32_t mesh_process_mgmt_announce(void *option, void *announcement,
                                    uint32_t source_addr, uint32_t child_addr)
{
    struct {
        uint32_t event;
        uint8_t reserved[2];
        uint8_t payload[177];
        uint8_t tail;
    } message;
    struct {
        uint8_t header[4];
        uint32_t length;
        uint8_t source[6];
        uint8_t child[6];
        uint8_t body[157];
    } copy;
    uint8_t *opt = option;
    uint8_t *data = announcement;
    const uint8_t *source = (const uint8_t *)(uintptr_t)source_addr;
    const uint8_t *child = (const uint8_t *)(uintptr_t)child_addr;
    void **osi;
    mesh_log_fn log;
    unsigned depth;
    uint32_t topology;

    if (!g_is_mesh_started) {
        if (g_log_level > 2 &&
            (osi = g_osi_funcs_p) != NULL &&
            (log = (mesh_log_fn)osi[83]) != NULL) {
            int stamp = (int)((mesh_timestamp_fn)osi[85])();
            log(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                stamp, mesh_tag);
        }
        return 0x4004;
    }

    if (opt == NULL || data == NULL) {
        if (g_log_level > 2 &&
            (osi = g_osi_funcs_p) != NULL &&
            (log = (mesh_log_fn)osi[83]) != NULL) {
            int stamp = (int)((mesh_timestamp_fn)osi[85])();
            log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                stamp, mesh_tag, mesh_file, opt == NULL ? 1258u : 1259u);
        }
        return 0x4008;
    }

    memset(&message, 0, 184);
    depth = g_mesh_topology == 0 ? data[0] : read_le16(data);

    if (read_le16(opt + 1) == 0 || (opt[0] != 3 && opt[0] != 4))
        return 0x4008;

    if (g_mesh_ie[7] == 3 && g_mesh_ie[17] != 0) {
        if ((osi = g_osi_funcs_p) != NULL &&
            (log = (mesh_log_fn)osi[83]) != NULL) {
            int stamp = (int)((mesh_timestamp_fn)osi[85])();
            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] leaf, delete children, %s, assoc:%d\n",
                stamp, mesh_tag, mesh_file, 1275,
                opt[0] == 3 ? "add" : "rmv", (int)g_mesh_ie[17]);
        }
        message.event = 25;
        esp_mesh_push_to_nwk_queue(&message, 0);
        return 0x4015;
    }

    if (depth >= g_mesh_max_layer) {
        if ((osi = g_osi_funcs_p) != NULL &&
            (log = (mesh_log_fn)osi[83]) != NULL) {
            int stamp = (int)((mesh_timestamp_fn)osi[85])();
            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] <announce>discard %s announcement "
                "due to depth:%d>=[max layer:%d]from child:" MAC_FORMAT "\n",
                stamp, mesh_tag, mesh_file, 1287,
                opt[0] == 3 ? "add" : "remove", (int)depth,
                (int)g_mesh_max_layer, MAC_ARGS(child));
        }
        return 0x4015;
    }

    memset(&copy, 0, 177);
    if (esp_mesh_copy_mgmt_announce(opt, data, &copy) != 0) {
        if ((osi = g_osi_funcs_p) != NULL &&
            (log = (mesh_log_fn)osi[83]) != NULL) {
            int stamp = (int)((mesh_timestamp_fn)osi[85])();
            const char *type = opt_type2str(opt[0]);
            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] <%s>discard, len:%d, from child:"
                MAC_FORMAT ", src:" MAC_FORMAT "\n",
                stamp, mesh_tag, mesh_file, 1313, type,
                (int)read_le16(opt + 1), MAC_ARGS(child), MAC_ARGS(source));
        }
        return 0x4015;
    }

    message.event = 19;
    copy.length = read_le16(opt + 1);
    memcpy(copy.source, source, 6);
    memcpy(copy.child, child, 6);
    memcpy(message.payload, &copy, 177);
    esp_mesh_push_to_nwk_queue(&message, 0);

    if (*(const unsigned char *)&g_mesh_is_root != 0)
        return 0x4015;

    depth = (uint16_t)(depth + 1);
    if (depth >= g_mesh_max_layer)
        return 0x4015;

    topology = g_mesh_topology;
    data[0] = (uint8_t)depth;
    if (topology != 0)
        data[1] = (uint8_t)(depth >> 8);

    if (opt[0] == 3) {
        uint32_t count;
        if (topology == 0) {
            data[153] = (uint8_t)depth;
            count = esp_mesh_get_total_children_num() + 1u;
            data[151] = (uint8_t)count;
            data[152] = (uint8_t)(count >> 8);
        } else {
            data[11] = (uint8_t)(depth >> 8);
            data[10] = (uint8_t)depth;
            count = esp_mesh_get_total_children_num() + 1u;
            data[8] = (uint8_t)count;
            data[9] = (uint8_t)(count >> 8);
        }
    }

    if (g_mesh_topology == 0)
        memcpy(data + 1 + 6 * depth, g_mesh_self_sta_addr, 6);

    return 0;
}
