/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_inited;
extern void *s_mesh_stop_mutex;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_init_ps_type;
extern void *mesh_ioctl_sem;
extern void *mesh_xmit_sem;

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_manual_nwk[8];
extern uint8_t g_mesh_cfg_attemps[16];
extern uint32_t g_mesh_monitor_parent_beacon_count;
extern uint8_t s_mesh_ext_crypto_config[36];
extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t g_mesh_is_root;
extern uint8_t g_is_root_fixed;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_is_standalone_sta;
extern uint32_t g_mesh_root_healing_delay;
extern uint32_t g_mesh_passive_scan_time;
extern uint32_t g_mesh_rt_capacity;
extern uint32_t g_mesh_cfg_vote_percent;
extern uint8_t g_mesh_ann_interval[8];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_stop_reconnection;
extern uint32_t g_mesh_topology;

extern int32_t esp_mesh_get_beacon_interval(int32_t *);
extern int32_t esp_mesh_set_beacon_interval(int32_t);
extern int32_t esp_wifi_get_mode(uint32_t *);
extern int32_t esp_wifi_set_mode(uint32_t);
extern uint32_t esp_mesh_get_storage(void);
extern int32_t esp_mesh_nvs_init(void);
extern void mesh_set_default_rssi_threshold(void);

typedef void *(*mesh_mutex_create_fn)(void);
typedef void *(*mesh_sem_create_fn)(uint32_t, uint32_t);
typedef void (*mesh_sem_delete_fn)(void *);

static inline void store_le32(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
    dst[2] = (uint8_t)(value >> 16);
    dst[3] = (uint8_t)(value >> 24);
}

static inline int beacon_status_blocks_init(int32_t status)
{
    return (uint32_t)status - UINT32_C(0x3001) <= UINT32_C(1);
}

uint32_t esp_mesh_init(void)
{
    int32_t beacon_interval = 0;
    uint32_t mode;

    if (g_is_mesh_inited != 0)
        return 0;

    if (s_mesh_stop_mutex == NULL) {
        void *mutex = ((mesh_mutex_create_fn)g_osi_funcs_p[18])();
        s_mesh_stop_mutex = mutex;
        if (mutex == NULL)
            return UINT32_MAX;
    }

    if (beacon_status_blocks_init(esp_mesh_get_beacon_interval(&beacon_interval)))
        return UINT32_C(0x4001);

    int32_t default_interval = g_mesh_init_ps_type == 0 ? 100 : 300;
    if (beacon_interval != default_interval &&
        beacon_status_blocks_init(esp_mesh_set_beacon_interval(default_interval)))
        return UINT32_C(0x4001);

    if (esp_wifi_get_mode(&mode) != 0 || mode != 3)
        (void)esp_wifi_set_mode(3);

    if (esp_mesh_get_storage() == 0 && esp_mesh_nvs_init() != 0)
        return UINT32_MAX;

    void *ioctl_sem = ((mesh_sem_create_fn)g_osi_funcs_p[13])(1, 0);
    mesh_ioctl_sem = ioctl_sem;
    if (ioctl_sem == NULL)
        return UINT32_MAX;

    void *xmit_sem = ((mesh_sem_create_fn)g_osi_funcs_p[13])(1, 0);
    mesh_xmit_sem = xmit_sem;
    if (xmit_sem == NULL) {
        ((mesh_sem_delete_fn)g_osi_funcs_p[14])(mesh_ioctl_sem);
        mesh_ioctl_sem = NULL;
        return UINT32_MAX;
    }

    /* Keep both memset operations as external calls. */
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    call_memset(g_mesh_ext_cfg, 0, sizeof g_mesh_ext_cfg);
    store_le32(g_mesh_manual_nwk, 0);
    store_le32(g_mesh_manual_nwk + 4, 0);

    store_le32(g_mesh_cfg_attemps + 4, 15);
    store_le32(g_mesh_cfg_attemps + 8, 60);
    store_le32(g_mesh_cfg_attemps, 10);
    store_le32(g_mesh_cfg_attemps + 12, 10);
    g_mesh_monitor_parent_beacon_count = 10;
    call_memset(s_mesh_ext_crypto_config, 0, sizeof s_mesh_ext_crypto_config);

    store_le32(g_mesh_cfg_switch_parent, 60000);
    store_le32(g_mesh_cfg_switch_parent + 4, (uint32_t)-120);
    store_le32(g_mesh_cfg_switch_parent + 8, (uint32_t)-78);
    store_le32(g_mesh_cfg_switch_parent + 12, (uint32_t)-78);
    store_le32(g_mesh_cfg_switch_parent + 16, (uint32_t)-78);
    g_mesh_xon_cfg_qsize = 32;
    mesh_set_default_rssi_threshold();

    *(unsigned char *)&g_mesh_is_root = 0;
    g_is_root_fixed = 0;
    *(unsigned char *)&g_mesh_self_organized = 1;
    g_is_standalone_sta = 0;
    g_mesh_root_healing_delay = 6000;
    g_mesh_passive_scan_time = 300;
    g_mesh_rt_capacity = 300;
    g_mesh_cfg_vote_percent = UINT32_C(0x3f666666);
    store_le32(g_mesh_ann_interval + 4, 3000);
    store_le32(g_mesh_ann_interval, 500);
    g_mesh_max_layer = 25;
    g_mesh_stop_reconnection = 0;
    g_mesh_topology = 0;
    g_mesh_ext_cfg[188] = 0;
    g_is_mesh_inited = 1;

    return 0;
}
