/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_conn_leave[712];
extern uint8_t mesh_self_xonseq[12];
extern void *mesh_conn_mutex;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, int);
extern uint32_t mesh_mutex_unlock(void *, const char *, int);

/* The original returns the RV32 a0 word left by its last call. */
typedef uint32_t (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);

static const char tag[] = "mesh";
static const char file[] = "mesh_parent.c";

static const char address_format[] =
    "W (%d) %s: [%s,%d] %02x:%02x:%02x:%02x:%02x:%02x\n";
static const char join_format[] =
    "W (%d) %s: [%s,%d] %s,%d[join]cidx[%d]%02x:%02x:%02x:%02x:%02x:%02x"
    "[pendingQ:%d/%d], seqno(%d-%d)\n";
static const char leave_format[] =
    "W (%d) %s: [%s,%d] %s,%d[leave]cidx[%d]%02x:%02x:%02x:%02x:%02x:%02x"
    "[pendingQ:%d/%d], seqno(%d-%d)\n";
static const char self_format[] =
    "W (%d) %s: [%s,%d] %s,%d[self][pendingQ:%d/%d], seqno(%d-%d), "
    "total pendingQ:%d\n";

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t load_word(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static uint32_t seq_distance(uint32_t first, uint32_t second)
{
    if (first < second)
        first += UINT32_C(0x0ffffffe);
    return first - second;
}

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static void scan_pending(const uint8_t *records, int joined,
                         const char *caller, uint32_t caller_line,
                         uint32_t *total, uint32_t *result)
{
    for (int index = 0; index < 10; ++index) {
        const uint8_t *p = records + 64 * index;

        if (joined) {
            if ((*(const alias_u16 *)(p + 6) & 1u) == 0)
                continue;
        } else if (p[16] == 0) {
            continue;
        }

        uint32_t first = load_word(p + 8);
        uint32_t second = load_word(p + 12);
        uint32_t distance = seq_distance(first, second);
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            log_fn log = (log_fn)osi[83];
            if (log != 0) {
                uint32_t now = ((timestamp_fn)osi[85])();
                *result = log(2, tag, joined ? join_format : leave_format,
                              (int32_t)now, tag, file,
                              joined ? 0x1e56 : 0x1e66,
                              caller, (int32_t)caller_line, index, MAC_ARGS(p),
                              (int)p[16], (int32_t)distance,
                              (int32_t)load_word(p + 8),
                              (int32_t)load_word(p + 12));
            }
        }

        *total += p[16];
    }
}

uint32_t print_txupQ_pending(void *address, void *caller_arg, uint32_t caller_line)
{
    const char *caller = caller_arg;
    uint32_t result = 0;
    uint32_t total = 0;

    if (address != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_fn log = (log_fn)osi[83];
            if (log != 0) {
                uint32_t now = ((timestamp_fn)osi[85])();
                const uint8_t *p = address;
                log(2, tag, address_format, (int32_t)now, tag, file, 0x1e4d,
                    MAC_ARGS(p));
            }
        }
    }

    mesh_mutex_lock(mesh_conn_mutex, __func__, 0x1e50);
    scan_pending(g_mesh_conn, 1, caller, caller_line, &total, &result);
    result = mesh_mutex_unlock(mesh_conn_mutex, __func__, 0x1e5f);

    scan_pending(mesh_conn_leave, 0, caller, caller_line, &total, &result);

    uint32_t first = load_word(mesh_self_xonseq);
    uint32_t second = load_word(mesh_self_xonseq + 4);
    uint32_t distance = seq_distance(first, second);
    void **osi = g_osi_funcs_p;

    if (osi != 0) {
        log_fn log = (log_fn)osi[83];
        if (log != 0) {
            uint32_t combined = total + mesh_self_xonseq[8];
            uint32_t now = ((timestamp_fn)osi[85])();
            result = log(2, tag, self_format, (int32_t)now, tag, file, 0x1e74,
                         caller, (int32_t)caller_line, (int)mesh_self_xonseq[8],
                         (int32_t)distance,
                         (int32_t)load_word(mesh_self_xonseq),
                         (int32_t)load_word(mesh_self_xonseq + 4),
                         (int32_t)combined);
        }
    }

    return result;
}
