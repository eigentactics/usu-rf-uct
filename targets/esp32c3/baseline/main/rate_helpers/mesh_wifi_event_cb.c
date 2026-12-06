/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_root_fixed;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_is_started;
extern uint32_t g_mesh_root_healing_delay;
extern uint32_t g_mesh_self_organized;
extern uint32_t g_mesh_topology;
extern void *g_mesh_chain;
extern uint32_t mesh_w51_last_event_id_1;
extern uint32_t s_sta_cnx_times;
extern uint32_t s_sta_discnx_times;
extern uint32_t s_vote_scan_times;
extern void **g_osi_funcs_p;

extern void *retail_memset(void *, int, size_t) __asm__("memset");
extern void *retail_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int retail_memcmp(const void *, const void *, size_t) __asm__("memcmp");

extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern int32_t mesh_sta_auth_expire_time(void);
extern const char *wifi_event_id2str(int32_t);
extern const char *scan_status2str(unsigned);

struct mesh_queue_message {
    uint32_t type;
    uint8_t data[180];
};

_Static_assert(offsetof(struct mesh_queue_message, data) == 4,
               "unexpected queue payload offset");
_Static_assert(sizeof(struct mesh_queue_message) == 184,
               "unexpected queue message size");

static unsigned low_byte(const uint32_t *p)
{
    return *(const unsigned char *)p;
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t mesh_wifi_event_cb(void *arg, void *event_base, void *event_id,
                           void *event_data)
{
    typedef uint32_t (*timestamp_fn)(void);
    typedef void (*log_fn)(unsigned, const char *, const char *, ...);
    static const char tag[] = "mesh";
    static const char scan_format[] =
        "I (%d) %s: <%s>status:%s, num:%d, id:%d\n";

    struct mesh_queue_message msg;
    uint8_t *d = msg.data;
    const uint8_t *src = event_data;
    uint32_t id = (uint32_t)(uintptr_t)event_id;
    uint32_t result = (uint32_t)(uintptr_t)retail_memset(d, 0, sizeof msg.data);
    size_t copy_size = 0;
    size_t copy_offset = 0;

    (void)arg;
    (void)event_base;
    msg.type = 48;

    if (id == 5 && mesh_w51_last_event_id_1 != 4) {
        uint32_t next_count = s_sta_discnx_times + UINT32_C(1);
        int32_t count = (int32_t)next_count;
        unsigned root = low_byte(&g_mesh_is_root);
        int check_short_limit = 0;

        if (root) {
            if (!(g_mesh_ext_cfg[196] & 2) &&
                (g_mesh_ext_cfg[115] ||
                 retail_memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) == 0)) {
                unsigned reason = src[39];
                check_short_limit = reason == 201 || reason == 5;
            }
        } else if (!low_byte(&g_mesh_self_organized) || g_is_root_fixed) {
            check_short_limit = 1;
        } else {
            uint32_t topology = g_mesh_topology;
            unsigned layer;
            int emit = 0;

            s_sta_discnx_times = next_count;
            if (topology == 0) {
                layer = g_mesh_ie[15];
            } else {
                const unsigned char *chain = (const unsigned char *)&g_mesh_chain;
                layer = (unsigned)chain[2] | ((unsigned)chain[3] << 8);
            }

            if (layer != 2) {
                emit = count > 12;
            } else {
                int32_t limit = (int32_t)g_mesh_root_healing_delay;
                if (limit >= 0) {
                    int32_t interval = mesh_sta_auth_expire_time();
                    /* RV32 DIV returns -1 for a zero divisor. */
                    limit = interval ? limit / interval : -1;
                }
                emit = limit > 0 && count > limit;
            }

            if (emit) {
                uint8_t reason = src[39];
                msg.type = 24;
                s_sta_discnx_times = 0;
                d[40] = reason;
                retail_memcpy(d + 34, src + 33, 6);
                return esp_mesh_push_to_nwk_queue(&msg, 0);
            }
            goto dispatch;
        }

        if (check_short_limit && count > 6) {
            msg.type = 10;
            s_sta_discnx_times = 0;
            retail_memcpy(d + 1, src, 41);
            d[0] = (uint8_t)((d[0] & 3) |
                            (!low_byte(&g_mesh_self_organized) ? 8 :
                             root ? 4 : 12));
            return esp_mesh_push_to_nwk_queue(&msg, 0);
        }
        s_sta_discnx_times = next_count;
    } else if (id == 4) {
        s_sta_discnx_times = 0;
    }

dispatch:
    mesh_w51_last_event_id_1 = id;
    switch (id) {
    case 1:
        if (load_le32(src) != 0 && g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi && osi[83]) {
                log_fn log = (log_fn)osi[83];
                uint32_t timestamp = ((timestamp_fn)osi[85])();
                const char *event_name = wifi_event_id2str(1);
                const char *status = scan_status2str(src[0]);
                log(3, tag, scan_format, (int32_t)timestamp, tag,
                    event_name, status, (int)src[4], (int)src[5]);
            }
        }
        d[4] = src[4];
        store_le32(d, load_le32(src));
        msg.type = 7;
        break;

    case 2:
    case 3:
        msg.type = 1;
        break;

    case 4:
        ++s_sta_cnx_times;
        msg.type = 9;
        copy_size = 48;
        break;

    case 5:
        msg.type = 10;
        copy_offset = 1;
        copy_size = 41;
        break;

    case 12:
        msg.type = 3;
        break;

    case 13:
        msg.type = 4;
        break;

    case 14:
    case 68:
        if (low_byte(&g_mesh_is_started) && src[7]) {
            if (id == 68) {
                d[0] = 1;
                d[2] = src[9];
                d[3] = src[10];
                d[1] = src[8];
            }
            msg.type = 15;
            copy_offset = 4;
            copy_size = 8;
        }
        break;

    case 15:
        msg.type = 16;
        copy_size = 10;
        break;

    case 54:
        msg.type = 20;
        copy_size = 20;
        break;

    case 55:
        if ((int32_t)s_vote_scan_times > 14) {
            msg.type = 32;
            store_le32(d, 3);
        }
        break;

    case 56:
    case 57:
    case 58:
    case 59:
        if (low_byte(&g_mesh_is_root) || id == 59) {
            msg.type = id == 59 ? 30 : id - 29;
            copy_size = 12;
        }
        break;

    case 60:
        msg.type = 41;
        store_le32(d, load_le32(src));
        break;

    case 61:
        msg.type = 23;
        d[4] = src[4];
        goto copy_prefix;

    case 62:
        msg.type = 12;
        break;

    case 63: {
        uint8_t flag = src[7];
        msg.type = 13;
        if (!flag)
            goto copy_prefix;
        d[7] = flag;
        d[6] = src[6];
        d[8] = src[8];
        break;
    }

    case 64:
        msg.type = 14;
        d[5] = src[5];
        if (d[5]) {
            retail_memcpy(d + 9, src + 9, 6);
            retail_memcpy(d + 15, src + 15, 32);
            goto copy_prefix;
        }
        break;

    case 65:
        msg.type = 40;
        copy_size = 6;
        break;

    case 66:
        msg.type = 42;
        d[0] = src[0];
        break;

    case 67:
        msg.type = 44;
        copy_size = 6;
        break;

    default:
        break;
    }

    if (copy_size)
        retail_memcpy(d + copy_offset, src, copy_size);
    goto finish;

copy_prefix:
    d[0] = src[0];
    d[1] = src[1];
    d[2] = src[2];
    d[3] = src[3];

finish:
    if (msg.type != 48)
        return esp_mesh_push_to_nwk_queue(&msg, 0);

    /* With no queued message, a0 still holds the initial memset result. */
    return result;
}
