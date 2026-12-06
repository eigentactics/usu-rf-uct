/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t mesh_self_xonseq[12];
extern uint8_t mesh_tx_task[48];
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_conn_leave[712];
extern void *mesh_conn_mutex;

extern int esp_mesh_match_self(const void *);
extern int32_t esp_mesh_get_child_idx(const void *);
extern int32_t esp_mesh_txupQ_pending_get_cidx(const void *);
extern const char *txq_opr2str(uint32_t);
extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern int mesh_pending_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));
typedef struct __attribute__((__packed__, __may_alias__)) {
    uint32_t value;
} packed_word32;

typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);

enum {
    SEQ_MAX = 0x0fffffff,
    UP_FLAG = 0x20,
    DOWN_FLAG = 0x40,
    ARG_ERROR = 0x4008,
    SEQ_ERROR = 0x4014
};

static const char function_name[] = "esp_mesh_txupQ_pending";
static const char source_file[] = "mesh_schedule.c";
static const char tag[] = "mesh";

#define LOG_CONTEXT "[%s,%d] %s,%d "
/* Retail's two "[XON]not increase" formats have no space before "[XON]". */
#define LOG_CONTEXT_XON "[%s,%d] %s,%d"
#define MAC_FORMAT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC_ARGS(m) (m).b[0], (m).b[1], (m).b[2], (m).b[3], (m).b[4], (m).b[5]
#define SEQ_FORMAT "pending:%d, seqno(%d-%d)[%d], len:%d"
#define RX_FORMAT ", seqno:%d[rx-wnd:%d]<%s%s>\n"

static const char null_format[] =
    "I (%d) %s: %s %u null args\n";
static const char pandora_format[] =
    "E (%d) %s: [%s,%d] pandora\n\n";
static const char self_seq_format[] =
    "E (%d) %s: [%s,%d] [XSEQ]%s,%d [%s]" MAC_FORMAT
    "[%s]" SEQ_FORMAT "<%s%s>%s\n";
static const char self_empty_format[] =
    "E (%d) %s: " LOG_CONTEXT "[%s]" MAC_FORMAT
    "[%s]" SEQ_FORMAT "<%s%s>\n";
static const char self_no_inc_format[] =
    "W (%d) %s: " LOG_CONTEXT_XON "[XON]not increase, %s[%s, " MAC_FORMAT
    "]xonseq.in[%d] %s the asked xseqno[%d], len:%d\n";
static const char child_seq_format[] =
    "E (%d) %s: [%s,%d] [XSEQ]%s,%d [%d]" MAC_FORMAT
    "[%s]" SEQ_FORMAT RX_FORMAT;
static const char child_empty_format[] =
    "E (%d) %s: " LOG_CONTEXT "cidx[%d]" MAC_FORMAT
    ", %s, pending:%d, seqno(%d-%d), xseqno:%d, len:%d" RX_FORMAT;
static const char child_no_inc_format[] =
    "W (%d) %s: " LOG_CONTEXT "%s[cidx:%d, " MAC_FORMAT
    "]pending:%d, xonseq.out:%d, xonseq.in[%d] %s the asked xseqno[%d], len:%d"
    RX_FORMAT;
static const char child_unmarked_format[] =
    "W (%d) %s: " LOG_CONTEXT_XON "[XON]not increase, %s[cidx:%d, " MAC_FORMAT
    "]xonseq.in[%d] %s the asked xseqno[%d], len:%d" RX_FORMAT;

typedef struct {
    unsigned b[6];
} mac_bytes;

static uint32_t load_word(const void *p)
{
    return *(const volatile word32 *)p;
}

static void store_word(void *p, uint32_t value)
{
    *(volatile word32 *)p = value;
}

