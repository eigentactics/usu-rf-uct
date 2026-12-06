/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_stop_event_group;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t mesh_myself_mbox[12];
extern uint8_t mesh_tcpip_mbox[12];
extern uint8_t mesh_xmit_state_mbox[12];
extern uint8_t s_mesh_group_addr[8];
extern void *s_mesh_send_mutex;
extern void *s_mesh_stop_mutex;
extern void *mesh_xmit_sem;
extern void *mesh_ioctl_sem;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, int);
extern void mesh_mutex_unlock(void *, const char *, int);
extern int esp_wifi_set_ps(int);
extern void mesh_deinit_cb(void);
extern void esp_wifi_vnd_mesh_deinit(void (*)(void));
extern void esp_mesh_send_block_deinit(void);
extern void esp_mesh_rx_task_deinit(void);
extern void esp_mesh_tx_task_deinit(void);
extern void esp_mesh_nwk_task_deinit(void);
extern void mesh_wifi_event_deinit(void);
extern void esp_mesh_route_deinit(void);
extern void mesh_stop_recv(int, void *);
extern void esp_mesh_free_mbox(void *);
extern void esp_mesh_push_to_xmit_state_queue(void *, uint32_t);
extern int esp_mesh_get_storage(void);
extern void esp_mesh_nvs_deinit(void);
extern int esp_wifi_get_config(int, void *);
extern int esp_wifi_set_config(int, void *);
extern void esp_mesh_set_router_bssid(const uint8_t *);
extern void mesh_free(void *, const char *, int);
extern void esp_mesh_send_event_internal(int, const void *, size_t);
extern size_t strnlen(const char *, size_t);

/* Keep the explicit calls present in the original, even at constant sizes. */
extern void *stop_memset(void *, int, size_t) __asm__("memset");
extern void *stop_memcpy(void *, const void *, size_t) __asm__("memcpy");

enum {
    OSI_SEM_DELETE = 56 / 4,
    OSI_MUTEX_DELETE = 80 / 4,
    OSI_EVENT_CREATE = 124 / 4,
    OSI_EVENT_DELETE = 128 / 4,
    OSI_EVENT_WAIT = 140 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);
typedef void *(*event_create_fn)(void);
typedef void (*delete_fn)(void *);
typedef uint32_t (*event_wait_fn)(void *, uint32_t, int, int, uint32_t);

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

static const char stop_name[] = "esp_mesh_stop";
static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh.c";

static uint32_t load_word(const void *p)
{
    return *(const word_alias *)p;
}

static void store_word(void *p, uint32_t value)
{
    *(word_alias *)p = value;
}

static void store_half(void *p, uint16_t value)
{
    *(half_alias *)p = value;
}

static void clear_mbox(uint8_t *mbox)
{
    store_word(mbox, 0);
    store_word(mbox + 4, 0);
    store_word(mbox + 8, 0);
}

static log_write_fn get_logger(void **osi)
{
    return osi ? (log_write_fn)osi[OSI_LOG_WRITE] : (log_write_fn)0;
}

