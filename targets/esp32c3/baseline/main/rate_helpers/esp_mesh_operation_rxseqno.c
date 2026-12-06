/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint32_t g_log_level;
extern void *mesh_conn_mutex;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern int32_t esp_mesh_get_child_idx(const void *);
extern void esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Keep these as external calls even when compiling with builtins enabled. */
extern void *rxseq_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int rxseq_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t __attribute__((__may_alias__)) rxseq_u16;
typedef uint32_t __attribute__((__may_alias__)) rxseq_u32;

typedef void (*rxseq_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*rxseq_log_clock_fn)(void);
typedef uint64_t (*rxseq_clock_fn)(void);

static const char rxseq_tag[] = "mesh";
static const char rxseq_file[] = "mesh_schedule.c";
static const char rxseq_name[] = "esp_mesh_operation_rxseqno";

#define RXSEQ_MAC(a) \
    (unsigned)(a)[0], (unsigned)(a)[1], (unsigned)(a)[2], \
    (unsigned)(a)[3], (unsigned)(a)[4], (unsigned)(a)[5]

static uint16_t rxseq_load16(const void *p)
{
    return *(const rxseq_u16 *)p;
}

static uint32_t rxseq_load32(const void *p)
{
    return *(const rxseq_u32 *)p;
}

static void rxseq_store16(void *p, uint16_t value)
{
    *(rxseq_u16 *)p = value;
}

static void rxseq_store32(void *p, uint32_t value)
{
    *(rxseq_u32 *)p = value;
}

static uint64_t rxseq_saved_clock(const uint8_t *child)
{
    return ((uint64_t)rxseq_load32(child + 36) << 32)
         | rxseq_load32(child + 32);
}

static uint64_t rxseq_clock(void)
{
    return ((rxseq_clock_fn)g_osi_funcs_p[66])();
}

static rxseq_log_fn rxseq_get_logger(void)
{
    void **ops = g_osi_funcs_p;
    return ops ? (rxseq_log_fn)ops[83] : (rxseq_log_fn)0;
}

static uint32_t rxseq_log_clock(void)
{
    return ((rxseq_log_clock_fn)g_osi_funcs_p[85])();
}

static void rxseq_write(const uint8_t *addr, uint8_t *child,
                        int32_t idx, const void *seq)
{
    uint32_t old = rxseq_load32(child + 24);
    uint32_t new = rxseq_load32(seq);
    rxseq_log_fn log;

    if (old == 0) {
        if (new <= 1 || g_log_level <= 2)
            goto store;
        log = rxseq_get_logger();
        if (!log)
            goto log_loss;

        uint32_t tick = rxseq_log_clock();
        log(3, rxseq_tag,
            "I (%d) %s: %d[recv]cidx[%d]%02x:%02x:%02x:%02x:%02x:%02x"
            ", xseqno duplicate check failure, new xseqno:%d, in:%d, out:%d, pending:%d\n",
            (int32_t)tick, rxseq_tag, 1293, idx, RXSEQ_MAC(addr),
            (int32_t)rxseq_load32(seq), (int32_t)rxseq_load32(child + 8),
            (int32_t)rxseq_load32(child + 12), (int)child[16]);
    }

    if (rxseq_load32(seq) - rxseq_load32(child + 24) <= 1 ||
        g_log_level <= 2)
        goto store;

log_loss:
    log = rxseq_get_logger();
    if (log) {
        uint32_t tick = rxseq_log_clock();
        log(3, rxseq_tag,
            "I (%d) %s: %d[recv]cidx[%d]%02x:%02x:%02x:%02x:%02x:%02x"
            " xseqno loss, current/new:%d/%d, in:%d, out:%d, pending:%d\n",
            (int32_t)tick, rxseq_tag, 1302, idx, RXSEQ_MAC(addr),
            (int32_t)rxseq_load32(child + 24), (int32_t)rxseq_load32(seq),
            (int32_t)rxseq_load32(child + 8),
            (int32_t)rxseq_load32(child + 12), (int)child[16]);
    }

store:
    rxseq_store32(child + 24, rxseq_load32(seq));
}

