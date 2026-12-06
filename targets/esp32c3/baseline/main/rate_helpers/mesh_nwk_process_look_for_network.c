/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_standalone_sta;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t mesh_w50_look_for_nwk_count_2;
extern void **g_osi_funcs_p;

extern const char *nwk_event_id2str(uint32_t);
extern uint32_t mesh_nwk_check_no_parent_found(uint32_t, uint32_t, uint32_t);
extern void mesh_nwk_process_reselect(uint32_t, void *, uint32_t);
extern void mesh_process_parent_organized(void *);
extern int esp_mesh_send_event_internal(int, void *, size_t);
extern int esp_wifi_set_mode(int);
extern int esp_wifi_set_non_mesh_connections(uint8_t);
extern int esp_wifi_get_config(int, void *);
extern int esp_wifi_set_config(int, void *);
extern void *mesh_malloc(size_t, const char *, int);
extern void mesh_free(void *, const char *, int);

/* Use non-builtin names so these remain calls to the library symbols. */
extern int mesh_call_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_call_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef int32_t (*mesh_osi_int_fn)(void);

enum {
    OSI_FREE_HEAP = 184 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_network.c";

static const char scan_format[] =
    "I (%d) %s: <%s>need_scan:0x%x, need_scan_router:0x%x, "
    "look_for_nwk_count:%d\n";

static const char router_format[] =
    "I (%d) %s: <%s>router<cfg:%02x:%02x:%02x:%02x:%02x:%02x> "
    "is allowed to switch, find routers with SSID:%s\n";

static const char channel_format[] =
    "I (%d) %s: <%s>channel<cfg:%d> is allowed to switch, "
    "do a full channel scan\n";

static const char pandora_format[] =
    "E (%d) %s: [%s,%d] pandora\n\n";

static const char alloc_format[] =
    "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n";

static inline mesh_log_fn get_mesh_logger(void **osi)
{
    return osi ? (mesh_log_fn)osi[OSI_LOG_WRITE] : (mesh_log_fn)0;
}

uint32_t mesh_nwk_process_look_for_network(void *event, void *request,
                                          uint32_t context,
                                          uint32_t counter_addr)
{
    uint8_t *in = event;
    uint8_t *out = request;
    mesh_word_t *no_parent_count = (mesh_word_t *)(uintptr_t)counter_addr;
    unsigned need_scan = in[4];
    unsigned channel = in[5];
    void **osi;
    mesh_log_fn log_write;

    if (need_scan != 0) {
        *(mesh_word_t *)(out + 8) = 300;
        if (need_scan & 1u) {
            uint32_t count = ++mesh_w50_look_for_nwk_count_2;
            if ((count & 1u) == 0) {
                out[6] = 1;
                *(mesh_word_t *)(out + 8) = 120;
            }
        }

        uint32_t log_level = g_log_level;
        *(mesh_word_t *)(out + 12) = 43;
        *(mesh_word_t *)out = 6;
        out[5] = (uint8_t)channel;

        if (log_level > 2) {
            osi = g_osi_funcs_p;
            log_write = get_mesh_logger(osi);
            if (log_write) {
                int32_t timestamp = ((mesh_osi_int_fn)osi[OSI_LOG_TIMESTAMP])();
                const char *event_name = nwk_event_id2str(*(mesh_word_t *)in);
                log_write(3, mesh_tag, scan_format, timestamp, mesh_tag,
                          event_name, (unsigned)in[4], (unsigned)out[6],
                          (int32_t)mesh_w50_look_for_nwk_count_2);
            }
        }

        if (mesh_nwk_check_no_parent_found(*(mesh_word_t *)in,
                                           *no_parent_count, context) != 0) {
            ++*no_parent_count;
            return 0;
        }

        *no_parent_count = 0;
        if ((g_mesh_ext_cfg[196] & 2u) == 0 &&
            (g_mesh_ext_cfg[115] != 0 ||
             mesh_call_memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) == 0)) {
            if (g_log_level > 2) {
                osi = g_osi_funcs_p;
                log_write = get_mesh_logger(osi);
                if (log_write) {
                    int32_t timestamp =
                        ((mesh_osi_int_fn)osi[OSI_LOG_TIMESTAMP])();
                    const char *event_name =
                        nwk_event_id2str(*(mesh_word_t *)in);
                    log_write(3, mesh_tag, router_format, timestamp, mesh_tag,
                              event_name,
                              (unsigned)g_mesh_ext_cfg[45],
                              (unsigned)g_mesh_ext_cfg[46],
                              (unsigned)g_mesh_ext_cfg[47],
                              (unsigned)g_mesh_ext_cfg[48],
                              (unsigned)g_mesh_ext_cfg[49],
                              (unsigned)g_mesh_ext_cfg[50],
                              (const char *)(g_mesh_ext_cfg + 12));
                }
            }
            mesh_nwk_process_reselect(1, NULL, 0);
        }

        if (g_mesh_ext_cfg[5] != 0 || g_mesh_ext_cfg[4] == 0) {
            if (g_log_level > 2) {
                osi = g_osi_funcs_p;
                log_write = get_mesh_logger(osi);
                if (log_write) {
                    int32_t timestamp =
                        ((mesh_osi_int_fn)osi[OSI_LOG_TIMESTAMP])();
                    const char *event_name =
                        nwk_event_id2str(*(mesh_word_t *)in);
                    log_write(3, mesh_tag, channel_format, timestamp, mesh_tag,
                              event_name, (int)g_mesh_ext_cfg[4]);
                }
            }
            out[5] = 0;
        }
        return 0;
    }

    if (channel == 0) {
        osi = g_osi_funcs_p;
        log_write = get_mesh_logger(osi);
        if (log_write) {
            int32_t timestamp = ((mesh_osi_int_fn)osi[OSI_LOG_TIMESTAMP])();
            log_write(1, mesh_tag, pandora_format, timestamp, mesh_tag,
                      mesh_file, 325);
        }
        return 0;
    }

    *no_parent_count = 0;
    mesh_w50_look_for_nwk_count_2 = 0;

    _Alignas(8) uint8_t event_data[7] = { in[5], 0, 0, 0, 0, 0, 0 };
    if (*(const unsigned char *)&g_mesh_is_root != 0 &&
        (g_mesh_ext_cfg[196] & 1u) != 0) {
        mesh_call_memcpy(event_data + 1, g_mesh_ext_cfg + 190, 6);
    }
    esp_mesh_send_event_internal(22, event_data, sizeof event_data);

    if (g_is_standalone_sta == 0) {
        esp_wifi_set_mode(3);
        esp_wifi_set_non_mesh_connections(g_mesh_ext_cfg[188]);

        uint8_t *config = mesh_malloc(184, __func__, 346);
        if (config) {
            esp_wifi_get_config(1, config);
            config[97] = in[5];
            esp_wifi_set_config(1, config);
            mesh_free(config, __func__, 351);
        } else {
            osi = g_osi_funcs_p;
            log_write = get_mesh_logger(osi);
            if (log_write) {
                int32_t timestamp = ((mesh_osi_int_fn)osi[OSI_LOG_TIMESTAMP])();
                int32_t heap = ((mesh_osi_int_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
                log_write(1, mesh_tag, alloc_format, timestamp, mesh_tag,
                          mesh_file, 353, 184, heap);
            }
        }
    }

    out[5] = in[5];
    mesh_process_parent_organized(out);
    return 0;
}