static uint32_t log_timestamp(void **osi)
{
    return ((timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
}

static int log_info(const char *format)
{
    void **osi = g_osi_funcs_p;
    log_write_fn write = get_logger(osi);
    if (!write)
        return 0;

    uint32_t timestamp = log_timestamp(osi);
    write(3, mesh_tag, format, timestamp, mesh_tag);
    return 1;
}

static void log_info_line(const char *format, int line)
{
    void **osi = g_osi_funcs_p;
    log_write_fn write = get_logger(osi);
    if (write) {
        uint32_t timestamp = log_timestamp(osi);
        write(3, mesh_tag, format, timestamp, mesh_tag, line);
    }
}

static void log_site(void **osi, unsigned level, const char *format, int line)
{
    log_write_fn write = get_logger(osi);
    if (write) {
        uint32_t timestamp = log_timestamp(osi);
        write(level, mesh_tag, format, timestamp, mesh_tag, mesh_file, line);
    }
}

uint32_t esp_mesh_stop(void)
{
    _Alignas(8) uint8_t config[184];
    _Alignas(4) uint8_t mbox_copy[12];

    if (!g_is_mesh_inited) {
        if (g_log_level > 2)
            log_info("I (%d) %s: mesh is not inited\n");
        return UINT32_C(0x4002);
    }

    stop_memset(config, 0, sizeof config);
    void *event_group = ((event_create_fn)g_osi_funcs_p[OSI_EVENT_CREATE])();
    g_mesh_stop_event_group = (uint32_t)(uintptr_t)event_group;
    if (!event_group) {
        log_site(g_osi_funcs_p, 1,
                 "E (%d) %s: [%s,%d] create stop event group fail\n", 441);
        return UINT32_MAX;
    }

    mesh_mutex_lock(s_mesh_send_mutex, stop_name, 448);
    esp_wifi_set_ps(0);
    g_mesh_init_ps_type = 0;
    g_is_mesh_started = 0;
    uint32_t level = g_log_level;
    g_is_mesh_inited = 0;

    if (level > 2) {
        if (!log_info("I (%d) %s: mesh is deinited\n") || g_log_level > 2)
            log_info_line("I (%d) %s: %d<stop>\n", 454);
    }

    esp_wifi_vnd_mesh_deinit(mesh_deinit_cb);
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>vendor ie\n", 457);
    esp_mesh_send_block_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>send block\n", 460);
    esp_mesh_rx_task_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>rx task\n", 463);
    esp_mesh_tx_task_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>tx task\n", 466);
    esp_mesh_nwk_task_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>nwk task\n", 469);
    mesh_wifi_event_deinit();
    esp_mesh_route_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>route\n", 474);

    stop_memcpy(mbox_copy, mesh_myself_mbox, sizeof mbox_copy);
    mesh_stop_recv(0, mbox_copy);
    esp_mesh_free_mbox(mesh_myself_mbox);
    void **osi = g_osi_funcs_p;
    clear_mbox(mesh_myself_mbox);
    log_site(osi, 2, "W (%d) %s: [%s,%d] <stop>free mesh_myself_mbox\n", 479);

    stop_memcpy(mbox_copy, mesh_tcpip_mbox, sizeof mbox_copy);
    mesh_stop_recv(1, mbox_copy);
    esp_mesh_free_mbox(mesh_tcpip_mbox);
    osi = g_osi_funcs_p;
    clear_mbox(mesh_tcpip_mbox);
    log_site(osi, 2, "W (%d) %s: [%s,%d] <stop>free mesh_tcpip_mbox\n", 484);
    mesh_mutex_unlock(s_mesh_send_mutex, stop_name, 485);

    if (load_word(mesh_xmit_state_mbox) != 0) {
        osi = g_osi_funcs_p;
        log_write_fn write = get_logger(osi);
        if (write) {
            uint32_t timestamp = log_timestamp(osi);
            int receiving = (int)((load_word(mesh_xmit_state_mbox + 8) >> 1) & 1);
            write(2, mesh_tag, "W (%d) %s: [%s,%d] <stop>is_receiving:%d\n",
                  timestamp, mesh_tag, mesh_file, 488, receiving);
        }

        if (mesh_xmit_state_mbox[8] & 2) {
            uint32_t state = 7;
            esp_mesh_push_to_xmit_state_queue(&state, 0);
            ((event_wait_fn)g_osi_funcs_p[OSI_EVENT_WAIT])(
                (void *)(uintptr_t)g_mesh_stop_event_group, 8, 0, 1, UINT32_MAX);
            log_site(g_osi_funcs_p, 2,
                     "W (%d) %s: [%s,%d] <done>MESH_STOP_EVENT_BIT_XMIT\n", 494);
        }
        esp_mesh_free_mbox(mesh_xmit_state_mbox);
    }
    osi = g_osi_funcs_p;
    clear_mbox(mesh_xmit_state_mbox);
    log_site(osi, 2, "W (%d) %s: [%s,%d] <stop>free mesh_xmit_state_mbox\n", 499);

    if (mesh_xmit_sem) {
        ((delete_fn)g_osi_funcs_p[OSI_SEM_DELETE])(mesh_xmit_sem);
        mesh_xmit_sem = NULL;
    }
    if (mesh_ioctl_sem) {
        ((delete_fn)g_osi_funcs_p[OSI_SEM_DELETE])(mesh_ioctl_sem);
        mesh_ioctl_sem = NULL;
    }
    if (s_mesh_send_mutex) {
        ((delete_fn)g_osi_funcs_p[OSI_MUTEX_DELETE])(s_mesh_send_mutex);
        s_mesh_send_mutex = NULL;
    }

    if (esp_mesh_get_storage() == 0)
        esp_mesh_nvs_deinit();
    log_site(g_osi_funcs_p, 2, "W (%d) %s: [%s,%d] <stop>nvs task\n", 516);

    if (esp_wifi_get_config(1, config) == 0) {
        stop_memset(config, 0, 32);
        sprintf((char *)config, "ESP_%02X%02X%02X",
                (unsigned)g_mesh_self_map_addr[3],
                (unsigned)g_mesh_self_map_addr[4],
                (unsigned)g_mesh_self_map_addr[5]);
        size_t ssid_len = strnlen((const char *)config, 32);
        store_half(config + 106, 100);
        uint8_t channel = g_mesh_ext_cfg[4];
        config[96] = (uint8_t)ssid_len;
        config[104] = 0;
        config[97] = channel;
        store_word(config + 100, 0);
        esp_wifi_set_config(1, config);
    }

    stop_memset(g_mesh_current_parent, 0, sizeof g_mesh_current_parent);
    store_word(g_mesh_self_sta_addr, 0);
    store_half(g_mesh_self_sta_addr + 4, 0);
    store_word(g_mesh_self_map_addr, 0);
    store_half(g_mesh_self_map_addr + 4, 0);
    stop_memset(g_mesh_ext_cfg, 0, sizeof g_mesh_ext_cfg);
    esp_mesh_set_router_bssid(g_mesh_ext_cfg + 190);

    mesh_mutex_lock(s_mesh_stop_mutex, stop_name, 546);
    if (g_mesh_stop_event_group) {
        ((delete_fn)g_osi_funcs_p[OSI_EVENT_DELETE])(
            (void *)(uintptr_t)g_mesh_stop_event_group);
        g_mesh_stop_event_group = 0;
    }
    mesh_mutex_unlock(s_mesh_stop_mutex, stop_name, 551);

    void *group_addr = (void *)(uintptr_t)load_word(s_mesh_group_addr + 4);
    store_word(s_mesh_group_addr, 0);
    mesh_free(group_addr, stop_name, 554);
    level = g_log_level;
    store_word(s_mesh_group_addr + 4, 0);

    if (level > 2)
        log_info_line("I (%d) %s: %d<end>\n", 557);
    esp_mesh_send_event_internal(1, NULL, 0);
    return 0;
}
