/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint8_t g_is_standalone_sta;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint8_t mesh_myself_mbox[12];
extern uint8_t mesh_tcpip_mbox[12];
extern uint8_t mesh_xmit_state_mbox[12];
extern void *s_mesh_send_mutex;
extern void **g_osi_funcs_p;

extern int32_t esp_wifi_get_ps(uint32_t *);
extern void esp_mesh_sta_disassoc(void);
extern void esp_mesh_ie_init(void);
extern void esp_mesh_map_deauth(const uint8_t *, uint32_t);
extern void mesh_wifi_event_init(void);
extern int32_t esp_mesh_create_mbox(void *, uint32_t, uint32_t);
extern int32_t esp_mesh_route_init(void);
extern int32_t esp_mesh_send_block_init(void);
extern int32_t esp_mesh_tx_task_init(void);
extern int32_t esp_mesh_rx_task_init(void);
extern int32_t esp_mesh_nwk_task_init(void);
extern int32_t esp_mesh_stop(void);
extern void esp_mesh_send_event_internal(uint32_t, const void *, size_t);

enum {
    OSI_MUTEX_CREATE = 72 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

typedef void *(*osi_mutex_create_fn)(void);
typedef void (*osi_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_log_timestamp_fn)(void);

static void log_start_error(const char *format)
{
    static const char tag[] = "mesh";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    osi_log_write_fn log_write = (osi_log_write_fn)osi[OSI_LOG_WRITE];
    if (log_write == NULL)
        return;

    uint32_t timestamp = ((osi_log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
    log_write(3, tag, format, timestamp, tag);
}

uint32_t esp_mesh_start(void)
{
    if (g_is_mesh_inited == 0) {
        log_start_error("I (%d) %s: mesh is not inited\n");
        return 0x4002u;
    }

    if (g_mesh_ext_cfg[0] == 0) {
        log_start_error("I (%d) %s: mesh is not configured\n");
        return 0x4003u;
    }

    if (g_is_mesh_started != 0)
        return 0;

    uint32_t ps = 0;
    if (g_is_standalone_sta == 0 &&
        (esp_wifi_get_ps(&ps) != 0 || ps > 1u))
        return 0x4019u;

    (void)esp_wifi_get_ps(&g_mesh_init_ps_type);
    esp_mesh_sta_disassoc();
    esp_mesh_ie_init();

    if (g_is_standalone_sta == 0)
        esp_mesh_map_deauth(NULL, 6);

    mesh_wifi_event_init();

    void *mutex = ((osi_mutex_create_fn)g_osi_funcs_p[OSI_MUTEX_CREATE])();
    s_mesh_send_mutex = mutex;
    if (mutex == NULL)
        return 0x4007u;

    uint32_t depth = g_mesh_xon_cfg_qsize << 1;
    mesh_myself_mbox[8] |= 1u;

    if (esp_mesh_create_mbox(mesh_myself_mbox, depth, 4) != 0 ||
        esp_mesh_create_mbox(mesh_tcpip_mbox, g_mesh_xon_cfg_qsize << 1, 4) != 0 ||
        esp_mesh_create_mbox(mesh_xmit_state_mbox, 32, 4) != 0)
        return 0x4007u;

    if (esp_mesh_route_init() != 0 ||
        esp_mesh_send_block_init() != 0 ||
        esp_mesh_tx_task_init() != 0 ||
        esp_mesh_rx_task_init() != 0 ||
        esp_mesh_nwk_task_init() != 0) {
        (void)esp_mesh_stop();
        return UINT32_MAX;
    }

    g_is_mesh_started = 1;
    esp_mesh_send_event_internal(0, NULL, 0);
    return 0;
}
