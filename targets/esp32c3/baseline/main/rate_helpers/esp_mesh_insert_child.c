/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void esp_mesh_check_nonassociated_children(const uint8_t *addr);
extern uint32_t esp_mesh_txupQ_pending_get_cidx(const uint8_t *addr);
extern void esp_mesh_txupQ_pending_get_xonseq(uint32_t cidx, void *seq);
extern void esp_mesh_txupQ_pending_delete_child(uint32_t cidx);

/* Keep the original library calls even when their sizes are constant. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t mesh_halfword __attribute__((__may_alias__));
typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char same_fmt[] =
    "I (%d) %s: %d[rejoin]cidx[%d], %02x:%02x:%02x:%02x:%02x:%02x, "
    "pending:%d<in:%d, out:%d>\n";
static const char move_fmt[] =
    "I (%d) %s: %d[rejoin]cidx[%d-->%d], %02x:%02x:%02x:%02x:%02x:%02x, "
    "pending:%d<in:%d, out:%d>\n";
static const char leave_fmt[] =
    "I (%d) %s: %d[rejoin]cidx[leave:%d-->%d], %02x:%02x:%02x:%02x:%02x:%02x, "
    "pending:%d<in:%d, out:%d>\n";

static mesh_log_fn get_info_logger(int *timestamp)
{
    if (g_log_level <= 2)
        return NULL;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return NULL;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    *timestamp = (int)((mesh_timestamp_fn)osi[85])();
    return log;
}

static void log_rejoin(const char *fmt, int line, uint32_t from, uint32_t to,
                       const uint8_t *addr, const uint8_t *child)
{
    int timestamp;
    mesh_log_fn log = get_info_logger(&timestamp);
    if (log == NULL)
        return;

    int out = (int)*(const mesh_word *)(child + 12);
    int in = (int)*(const mesh_word *)(child + 8);
    int pending = child[16];

    if (fmt == same_fmt) {
        log(3, mesh_tag, fmt, timestamp, mesh_tag, line, (int)to,
            (unsigned)addr[0], (unsigned)addr[1], (unsigned)addr[2],
            (unsigned)addr[3], (unsigned)addr[4], (unsigned)addr[5],
            pending, in, out);
    } else {
        log(3, mesh_tag, fmt, timestamp, mesh_tag, line, (int)from, (int)to,
            (unsigned)addr[0], (unsigned)addr[1], (unsigned)addr[2],
            (unsigned)addr[3], (unsigned)addr[4], (unsigned)addr[5],
            pending, in, out);
    }
}

uint32_t esp_mesh_insert_child(uint32_t cidx, uint32_t addr_value)
{
    if (addr_value == 0) {
        int timestamp;
        mesh_log_fn log = get_info_logger(&timestamp);
        if (log != NULL) {
            log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                timestamp, mesh_tag, "mesh_parent.c", 0x1ea3u);
        }
        return 0x4008u;
    }

    if (cidx >= g_mesh_ext_cfg[189])
        return UINT32_MAX;

    const uint8_t *addr = (const uint8_t *)(uintptr_t)addr_value;
    uint8_t *child = g_mesh_conn + 64u * cidx;

    esp_mesh_check_nonassociated_children(addr);

    if ((*(const mesh_halfword *)(child + 6) & 1u) != 0 &&
        mesh_memcmp(child, addr, 6) == 0) {
        if (child[16] == 0) {
            *(mesh_word *)(child + 8) = 0;
            *(mesh_word *)(child + 12) = 0;
        } else {
            log_rejoin(same_fmt, 0x1eb9, cidx, cidx, addr, child);
        }
        goto finish;
    }

    *(mesh_word *)(child + 8) = 0;
    *(mesh_word *)(child + 12) = 0;
    *(mesh_word *)(child + 16) = 0;

    for (uint32_t i = 0; i < 10; ++i) {
        uint8_t *old = g_mesh_conn + 64u * i;
        if ((*(const mesh_halfword *)(old + 6) & 1u) == 0 ||
            mesh_memcmp(old, addr, 6) != 0)
            continue;

        if (i >= g_mesh_ext_cfg[189])
            break;

        if (old[16] != 0) {
            mesh_memcpy(child + 8, old + 8, 12);
            log_rejoin(move_fmt, 0x1ed3, i, cidx, addr, child);
        }
        mesh_memset(old, 0, 64);
        goto finish;
    }

    mesh_memcpy(child, addr, 6);
    child[6] |= 1u;

    uint32_t pending_cidx = esp_mesh_txupQ_pending_get_cidx(addr);
    if (pending_cidx != UINT32_MAX) {
        esp_mesh_txupQ_pending_get_xonseq(pending_cidx, child + 8);
        esp_mesh_txupQ_pending_delete_child(pending_cidx);
        if (child[16] != 0)
            log_rejoin(leave_fmt, 0x1ee8, pending_cidx, cidx, addr, child);
    }

finish:
    *(mesh_halfword *)(child + 20) = 0;
    *(mesh_word *)(child + 24) = 0;
    return 0;
}
