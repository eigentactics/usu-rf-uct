/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_mesh_ext_crypto_config[36];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_set_ie_crypto_funcs(uint32_t funcs_word);
extern uint32_t mesh_set_io_process(void *request);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_osi_hook_fn)(void);
typedef uint32_t mesh_alias_word __attribute__((__may_alias__));

static void log_ie_crypto_status(uint32_t status, int not_inited)
{
    static const char tag[] = "mesh";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2u)
        return;

    osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    log = (mesh_log_fn)osi[83];
    if (log == 0)
        return;

    timestamp = ((mesh_timestamp_fn)osi[85])();
    if (not_inited) {
        log(3u, tag, "I (%d) %s: mesh is not inited\n",
            (int)timestamp, tag);
    } else {
        log(3u, tag,
            "I (%d) %s: [CONFIG]fail to set IE crypto funcs, err:0x%x\n",
            (int)timestamp, tag, (unsigned)status);
    }
}

uint32_t esp_mesh_set_ie_crypto_funcs(void);

/* The retail entry point consumes the incoming a0 despite the supplied
 * void prototype. Bind a one-word RV32 ABI entry to the same ELF symbol. */
uint32_t mesh_ie_crypto_entry(uint32_t funcs_word)
    __asm__("esp_mesh_set_ie_crypto_funcs");

uint32_t mesh_ie_crypto_entry(uint32_t funcs_word)
{
    if (g_is_mesh_inited == 0) {
        log_ie_crypto_status(0x4002u, 1);
        return 0x4002u;
    }

    if (g_mesh_ext_cfg[0] != 0) {
        uint32_t request[5] = {0};
        uint32_t status;

        if (esp_mesh_is_nwk_inited() == 0) {
            status = mesh_set_ie_crypto_funcs(funcs_word);
        } else {
            void *task = ((void *(*)(void))g_osi_funcs_p[41])();
            if (esp_mesh_is_nwk_running(task) != 0) {
                status = mesh_set_ie_crypto_funcs(funcs_word);
            } else {
                request[0] = 5u;
                request[1] = funcs_word;
                status = mesh_set_io_process(request);
            }
        }

        if (status != 0) {
            log_ie_crypto_status(status, 0);
            return status;
        }
    }

    *(mesh_alias_word *)(s_mesh_ext_crypto_config + 32) = funcs_word;
    return 0;
}
