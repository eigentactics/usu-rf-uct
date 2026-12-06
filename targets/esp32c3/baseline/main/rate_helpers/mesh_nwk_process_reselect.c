/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_mesh_ext_cfg[208];
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, int);
extern void mesh_free(void *, const char *, int);
extern int32_t esp_wifi_get_config(int, void *);
extern int32_t esp_wifi_set_config(int, void *);
extern void esp_mesh_clear_parent(const char *, int);

/* Keep both calls to the external memset, even for constant lengths. */
extern void *mesh_reselect_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_u32_fn)(void);

enum {
    OSI_FREE_HEAP = 184 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4,
    WIFI_CONFIG_SIZE = 184,
    WIFI_IF_STA = 0
};

static const char reselect_caller[] = "mesh_nwk_process_reselect";
static const char mesh_tag[] = "mesh";
static const char source_file[] = "mesh_network.c";

static const char *root_description(void)
{
    return *(const unsigned char *)&g_mesh_is_root ? "root" : "non-root";
}

static void log_config_error(const char *format, int32_t error)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    log_fn log = (log_fn)osi[OSI_LOG_WRITE];
    if (log == NULL)
        return;

    uint32_t timestamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
    const char *role = root_description();
    const char *parent_note = *(const unsigned char *)&g_mesh_self_organized
                            ? "" : ", parent is designated";
    log(3, mesh_tag, format, (int32_t)timestamp, mesh_tag,
        role, parent_note, (uint32_t)error);
}

uint32_t mesh_nwk_process_reselect(uint32_t need_reselect,
                                   uint32_t event,
                                   uint32_t event_data)
{
    uint8_t *config = mesh_malloc(WIFI_CONFIG_SIZE, reselect_caller, 401);
    if (config == NULL) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            log_fn log = (log_fn)osi[OSI_LOG_WRITE];
            if (log != NULL) {
                uint32_t timestamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                uint32_t heap = ((osi_u32_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
                log(1, mesh_tag,
                    "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n",
                    (int32_t)timestamp, mesh_tag, source_file, 403,
                    WIFI_CONFIG_SIZE, (int32_t)heap);
            }
        }
        return UINT32_MAX;
    }

    mesh_reselect_memset(config, 0, WIFI_CONFIG_SIZE);
    int32_t error = esp_wifi_get_config(WIFI_IF_STA, config);
    if (error != 0) {
        log_config_error(
            "I (%d) %s: <MESH_NWK_PARENT_DISCONNECTED>fail to get station configuration, %s, %serr:0x%x\n",
            error);

        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            log_fn log = (log_fn)osi[OSI_LOG_WRITE];
            if (log != NULL) {
                uint32_t timestamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                    (int32_t)timestamp, mesh_tag, source_file, 416);
            }
        }

        mesh_free(config, reselect_caller, 417);
        return UINT32_MAX;
    }

    if (need_reselect == 2) {
        config[107] = 0;
    } else {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_fn log = (log_fn)osi[OSI_LOG_WRITE];
                if (log != NULL) {
                    uint32_t timestamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                    log(3, mesh_tag,
                        "I (%d) %s: <MESH_NWK_PARENT_DISCONNECTED>%s, need_reselect:%d\n",
                        (int32_t)timestamp, mesh_tag, root_description(),
                        (int32_t)need_reselect);
                }
            }
        }

        config[100] = 0;
        mesh_reselect_memset(config + 101, 0, 6);

        volatile uint8_t *flags = g_mesh_ext_cfg + 196;
        *flags = (uint8_t)(*flags & 0xfeu);
        *(volatile alias_u16 *)(g_mesh_ext_cfg + 190) = 0;
        *(volatile alias_u16 *)(g_mesh_ext_cfg + 192) = 0;
        *(volatile alias_u16 *)(g_mesh_ext_cfg + 194) = 0;

        if (event == 5 && event_data != 0) {
            volatile uint8_t *data = (volatile uint8_t *)(uintptr_t)event_data;
            uint8_t type = (*flags & 2u) ? 2u : 3u;
            data[5] = 0;
            data[4] = type;
            *(volatile alias_u32 *)data = 43;
            esp_mesh_clear_parent(reselect_caller, 451);
        }
    }

    error = esp_wifi_set_config(WIFI_IF_STA, config);
    if (error != 0) {
        log_config_error(
            "I (%d) %s: <MESH_NWK_PARENT_DISCONNECTED>fail to set station configuration, %s, %serr:0x%x\n",
            error);
    }

    mesh_free(config, reselect_caller, 469);
    return 0;
}