static uint32_t __attribute__((used, noinline, noclone))
mesh_rxseqno_impl(uintptr_t operation, const uint8_t *addr,
                  const uint8_t *other_addr, void *seq16, void *seq32)
{
    int invalid_line = 0;
    if (operation > 1)
        return UINT32_C(0x4008);
    if (!addr)
        invalid_line = 1258;
    else if (!other_addr)
        invalid_line = 1259;
    else if (!seq16)
        invalid_line = 1260;

    if (invalid_line) {
        if (g_log_level > 2) {
            rxseq_log_fn log = rxseq_get_logger();
            if (log) {
                uint32_t tick = rxseq_log_clock();
                log(3, rxseq_tag, "I (%d) %s: %s %u null args\n",
                    (int32_t)tick, rxseq_tag, rxseq_file,
                    (unsigned)invalid_line);
            }
        }
        return UINT32_C(0x4008);
    }

    int notify = 0;
    mesh_mutex_lock(mesh_conn_mutex, rxseq_name, 1266);
    int32_t idx = esp_mesh_get_child_idx(addr);
    if (idx == -1) {
        notify = 1;
        if (g_log_level > 2) {
            rxseq_log_fn log = rxseq_get_logger();
            if (log) {
                uint32_t tick = rxseq_log_clock();
                log(3, rxseq_tag,
                    "I (%d) %s: %d[recv]invalid child %02x:%02x:%02x:%02x:%02x:%02x\n",
                    (int32_t)tick, rxseq_tag, 1315, RXSEQ_MAC(addr));
            }
        }
    } else {
        uint8_t *child = g_mesh_conn + ((uint32_t)idx << 6);
        if (operation == 0) {
            rxseq_store16(seq16, rxseq_load16(child + 20));
            if (seq32)
                rxseq_store32(seq32, rxseq_load32(child + 24));

            uint64_t first = rxseq_clock();
            uint64_t saved = rxseq_saved_clock(child);
            int backwards = (first ^ (UINT64_C(1) << 63))
                          < (saved ^ (UINT64_C(1) << 63));

            uint64_t now = rxseq_clock();
            saved = rxseq_saved_clock(child);
            uint64_t delta;
            if (backwards) {
                /* The backward branch adds the saved high word, but
                   complements and increments only the saved low word. */
                delta = now + (saved & UINT64_C(0xffffffff00000000))
                            + (UINT64_C(1) << 32) - (uint32_t)saved;
            } else {
                delta = now - saved;
            }

            if (!(delta >> 63) && (delta >> 10) > 3000) {
                uint64_t stamp = rxseq_clock();
                rxseq_store32(child + 32, (uint32_t)stamp);
                rxseq_store32(child + 36, (uint32_t)(stamp >> 32));
                notify = 1;
            }
        } else {
            rxseq_store16(child + 20, rxseq_load16(seq16));
            if (seq32)
                rxseq_write(addr, child, idx, seq32);
        }
    }

    mesh_mutex_unlock(mesh_conn_mutex, rxseq_name, 1317);
    if (notify) {
        _Alignas(8) struct {
            uint32_t type;
            uint8_t addr[6];
            uint8_t other[6];
            uint8_t unused[168];
        } msg;

        msg.type = 18;
        rxseq_memcpy(msg.addr, addr, 6);
        if (rxseq_memcmp(addr, other_addr, 6) == 0) {
            rxseq_store16(msg.other, 0);
            rxseq_store16(msg.other + 2, 0);
            rxseq_store16(msg.other + 4, 0);
        } else {
            rxseq_memcpy(msg.other, other_addr, 6);
        }
        esp_mesh_push_to_nwk_queue(&msg, 0);
    }
    return 0;
}

/* The retail entry point consumes a4 as an optional pointer despite the
   four-parameter declaration. Forward the incoming registers unchanged. */
uint32_t __attribute__((naked))
esp_mesh_operation_rxseqno(void *operation __attribute__((unused)),
                           void *addr __attribute__((unused)),
                           uint32_t other_addr __attribute__((unused)),
                           uint32_t seq16 __attribute__((unused)))
{
    __asm__("tail mesh_rxseqno_impl");
}
