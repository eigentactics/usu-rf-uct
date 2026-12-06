/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_self_xonseq[12];
extern void *mesh_conn_mutex;
extern uint8_t g_mesh_conn[712];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int esp_mesh_match_self(const void *);
extern int esp_mesh_get_child_idx(const void *);
extern void mesh_mutex_lock(void *, const char *, int);
extern void mesh_mutex_unlock(void *, const char *, int);
extern void print_txupQ_pending(const void *, const char *, int);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char function_name[] = "esp_mesh_available_txupQ_num";
static const char log_tag[] = "mesh";

static uint32_t load_word(const void *p)
{
    return *(const mesh_word_t *)p;
}

static void *tx_mutex(void)
{
    return (void *)(uintptr_t)load_word(mesh_tx_task + 28);
}

uint32_t esp_mesh_available_txupQ_num(void *address, void *sequence_out,
                                     uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started || address == NULL)
        return UINT32_C(0x4004);

    const uint8_t *mac = address;
    int32_t divisor = 2 * (int32_t)g_mesh_ext_cfg[189] + 1;
    uint32_t quota = (uint32_t)((int32_t)g_mesh_xon_cfg_qsize / divisor);
    uint32_t sequence;
    uint32_t available;

    if (esp_mesh_match_self(mac) ||
        memcmp(mac, g_mesh_current_parent, 6) == 0) {
        mesh_mutex_lock(tx_mutex(), function_name, 1797);
        sequence = load_word(mesh_self_xonseq);
        available = quota - mesh_self_xonseq[8];
        mesh_mutex_unlock(tx_mutex(), function_name, 1801);
    } else {
        mesh_mutex_lock(mesh_conn_mutex, function_name, 1803);
        int index = esp_mesh_get_child_idx(mac);

        if (index == -1) {
            mesh_mutex_unlock(mesh_conn_mutex, function_name, 1810);

            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log_write = (mesh_log_fn)osi[83];
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                    log_write(3, log_tag,
                              "I (%d) %s: %d[XON]async, from child "
                              "%02x:%02x:%02x:%02x:%02x:%02x\n",
                              (int)timestamp, log_tag, 1812,
                              (unsigned)mac[0], (unsigned)mac[1],
                              (unsigned)mac[2], (unsigned)mac[3],
                              (unsigned)mac[4], (unsigned)mac[5]);
                }
            }
            return UINT32_MAX;
        }

        const uint8_t *child = g_mesh_conn + ((uint32_t)index << 6);
        sequence = load_word(child + 8);
        available = quota - child[16];
        mesh_mutex_unlock(mesh_conn_mutex, function_name, 1808);
    }

    if (available & UINT32_C(0x80000000)) {
        print_txupQ_pending(mac, function_name, 1833);
        available = 0;

        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log_write = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
            log_write(1, log_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                      (int)timestamp, log_tag, "mesh_schedule.c", 1835);
        }
    }

    if (sequence_out != NULL)
        *(mesh_word_t *)sequence_out = sequence;

    return available;
}
