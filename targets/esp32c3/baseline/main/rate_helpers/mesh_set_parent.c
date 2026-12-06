/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];
extern uint16_t g_mesh_max_layer;
extern uint8_t g_is_standalone_sta;
extern uint8_t g_is_root_fixed;
extern uint8_t g_is_wifi_connecting;
extern uint8_t g_is_wifi_disconnecting;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_manual_nwk[8];
extern uint8_t g_mesh_current_parent[92];
extern uint32_t g_mesh_is_root;

extern uint32_t chm_check_channel_is_valid(uint32_t);
extern uint32_t esp_wifi_set_mode(uint32_t);
extern uint32_t esp_wifi_get_mode(uint32_t *);
extern void esp_wifi_set_non_mesh_connections(uint32_t);
extern const char *mesh_ie_type2str(uint8_t);
extern void mesh_set_self_organized(uint32_t, uint32_t, uint32_t);
extern uint32_t esp_wifi_disconnect(void);
extern uint32_t esp_wifi_get_config(uint32_t, void *);
extern uint32_t esp_wifi_set_config(uint32_t, const void *);
extern uint32_t esp_mesh_channel_enable_jp(void);
extern void esp_mesh_set_ap_password(const void *, size_t);
extern void esp_mesh_send_event_internal(uint32_t, const void *, size_t);
extern uint32_t esp_mesh_set_id(const void *);
extern uint32_t esp_mesh_set_router(const void *);
extern uint32_t esp_mesh_is_nwk_inited(void);
extern void esp_mesh_recv_release(uint32_t);
extern void mesh_nwk_manual_networking(void *);

/* Keep the explicit libc calls even when compiling with builtins enabled. */
extern void *mp_memset(void *, int, size_t) __asm__("memset");
extern void *mp_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern size_t mp_strnlen(const char *, size_t) __asm__("strnlen");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

#define MESH_LOG(format, ...)                                                \
    do {                                                                     \
        if (g_log_level > 2) {                                               \
            void **osi = g_osi_funcs_p;                                      \
            if (osi != NULL) {                                               \
                mesh_log_fn log_fn = (mesh_log_fn)osi[83];                     \
                if (log_fn != NULL) {                                        \
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();     \
                    log_fn(3, mesh_tag, (format), timestamp, __VA_ARGS__);   \
                }                                                            \
            }                                                                \
        }                                                                    \
    } while (0)

/*
 * The supplied one-argument prototype does not describe the retail ABI:
 * the disassembly consumes a0, a1, a2, and a3. Export the requested symbol
 * with those four RV32 argument slots. A caller supplying only a0 can
 * reproduce the null-input path, but not the non-null paths.
 */
uint32_t mesh_set_parent_rv32(uint32_t, uint32_t, uint32_t, int32_t)
    __asm__("mesh_set_parent");