static unsigned load_byte(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static void store_byte(void *p, unsigned value)
{
    *(volatile unsigned char *)p = (unsigned char)value;
}

static int packet_length(const uint8_t *packet)
{
    return *(const volatile word16 *)(packet + 4);
}

static uint32_t header_word(const uint8_t *header, unsigned offset)
{
    return ((const volatile packed_word32 *)(header + offset))->value;
}

static mac_bytes read_mac(const uint8_t *p)
{
    mac_bytes mac;
    for (unsigned i = 0; i < 6; ++i)
        mac.b[i] = load_byte(p + i);
    return mac;
}

static log_fn get_logger(void ***table)
{
    *table = g_osi_funcs_p;
    return *table ? (log_fn)(*table)[83] : (log_fn)0;
}

static int log_timestamp(void **table)
{
    return (int32_t)((timestamp_fn)table[85])();
}

static void simple_log(unsigned level, const char *format, int line)
{
    void **table;
    log_fn log = get_logger(&table);
    if (log) {
        int time = log_timestamp(table);
        log(level, tag, format, time, tag, source_file, line);
    }
}

static bool bad_sequence(const uint8_t *packet, uint32_t seq)
{
    return seq == 0 ||
           (seq == SEQ_MAX && (load_word(packet + 40) & (UP_FLAG | DOWN_FLAG)));
}

static bool log_self_sequence(const uint8_t *packet, uint32_t op, uint32_t seq,
                              uint32_t where, uint32_t detail, bool bad)
{
    void **table;
    log_fn log = get_logger(&table);
    if (!log)
        return false;

    int time = log_timestamp(table);
    const char *peer = esp_mesh_match_self(packet + 12) ? "self" : "parent";
    mac_bytes mac = read_mac(packet + 12);
    const char *operation = txq_opr2str(op);
    uint32_t flags = load_word(packet + 40);
    int pending = load_byte(mesh_self_xonseq + 8);
    int32_t in = (int32_t)load_word(mesh_self_xonseq);
    int32_t out = (int32_t)load_word(mesh_self_xonseq + 4);
    int len = packet_length(packet);
    const char *up = flags & UP_FLAG ? "up" : "";
    const char *down = flags & DOWN_FLAG ? ",dw" : "";

    if (bad) {
        log(1, tag, self_seq_format, time, tag, source_file, 1557,
            (int32_t)where, (int32_t)detail, peer, MAC_ARGS(mac), operation,
            pending, in, out, (int32_t)seq, len, up, down,
            seq == SEQ_MAX ? "MESH_XONSEQ_MAX" : "");
    } else {
        log(1, tag, self_empty_format, time, tag, source_file, 1577,
            (int32_t)where, (int32_t)detail, peer, MAC_ARGS(mac), operation,
            pending, in, out, (int32_t)seq, len, up, down);
    }
    return true;
}

static void log_self_no_increase(const uint8_t *packet, uint32_t op,
                                 uint32_t seq, uint32_t where, uint32_t detail)
{
    void **table;
    log_fn log = get_logger(&table);
    if (log) {
        int time = log_timestamp(table);
        const char *operation = txq_opr2str(op);
        const char *peer = esp_mesh_match_self(packet + 12) ? "self" : "parent";
        uint32_t in = load_word(mesh_self_xonseq);
        mac_bytes mac = read_mac(packet + 12);
        log(2, tag, self_no_inc_format, time, tag, source_file, 1618,
            (int32_t)where, (int32_t)detail, operation, peer, MAC_ARGS(mac),
            (int32_t)in, in >= seq ? ">=" : "<", (int32_t)seq,
            packet_length(packet));
    }
}

static void *self_mutex(void)
{
    return (void *)(uintptr_t)load_word(mesh_tx_task + 28);
}

static uint32_t pending_self(uint8_t *packet, uint32_t op, uint32_t seq,
                             uint32_t where, uint32_t detail)
{
    if (op == 2 || op == 3)
        return 0;

    if (bad_sequence(packet, seq)) {
        log_self_sequence(packet, op, seq, where, detail, true);
        simple_log(1, pandora_format, 1568);
    }

    if (op == 0 && load_byte(mesh_self_xonseq + 8) == 0 && seq != SEQ_MAX) {
        if (!log_self_sequence(packet, op, seq, where, detail, false) ||
            load_byte(mesh_self_xonseq + 8) == 0)
            simple_log(1, pandora_format, 1584);
    }

    mesh_mutex_lock(self_mutex(), function_name, 1587);
    if (op == 1) {
        void *mutex = self_mutex();
        if (load_word(mesh_self_xonseq) >= seq) {
            mesh_mutex_unlock(mutex, function_name, 1603);
            if (load_word(mesh_self_xonseq) >= seq)
                simple_log(1, pandora_format, 1604);
            return SEQ_ERROR;
        }

        unsigned pending = load_byte(mesh_self_xonseq + 8);
        store_word(mesh_self_xonseq, seq);
        store_byte(mesh_self_xonseq + 8, pending + 1);
        store_word(packet + 40, load_word(packet + 40) | UP_FLAG);
    } else if (op == 0 && (load_word(packet + 40) & UP_FLAG)) {
        unsigned pending = load_byte(mesh_self_xonseq + 8);
        store_word(mesh_self_xonseq + 4, seq);
        store_byte(mesh_self_xonseq + 8, pending - 1);
    } else {
        log_self_no_increase(packet, op, seq, where, detail);
    }

    mesh_mutex_unlock(self_mutex(), function_name, 1625);
    return 0;
}

static uint8_t *child_slot(uint8_t *base, int32_t idx)
{
    return (uint8_t *)((uintptr_t)base + ((uint32_t)idx << 6));
}

static bool log_child_sequence(const uint8_t *packet, const uint8_t *header,
                               const uint8_t *child, int32_t idx,
                               uint32_t op, uint32_t seq, uint32_t where,
                               uint32_t detail, bool bad)
{
    void **table;
    log_fn log = get_logger(&table);
    if (!log)
        return false;

    int time = log_timestamp(table);
    mac_bytes mac = read_mac(child);
    const char *operation = txq_opr2str(op);
    int window = (header_word(header, 18) >> 9) & 31;
    uint32_t flags = load_word(packet + 40);
    int pending = load_byte(child + 16);
    int32_t in = (int32_t)load_word(child + 8);
    int32_t out = (int32_t)load_word(child + 12);
    int len = packet_length(packet);
    int32_t wire_seq = (int32_t)header_word(header, 34);

    log(1, tag, bad ? child_seq_format : child_empty_format,
        time, tag, source_file, bad ? 1651 : 1669, (int32_t)where,
        (int32_t)detail, idx, MAC_ARGS(mac), operation, pending, in, out,
        (int32_t)seq, len, wire_seq, window,
        flags & UP_FLAG ? "up" : "", flags & DOWN_FLAG ? ",dw" : "");
    return true;
}

static void log_child_no_increase(const uint8_t *packet, const uint8_t *header,
                                  const uint8_t *child, int32_t idx,
                                  uint32_t op, uint32_t seq, uint32_t where,
                                  uint32_t detail)
{
    void **table;
    log_fn log = get_logger(&table);
    if (log) {
        int time = log_timestamp(table);
        const char *operation = txq_opr2str(op);
        mac_bytes mac = read_mac(packet + 12);
        uint32_t in = load_word(child + 8);
        int pending = load_byte(child + 16);
        int32_t out = (int32_t)load_word(child + 12);
        int32_t wire_seq = (int32_t)header_word(header, 34);
        uint32_t flags = load_word(packet + 40);
        int window = (header_word(header, 18) >> 9) & 31;
        int len = packet_length(packet);

        log(2, tag, child_no_inc_format, time, tag, source_file, 1693,
            (int32_t)where, (int32_t)detail, operation, idx, MAC_ARGS(mac),
            pending, out, (int32_t)in, in >= seq ? ">=" : "<",
            (int32_t)seq, len, wire_seq, window,
            flags & UP_FLAG ? "up" : "", flags & DOWN_FLAG ? ",dw" : "");
    }
}

static void log_child_unmarked(const uint8_t *packet, const uint8_t *header,
                               const uint8_t *child, int32_t idx, uint32_t op,
                               uint32_t seq, uint32_t where, uint32_t detail,
                               bool departed)
{
    void **table;
    log_fn log = get_logger(&table);
    if (log) {
        int time = log_timestamp(table);
        const char *operation = txq_opr2str(op);
        uint32_t in = load_word(child + 8);
        mac_bytes mac = read_mac(packet + 12);
        int window = (header_word(header, 18) >> 9) & 31;
        uint32_t flags = load_word(packet + 40);
        int len = packet_length(packet);
        int32_t wire_seq = (int32_t)header_word(header, 34);

        /* The departed-child call passes these last two numbers reversed. */
        log(2, tag, child_unmarked_format, time, tag, source_file,
            departed ? 1768 : 1736, (int32_t)where, (int32_t)detail,
            operation, idx, MAC_ARGS(mac), (int32_t)in,
            in >= seq ? ">=" : "<", (int32_t)seq, len,
            departed ? window : wire_seq, departed ? wire_seq : window,
            flags & UP_FLAG ? "up" : "", flags & DOWN_FLAG ? ",dw" : "");
    }
}

static void child_complete(uint8_t *child, uint32_t seq)
{
    unsigned pending = load_byte(child + 16);
    store_word(child + 12, seq);
    store_byte(child + 16, pending - 1);
}

static uint32_t pending_child(uint8_t *packet, const uint8_t *header,
                              uint32_t op, uint32_t seq, uint32_t where,
                              uint32_t detail)
{
    mesh_mutex_lock(mesh_conn_mutex, function_name, 1634);
    int32_t idx = esp_mesh_get_child_idx(packet + 12);
    uint32_t kind = op & ~UINT32_C(2);

    if (idx == -1) {
        if (kind == 0) {
            idx = esp_mesh_txupQ_pending_get_cidx(packet + 12);
            if (idx != -1) {
                unsigned flag = op == 0 ? UP_FLAG : DOWN_FLAG;
                if (load_word(packet + 40) & flag) {
                    child_complete(child_slot(mesh_conn_leave, idx), seq);
                } else {
                    log_child_unmarked(packet, header, child_slot(g_mesh_conn, idx),
                                       idx, op, seq, where, detail, true);
                }
                mesh_mutex_unlock(mesh_conn_mutex, function_name, 1776);
                return 0;
            }
        }
        mesh_mutex_unlock(mesh_conn_mutex, function_name, 1781);
        return UINT32_MAX;
    }

    uint8_t *child = child_slot(g_mesh_conn, idx);
    if (bad_sequence(packet, seq)) {
        log_child_sequence(packet, header, child, idx, op, seq, where, detail,
                           true);
        simple_log(1, pandora_format, 1664);
    }

    if (kind == 1) {
        if (seq < load_word(child + 8)) {
            log_child_no_increase(packet, header, child, idx, op, seq, where,
                                  detail);
            mesh_mutex_unlock(mesh_conn_mutex, function_name, 1703);
            if (seq < load_word(child + 8))
                simple_log(1, pandora_format, 1715);
            return SEQ_ERROR;
        }

        unsigned pending = load_byte(child + 16);
        store_word(child + 8, seq);
        store_byte(child + 16, pending + 1);
        store_word(packet + 40, load_word(packet + 40) |
                   (op == 1 ? UP_FLAG : DOWN_FLAG));
    } else if (kind == 0) {
        if (load_byte(child + 16) == 0 && seq != SEQ_MAX) {
            if (!log_child_sequence(packet, header, child, idx, op, seq,
                                    where, detail, false) ||
                load_byte(child + 16) == 0)
                simple_log(1, pandora_format, 1679);
        }

        unsigned flag = op == 0 ? UP_FLAG : DOWN_FLAG;
        if (load_word(packet + 40) & flag)
            child_complete(child, seq);
        else
            log_child_unmarked(packet, header, child, idx, op, seq, where,
                               detail, false);
    }

    mesh_mutex_unlock(mesh_conn_mutex, function_name, 1745);
    return 0;
}

static __attribute__((used, noinline, noclone))
uint32_t mesh_txupq_pending_impl(void *arg, void *operation, uint32_t seq,
                                 uint32_t where, uint32_t detail)
{
    if (!g_is_mesh_started)
        return 0x4004;

    uint8_t *packet = arg;
    if (!packet) {
        if (g_log_level > 2)
            simple_log(3, null_format, 1529);
        return ARG_ERROR;
    }

    const uint8_t *header = (const uint8_t *)(uintptr_t)load_word(packet);
    if (!header) {
        if (g_log_level > 2)
            simple_log(3, null_format, 1530);
        return ARG_ERROR;
    }

    uint32_t op = (uint32_t)(uintptr_t)operation;
    if (esp_mesh_match_self(packet + 12) ||
        mesh_pending_memcmp(packet + 12, g_mesh_current_parent, 6) == 0)
        return pending_self(packet, op, seq, where, detail);

    return pending_child(packet, header, op, seq, where, detail);
}

/* The retail entry also forwards the incoming a4 to its diagnostic calls. */
__attribute__((naked))
uint32_t esp_mesh_txupQ_pending(void *arg __attribute__((unused)),
                               void *operation __attribute__((unused)),
                               uint32_t seq __attribute__((unused)),
                               uint32_t where __attribute__((unused)))
{
    __asm__("tail mesh_txupq_pending_impl");
}
