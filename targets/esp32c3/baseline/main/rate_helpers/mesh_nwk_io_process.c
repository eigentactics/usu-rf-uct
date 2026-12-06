/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_stop_reconnection;
extern uint32_t s_mesh_io_error;

extern uint32_t mesh_set_self_organized(uint32_t, uint32_t, uint32_t);
extern uint32_t mesh_set_id(const void *);
extern uint32_t mesh_get_subnet_nodes_num(uint32_t, uint32_t);
extern uint32_t mesh_get_subnet_nodes_list(uint32_t, uint32_t, uint32_t);
extern uint32_t mesh_set_parent(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t mesh_set_ie_crypto_funcs(uint32_t);
extern uint32_t mesh_set_ie_crypto_key(const char *, size_t);
extern uint32_t mesh_set_type(uint32_t);
extern uint32_t mesh_set_router(uint32_t);
extern uint32_t mesh_switch_channel(const void *);
extern uint32_t mesh_look_for_network(void);
extern uint32_t mesh_ps_get_duties(uint32_t);
extern const char *io_cfg2str(uint32_t);
extern size_t strnlen(const char *, size_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef int (*mesh_log_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_io_file[] = "mesh_io.c";
static const char null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char new_id_fmt[] =
    "I (%d) %s: [IO]<%s>new mesh ID %02x:%02x:%02x:%02x:%02x:%02x\n";

static uint32_t mesh_io_word(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t mesh_nwk_io_process(uint32_t arg)
{
    const unsigned char *p = (const unsigned char *)(uintptr_t)arg;
    uint32_t result = 0;

    if (arg == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    int timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    log(3, mesh_tag, null_args_fmt, timestamp,
                        mesh_tag, mesh_io_file, 101u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    switch (mesh_io_word(p)) {
    case 0:
        result = mesh_set_self_organized(p[4], p[5], 2);
        break;
    case 1:
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    int timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    const char *operation = io_cfg2str(mesh_io_word(p));
                    log(3, mesh_tag, new_id_fmt, timestamp, mesh_tag, operation,
                        (unsigned)p[4], (unsigned)p[5], (unsigned)p[6],
                        (unsigned)p[7], (unsigned)p[8], (unsigned)p[9]);
                }
            }
        }
        result = mesh_set_id(p + 4);
        break;
    case 2:
        result = mesh_get_subnet_nodes_num(mesh_io_word(p + 4),
                                           mesh_io_word(p + 8));
        break;
    case 3:
        result = mesh_get_subnet_nodes_list(mesh_io_word(p + 4),
                                            mesh_io_word(p + 12),
                                            mesh_io_word(p + 8));
        break;
    case 4:
        result = mesh_set_parent(mesh_io_word(p + 4), mesh_io_word(p + 8),
                                 mesh_io_word(p + 12), mesh_io_word(p + 16));
        break;
    case 5:
        result = mesh_set_ie_crypto_funcs(mesh_io_word(p + 4));
        break;
    case 6: {
        const char *key = (const char *)(uintptr_t)mesh_io_word(p + 4);
        size_t length = strnlen(key, 32);
        result = mesh_set_ie_crypto_key(key, length);
        break;
    }
    case 7:
        g_mesh_stop_reconnection = p[4];
        break;
    case 8:
        result = mesh_set_type(mesh_io_word(p + 4));
        break;
    case 9:
        result = mesh_set_router(mesh_io_word(p + 4));
        break;
    case 10:
        result = mesh_switch_channel(p + 4);
        break;
    case 11:
        result = mesh_look_for_network();
        break;
    case 12:
        result = mesh_ps_get_duties(mesh_io_word(p + 4));
        break;
    default:
        break;
    }

    s_mesh_io_error = result;
    return result;
}