uint32_t mesh_set_parent_rv32(uint32_t config_addr, uint32_t id_addr,
                             uint32_t type, int32_t layer)
{
    enum { INVALID_ARG = 0x4008, STA = 0, AP = 1 };
    _Alignas(8) uint8_t router[104];
    _Alignas(8) uint8_t config[184];
    const uint8_t *parent = (const uint8_t *)(uintptr_t)config_addr;
    const char *password;
    unsigned char *root = (unsigned char *)&g_mesh_is_root;
    uint32_t rc;
    uint32_t mode;
    uint8_t channel;
    int channel_changed;

    if (config_addr == 0) {
        MESH_LOG("I (%d) %s: %s %u null args\n",
                 mesh_tag, "mesh.c", 0x85eu);
        return INVALID_ARG;
    }

    mp_memset(router, 0, sizeof router);
    channel = parent[107];
    if (channel != 0 && !chm_check_channel_is_valid(channel)) {
        MESH_LOG("I (%d) %s: [CONFIG]invalid channel:%d\n",
                 mesh_tag, parent[107]);
        return INVALID_ARG;
    }
    if (mp_strnlen((const char *)parent, 32) == 0) {
        MESH_LOG("I (%d) %s: [CONFIG]set parent->sta.ssid to be a valid value\n",
                 mesh_tag);
        return INVALID_ARG;
    }

    password = (const char *)parent + 32;
    if (*(const alias_u32 *)(g_mesh_ext_cfg + 200) == 0 &&
        type != 1 && mp_strnlen(password, 64) != 0) {
        MESH_LOG("I (%d) %s: [CONFIG]set authmode for the device softAP mode\n",
                 mesh_tag);
        return INVALID_ARG;
    }

    g_is_standalone_sta = 0;
    switch (type) {
    case 1:
        if (layer != 1)
            return INVALID_ARG;
        break;
    case 2:
        if (layer >= (int32_t)g_mesh_max_layer || layer == 1)
            return INVALID_ARG;
        break;
    case 3:
        rc = esp_wifi_set_mode(1);
        if (rc != 0) {
            MESH_LOG("I (%d) %s: [CONFIG]fail to set leaf(standalone station mode), err:0x%x\n",
                     mesh_tag, rc);
            return rc;
        }
        g_is_standalone_sta = 1;
        break;
    default:
        MESH_LOG("I (%d) %s: [CONFIG]invalid type:%d\n", mesh_tag, type);
        return INVALID_ARG;
    }

    if (layer == 0 || layer > (int32_t)g_mesh_max_layer) {
        MESH_LOG("I (%d) %s: [CONFIG]invalid layer:%d, max_layer:%d\n",
                 mesh_tag, layer, g_mesh_max_layer);
        return INVALID_ARG;
    }

    if (type != 3 && (esp_wifi_get_mode(&mode) != 0 || mode != 3)) {
        rc = esp_wifi_set_mode(3);
        esp_wifi_set_non_mesh_connections(g_mesh_ext_cfg[188]);
        if (rc != 0) {
            MESH_LOG("I (%d) %s: [CONFIG]fail to set %d(AP+STA mode), err:0x%x\n",
                     mesh_tag, mesh_ie_type2str((uint8_t)type), rc);
            return rc;
        }
    }

    *(alias_u32 *)(g_mesh_manual_nwk + 0) = 0;
    *(alias_u32 *)(g_mesh_manual_nwk + 4) = 0;
    mesh_set_self_organized(0, 0, 0);

    if (g_is_wifi_connecting || g_is_wifi_disconnecting) {
        g_mesh_manual_nwk[6] = 0;
    } else {
        uint8_t connected = g_is_wifi_connected;
        g_mesh_manual_nwk[6] = 1;
        if (connected && esp_wifi_disconnect() == 0) {
            g_is_wifi_disconnecting = 1;
            g_mesh_manual_nwk[6] = 0;
        }
    }

    if (esp_wifi_get_config(AP, config) != 0) {
        MESH_LOG("I (%d) %s: [CONFIG]fail to get softAP configuration, err:0x%x\n",
                 mesh_tag, 1u);
        return 1;
    }

    channel = parent[107];
    channel_changed = config[97] != channel;
    if (channel_changed && channel == 14) {
        rc = esp_mesh_channel_enable_jp();
        if (rc != 0)
            return rc;
    }

    if (channel_changed || (type != 1 && mp_strnlen(password, 64) != 0)) {
        if (type != 1 && mp_strnlen(password, 64) != 0) {
            *(alias_u32 *)(config + 100) =
                *(const alias_u32 *)(g_mesh_ext_cfg + 200);
            mp_memcpy(config + 32, password, mp_strnlen(password, 64));
        }

        config[97] = parent[107];
        if (esp_wifi_set_config(AP, config) != 0)
            return 1;

        if (type != 1) {
            size_t len = mp_strnlen(password, 64);
            if (len != 0)
                esp_mesh_set_ap_password(password, len);
        }

        if (channel_changed) {
            uint8_t event_channel = parent[107];
            esp_mesh_send_event_internal(2, &event_channel, 1);
        }
    }

    if (id_addr != 0) {
        rc = esp_mesh_set_id((const void *)(uintptr_t)id_addr);
        if (rc != 0)
            return rc;
    }

    if (type == 1) {
        if (layer != 1)
            return INVALID_ARG;

        router[32] = (uint8_t)mp_strnlen((const char *)parent, 32);
        mp_memcpy(router, parent, router[32]);
        if (parent[100] != 0)
            mp_memcpy(router + 33, parent + 101, 6);
        mp_memcpy(router + 39, password, 64);

        rc = esp_mesh_set_router(router);
        if (rc != 0)
            return rc;

        *root = 1;
        g_is_root_fixed = 1;
    }

    *(alias_u16 *)(g_mesh_manual_nwk + 4) = (uint16_t)layer;
    *(alias_u32 *)(g_mesh_manual_nwk + 0) = type;
    mp_memcpy(config, parent, sizeof config);
    if (parent[100] == 0)
        mp_memset(config + 101, 0, 6);

    rc = esp_wifi_set_config(STA, config);
    if (rc != 0)
        return rc;

    mp_memset(g_mesh_current_parent, 0, sizeof g_mesh_current_parent);
    if (parent[100] != 0)
        mp_memcpy(g_mesh_current_parent, parent + 101, 6);
    mp_memcpy(g_mesh_current_parent + 6, parent, 33);

    if (*root != 0)
        g_mesh_ext_cfg[196] &= (uint8_t)~2u;

    if (esp_mesh_is_nwk_inited()) {
        if (*root == 0)
            esp_mesh_recv_release(1);
        mesh_nwk_manual_networking(g_mesh_manual_nwk);
    }

    return 0;
}
