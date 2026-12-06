/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_roots_ie_life[32];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t is_zero_addr(const void *);
extern const char *roots_type2str(unsigned);
extern uint32_t mesh_is_new_root_invalid(unsigned, unsigned, void *, void *);
extern void mesh_process_roots_ie(unsigned, unsigned, void *, void *);

typedef void (*osi_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_log_timestamp_fn)(void);

static void log_pandora(unsigned line)
{
    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    osi_log_write_fn write = (osi_log_write_fn)osi[332 / 4];
    if (write == 0)
        return;

    uint32_t timestamp = ((osi_log_timestamp_fn)osi[340 / 4])();
    write(1, "mesh", "E (%d) %s: [%s,%d] pandora\n\n",
          (int)timestamp, "mesh", "mesh_quick.c", (int)line);
}

static int read_le16(const uint8_t *p)
{
    return (int)p[0] | ((int)p[1] << 8);
}

#define MAC_FMT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static const char ttl_high_fmt[] =
    "%d<roots-ie>invalid %s-roots<" MAC_FMT ">, receive from " MAC_FMT
    ", id:%d/%d, ttl:%d>max:%d(layer:%d,cap:%d), content_len:%d";

static const char ttl_zero_fmt[] =
    "%d<roots-ie>invalid %s-roots<" MAC_FMT ">, receive from " MAC_FMT
    ", id:%d/%d, ttl:%d(max:%d)(layer:%d,cap:%d), content_len:%d";

uint32_t mesh_parse_conflict_roots_ie(void *arg0, void *arg1,
                                     void *arg2, void *arg3)
{
    const uint8_t *sender = arg0;
    uint8_t *ie = arg1;
    const uint8_t *context = arg2;
    (void)arg3;

    if (sender == 0 || ie == 0 || context == 0)
        return UINT32_MAX;

    uint32_t content_len = (uint32_t)ie[1] - 9u;
    if (content_len <= 13u)
        return UINT32_MAX;

    int type = ie[7];
    if (type > 3) {
        wifi_log(1, 0x200000, 3,
                 "%d<roots-ie>invalid type:%d, type>=max:%d",
                 4520, type, 4);
        log_pandora(4522);
        return 0;
    }

    if (s_mesh_roots_ie_life[0] != 0 ||
        (type == 3 && s_mesh_roots_ie_life[16] != 0))
        return UINT32_MAX;

    int count = ie[8];
    if (count < 1 || count > 5) {
        wifi_log(1, 0x200000, 3,
                 "%d<roots-ie>invalid count:%d, max:%d",
                 4545, count, 5);
        log_pandora(4547);
        return 0;
    }

    int max_layer = g_mesh_max_layer;
    uint8_t *roots = ie + 9;
    const uint8_t *entry = roots;

    for (int i = 0; i < count; ++i, entry += 12) {
        const uint8_t *root_addr = entry + 4;
        uint32_t zero_addr = is_zero_addr(root_addr);
        int ttl = read_le16(entry);

        if (zero_addr != 0) {
            const char *name = roots_type2str((unsigned)type);
            wifi_log(1, 0x200000, 2,
                     "%d<roots-ie>invalid %s-roots, receive from " MAC_FMT
                     ", id:%d/%d, " MAC_FMT "/ttl:%d, content_len:%d",
                     4554, name, MAC_ARGS(sender), i, count,
                     MAC_ARGS(root_addr), ttl, (int)content_len);
            log_pandora(4559);
            return 0;
        }

        int too_high = ttl >= max_layer;
        if (too_high || ttl == 0) {
            const char *name = roots_type2str((unsigned)type);
            int layer;
            int capacity;
            if (g_mesh_topology != 0) {
                capacity = read_le16(context + 60);
                layer = read_le16(context + 58);
            } else {
                capacity = context[15];
                layer = context[14];
            }

            wifi_log(1, 0x200000, 2,
                     too_high ? ttl_high_fmt : ttl_zero_fmt,
                     too_high ? 4573 : 4589, name,
                     MAC_ARGS(root_addr), MAC_ARGS(sender), i, count,
                     ttl, too_high ? max_layer - 1 : max_layer,
                     capacity, layer, (int)content_len);
            log_pandora(too_high ? 4584 : 4600);
            return 0;
        }
    }

    if (mesh_is_new_root_invalid((unsigned)type, (unsigned)count,
                                 roots, arg2) == 0)
        mesh_process_roots_ie((unsigned)type, (unsigned)count, roots, arg0);

    return 0;
}
