/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_tx_mbox[168];
extern void **g_osi_funcs_p;

/* Preserve the RV32 a0 value even on paths with no final flush. */
extern uint32_t mesh_get_tx_pending(uint32_t *pending);
extern uint32_t mesh_flush_txQ(uint8_t tid, uint32_t count);

typedef uint32_t (*queue_count_fn)(void *);
typedef uint32_t (*log_time_fn)(void);
typedef uint32_t (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef void *queue_handle __attribute__((__may_alias__));

static uint32_t queue_count_at(unsigned offset)
{
    queue_count_fn count = (queue_count_fn)g_osi_funcs_p[120 / 4];
    return count(*(const queue_handle *)(mesh_tx_mbox + offset));
}

uint32_t mesh_tx_tid_stop(uint32_t selector)
{
    static const char tag[] = "mesh";
    uint32_t pending[8];
    uint32_t result = mesh_get_tx_pending(pending);

    if (selector == 0) {
        uint32_t xon_req = queue_count_at(72);
        uint32_t xon_rsp = queue_count_at(84);
        uint32_t ps_active = queue_count_at(144);
        uint32_t ps_tx = queue_count_at(120);
        uint32_t mgmt = pending[4];
        uint32_t bcast = pending[5];
        uint32_t down = pending[2];
        uint32_t down_be = pending[3];

        result = ps_tx;
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn write_log = (log_write_fn)osi[332 / 4];
                if (write_log != 0) {
                    uint32_t timestamp = ((log_time_fn)osi[340 / 4])();
                    result = write_log(
                        3, tag,
                        "I (%d) %s: %d<flush>xon(req:%d, rsp:%d), mgmt:%d, "
                        "bcast:%d, down:%d, donw-be:%d, ps(active:%d, tx:%d)\n",
                        timestamp, tag, 1936, (int32_t)xon_req,
                        (int32_t)xon_rsp, (int32_t)mgmt, (int32_t)bcast,
                        (int32_t)down, (int32_t)down_be, (int32_t)ps_active,
                        (int32_t)ps_tx);
                }
            }
        }

        if (xon_req != 0)
            result = mesh_flush_txQ(1, xon_req);
        if (xon_rsp != 0)
            result = mesh_flush_txQ((uint8_t)(2u * g_mesh_ext_cfg[189] + 1u),
                                    xon_rsp);
        if (mgmt != 0)
            result = mesh_flush_txQ(5, mgmt);
        if (bcast != 0)
            result = mesh_flush_txQ(8, bcast);
        if (down != 0)
            result = mesh_flush_txQ(1, down);
        if (down_be != 0)
            result = mesh_flush_txQ(2, down_be);
        if (ps_active != 0)
            result = mesh_flush_txQ(12, ps_active);
        if (ps_tx != 0)
            return mesh_flush_txQ(10, ps_tx);
    } else if (selector == 1) {
        uint32_t ps_active = queue_count_at(156);
        uint32_t ps_tx = queue_count_at(132);
        uint32_t up_be = pending[1];

        result = ps_tx;
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn write_log = (log_write_fn)osi[332 / 4];
                if (write_log != 0) {
                    uint32_t timestamp = ((log_time_fn)osi[340 / 4])();
                    result = write_log(
                        3, tag,
                        "I (%d) %s: %d<flush>up:%d, up-be:%d, "
                        "ps(active:%d, tx:%d)\n",
                        timestamp, tag, 1970, (int32_t)pending[0],
                        (int32_t)up_be, (int32_t)ps_active, (int32_t)ps_tx);
                }
            }
        }

        if (up_be != 0)
            result = mesh_flush_txQ(0, up_be);
        if (ps_active != 0)
            result = mesh_flush_txQ(13, ps_active);
        if (ps_tx != 0)
            return mesh_flush_txQ(11, ps_tx);
    }

    return result;
}
