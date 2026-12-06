/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_standalone_sta;
extern void **g_osi_funcs_p;

extern void mesh_nwk_process_reselect(uint32_t, uint32_t, uint32_t);
extern int esp_wifi_set_mode(int);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t mesh_alias_u32 __attribute__((__may_alias__));

static const char mesh_tag[] = "mesh";
static const char router_switch_fmt[] =
    "I (%d) %s: <MESH_NWK_PARENT_SELECTION>router"
    "<cfg:%02x:%02x:%02x:%02x:%02x:%02x> is allowed to switch, "
    "find routers with SSID:%s\n";
static const char channel_switch_fmt[] =
    "I (%d) %s: <MESH_NWK_PARENT_SELECTION>channel<cfg:%d> "
    "is allowed to switch, do a full channel scan\n";

static int configured_router_is_zero(void)
{
    /* Keep the external comparison call even with builtin optimization. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    return compare(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) == 0;
}

uint32_t mesh_nwk_process_allow_switch(void *arg0, void *arg1,
                                       uint32_t arg2, uint32_t arg3)
{
    unsigned char *out = arg0;
    uint8_t channel;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    /* The original reads only the low byte of this little-endian symbol. */
    if (*(const unsigned char *)&g_mesh_is_root != 0 &&
        (g_mesh_ext_cfg[196] & 2u) == 0 &&
        (g_mesh_ext_cfg[115] != 0 || configured_router_is_zero())) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t stamp = ((mesh_timestamp_fn)osi[85])();
                log(3, mesh_tag, router_switch_fmt, (int32_t)stamp, mesh_tag,
                    (unsigned)g_mesh_ext_cfg[45],
                    (unsigned)g_mesh_ext_cfg[46],
                    (unsigned)g_mesh_ext_cfg[47],
                    (unsigned)g_mesh_ext_cfg[48],
                    (unsigned)g_mesh_ext_cfg[49],
                    (unsigned)g_mesh_ext_cfg[50],
                    (const char *)(g_mesh_ext_cfg + 12));
            }
        }
        mesh_nwk_process_reselect(1, 0, 0);
    }

    channel = 0;
    if (g_mesh_ext_cfg[5] == 0 &&
        (channel = g_mesh_ext_cfg[4]) != 0) {
        /* Retain the configured channel. */
    } else {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t stamp = ((mesh_timestamp_fn)osi[85])();
                log(3, mesh_tag, channel_switch_fmt, (int32_t)stamp, mesh_tag,
                    (int)g_mesh_ext_cfg[4]);
            }
        }
        channel = 0;
    }

    out[5] = channel;
    out[4] = (g_mesh_ext_cfg[196] & 2u) ? 2 : 3;
    *(mesh_alias_u32 *)out = 43;

    if (g_is_standalone_sta == 0)
        esp_wifi_set_mode(1);

    return 0;
}
