/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_inited;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_mesh_ie_crypto_plain_key[65];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern void mesh_set_ie_crypto_key(const uint8_t *key, uint32_t length);

struct mesh_key_io_request {
    uint32_t operation;
    const uint8_t *key;
    uint32_t reserved[3];
};

extern uint32_t mesh_set_io_process(struct mesh_key_io_request *request);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void *(*mesh_current_task_fn)(void);

static void log_key_error(uint32_t status, int io_failure)
{
    static const char tag[] = "mesh";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2)
        return;

    osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    log = (mesh_log_fn)osi[332 / 4];
    if (log == NULL)
        return;

    timestamp = ((mesh_timestamp_fn)osi[340 / 4])();

    if (io_failure) {
        log(3, tag, "I (%d) %s: [CONFIG]fail to set IE crypto key, err:0x%x\n",
            (int)timestamp, tag, (unsigned)status);
    } else if (status == 0x4002u) {
        log(3, tag, "I (%d) %s: mesh is not inited\n",
            (int)timestamp, tag);
    } else {
        log(3, tag, "I (%d) %s: %s %u null args\n",
            (int)timestamp, tag, "mesh.c", 0xb02u);
    }
}

/* The RV32 implementation reads the key from a0 and its length from a1. */
uint32_t esp_mesh_set_ie_crypto_key(const uint8_t *key, uint32_t length)
{
    if (g_is_mesh_inited == 0) {
        log_key_error(0x4002u, 0);
        return 0x4002u;
    }

    if (key == NULL) {
        log_key_error(0x4008u, 0);
        return 0x4008u;
    }

    if (length - 8u > 56u)
        return 0x4008u;

    if (g_mesh_ext_cfg[0] != 0) {
        struct mesh_key_io_request request = {0};

        if (esp_mesh_is_nwk_inited() == 0) {
            mesh_set_ie_crypto_key(key, length);
        } else {
            void *task = ((mesh_current_task_fn)g_osi_funcs_p[164 / 4])();

            if (esp_mesh_is_nwk_running(task) != 0) {
                mesh_set_ie_crypto_key(key, length);
            } else {
                uint32_t status;

                request.operation = 6;
                request.key = key;
                status = mesh_set_io_process(&request);
                if (status != 0) {
                    log_key_error(status, 1);
                    return status;
                }
            }
        }
    }

    memcpy(s_mesh_ie_crypto_plain_key, key, length);
    s_mesh_ie_crypto_plain_key[length] = 0;
    return 0;
}
