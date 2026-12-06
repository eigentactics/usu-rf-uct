/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_nvs_handle;
extern void *mesh_nvs_settings;
extern void *g_mesh_nvs_settings;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_get_storage(void);
extern const char *nvs_op2str(uint32_t op);

typedef int32_t (*nvs_commit_fn)(uint32_t);
typedef int32_t (*nvs_set_blob_fn)(uint32_t, const char *, const void *, size_t);
typedef int32_t (*nvs_get_blob_fn)(uint32_t, const char *, void *, size_t *);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

enum {
    OSI_NVS_COMMIT = 300 / 4,
    OSI_NVS_SET_BLOB = 304 / 4,
    OSI_NVS_GET_BLOB = 308 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static unsigned load_setting(const unsigned char *p, size_t width)
{
    return width == 2 ? *(const alias_u16 *)p : *p;
}

static void store_setting(unsigned char *p, size_t width, unsigned value)
{
    if (width == 2)
        *(alias_u16 *)p = (uint16_t)value;
    else
        *p = (unsigned char)value;
}

uint32_t esp_mesh_nvs_operate(uint32_t arg)
{
    const unsigned char *request = (const unsigned char *)(uintptr_t)arg;
    static const char tag[] = "mesh";

    if (esp_mesh_get_storage() != 0)
        return 0;

    uint32_t handle = (uint32_t)(uintptr_t)mesh_nvs_handle;
    if (handle == UINT32_MAX) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG_WRITE];
            if (log != NULL) {
                uint32_t timestamp = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                const char *name = nvs_op2str(*(const alias_u32 *)request);
                log(2, tag,
                    "W (%d) %s: [%s,%d] <nvs>%s, invalid mesh_nvs_handle\n",
                    (int)timestamp, tag, "mesh_config.c", 82, name);
            }
        }
        return 1;
    }

    uint32_t op = *(const alias_u32 *)request;
    if (op > 5)
        return 0;

    if (op == 4) {
        ((nvs_set_blob_fn)g_osi_funcs_p[OSI_NVS_SET_BLOB])(
            handle, "MLAYER", &g_mesh_max_layer, 2);
        ((nvs_commit_fn)g_osi_funcs_p[OSI_NVS_COMMIT])(
            (uint32_t)(uintptr_t)mesh_nvs_handle);
        return 0;
    }

    if (op == 5) {
        size_t length = 0;
        ((nvs_get_blob_fn)g_osi_funcs_p[OSI_NVS_GET_BLOB])(
            handle, "MLAYER", &g_mesh_max_layer, &length);
        return 0;
    }

    size_t width = op < 2 ? 2 : 1;
    size_t offset = op < 2 ? 0 : 2;
    const char *key = op < 2 ? "LAYER" : "ASSOC";
    unsigned char *cached = (unsigned char *)&mesh_nvs_settings + offset;
    const unsigned char *value;
    int32_t read_status = 0;

    if ((op & 1u) == 0) {
        value = request + 4;
        if (load_setting(cached, width) == load_setting(value, width))
            return 0;

        int32_t set_status =
            ((nvs_set_blob_fn)g_osi_funcs_p[OSI_NVS_SET_BLOB])(
                handle, key, value, width);
        int32_t commit_status =
            ((nvs_commit_fn)g_osi_funcs_p[OSI_NVS_COMMIT])(
                (uint32_t)(uintptr_t)mesh_nvs_handle);
        if ((set_status | commit_status) == 0)
            store_setting(cached, width, load_setting(value, width));
    } else {
        unsigned char *destination =
            (unsigned char *)&g_mesh_nvs_settings + offset;
        size_t length = width;
        read_status = ((nvs_get_blob_fn)g_osi_funcs_p[OSI_NVS_GET_BLOB])(
            handle, key, destination, &length);
        value = destination;
        if (read_status == 0)
            store_setting(cached, width, load_setting(value, width));
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG_WRITE];
            if (log != NULL) {
                uint32_t timestamp = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                const char *name = nvs_op2str(*(const alias_u32 *)request);
                int setting = (int)load_setting(value, width);
                if (read_status == 0)
                    log(3, tag, "I (%d) %s: <nvs>%s:%d\n",
                        (int)timestamp, tag, name, setting);
                else
                    log(3, tag, "I (%d) %s: <nvs>%s:%d, err:0x%x\n",
                        (int)timestamp, tag, name, setting,
                        (unsigned)read_status);
            }
        }
    }

    return 0;
}
