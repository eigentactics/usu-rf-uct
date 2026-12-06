/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t mesh_xreq_seqno;
extern void **g_osi_funcs_p;

extern uint8_t *esp_mesh_create_context(uint32_t, const char *, uint32_t);
extern void esp_mesh_free_context(uint8_t *, const char *, uint32_t);
extern void esp_mesh_discard_context(uint8_t *, uint32_t, const char *, uint32_t);
extern void mesh_send_process_topo(uint8_t *);
extern uint32_t esp_mesh_available_txupQ_num(const uint8_t *, uint32_t *);
extern void esp_mesh_txupQ_pending_clear_xonseq(const uint8_t *);
extern uint32_t esp_mesh_txupQ_pending(uint8_t *, uint32_t, uint32_t,
                                      const char *, uint32_t);
extern uint32_t esp_mesh_push_to_tx_queue(void *, uint32_t);
extern void esp_mesh_print_txQ_waiting(void);
extern void esp_mesh_print_rxQ_waiting(void);

/* Keep the original out-of-line memcpy calls. */
extern void *xon_copy(void *, const void *, size_t) __asm__("memcpy");

typedef struct __attribute__((packed, may_alias)) {
    uint32_t value;
} xon_word;

typedef struct __attribute__((packed, may_alias)) {
    uint16_t value;
} xon_half;

typedef uint32_t xon_aligned_word __attribute__((may_alias));
typedef uint32_t (*xon_query_fn)(void);
typedef uint32_t (*xon_queue_fn)(uint32_t);
typedef void (*xon_log_fn)(unsigned, const char *, const char *, ...);

struct xon_queue_args {
    uint8_t *context;
    uint32_t seq_in;
};

static const char tag[] = "mesh";
static const char source_file[] = "mesh_schedule.c";
static const char function_name[] = "esp_mesh_send_xon";
static const char restart_suffix[] = ", restart??";
static const char reboot_suffix[] = ", self just reboot";
static const char no_suffix[] = "";

#define XON_WINDOW_MASK UINT32_C(0xffffc1ff)

static uint32_t get_word(const void *p)
{
    return ((const xon_word *)p)->value;
}

static void put_word(void *p, uint32_t value)
{
    ((xon_word *)p)->value = value;
}

static uint16_t get_half(const void *p)
{
    return ((const xon_half *)p)->value;
}

static void put_half(void *p, uint16_t value)
{
    ((xon_half *)p)->value = value;
}

static void put_window(uint8_t *frame, uint32_t window)
{
    put_word(frame + 18, (get_word(frame + 18) & XON_WINDOW_MASK) |
                         ((window & 31u) << 9));
}

static uint32_t free_heap(void)
{
    return ((xon_query_fn)g_osi_funcs_p[46])();
}

static xon_log_fn begin_log(int *timestamp)
{
    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return NULL;

    xon_log_fn log = (xon_log_fn)osi[83];
    if (log != NULL)
        *timestamp = (int)((xon_query_fn)osi[85])();
    return log;
}

static int32_t max_window(void)
{
    return (int32_t)g_mesh_xon_cfg_qsize /
           (2 * (int32_t)g_mesh_ext_cfg[189] + 1);
}

static void log_forced_window(uint32_t level, int one, const uint8_t *child,
                              uint32_t asked, const uint32_t *seq_in,
                              uint32_t seq_out)
{
    int timestamp;
    if (level <= 2)
        return;

    xon_log_fn log = begin_log(&timestamp);
    if (log == NULL)
        return;

    int limit = max_window();
    int seq = (int)*seq_in;
    unsigned c0 = child[0], c1 = child[1], c2 = child[2];
    unsigned c3 = child[3], c4 = child[4], c5 = child[5];
    int heap = (int)free_heap();
    const char *format = one
        ? "I (%d) %s: %d[xrsp:1]the asked:%d, max window:%d, "
          "force to increase/decrease(up) xseqno:%d for child "
          "%02x:%02x:%02x:%02x:%02x:%02x, xrsp_seqno:%d, heap:%d\n"
        : "I (%d) %s: %d[xrsp:0]no memory, the asked:%d, max window:%d, "
          "force to increase/decrease(up) xseqno:%d for child "
          "%02x:%02x:%02x:%02x:%02x:%02x, xrsp_seqno:%d, heap:%d\n";

    log(3, tag, format, timestamp, tag, one ? 1142 : 1135,
        (int)asked, limit, seq, c0, c1, c2, c3, c4, c5,
        (int)seq_out, heap);
}

uint32_t esp_mesh_send_xon(uint32_t address, uint32_t queue_id, uint32_t response,
                           uint32_t asked, uint32_t response_seq,
                           uint32_t advance_request_seq)
{
    int timestamp;
    xon_log_fn log;

    if (!g_is_mesh_started) {
        if (g_log_level > 2 && (log = begin_log(&timestamp)) != NULL)
            log(3, tag, "I (%d) %s: mesh is not started\n", timestamp, tag);
        return 0x4004u;
    }

    if (address == 0) {
        if (g_log_level > 2 && (log = begin_log(&timestamp)) != NULL)
            log(3, tag, "I (%d) %s: %s %u null args\n",
                timestamp, tag, source_file, 996u);
        return 0x4008u;
    }

    struct xon_queue_args args = { NULL, 0 };
    if (response > 1)
        return UINT32_MAX;

    const uint8_t *child = (const uint8_t *)(uintptr_t)address;
    uint32_t units = g_mesh_topology ? 9u : 7u;
    args.context = esp_mesh_create_context(14u + 4u * units, function_name, 1013);
    if (args.context == NULL)
        return 0x4007u;

    uint8_t *frame = (uint8_t *)(uintptr_t)get_word(args.context);
    units = g_mesh_topology ? 9u : 7u;
    frame[14] = (uint8_t)((frame[14] & 0xf0u) | 1u);
    frame[15] = (uint8_t)units;
    put_half(frame + 16, (uint16_t)(4u * units));
    mesh_send_process_topo(frame + 14);
    frame[19] = (uint8_t)((frame[19] & 0x3eu) | 0x81u);

    if (!response) {
        volatile uint32_t *counter = &mesh_xreq_seqno;
        uint32_t seq = *counter;
        if (advance_request_seq) {
            ++seq;
            if (seq > UINT32_C(0x0ffffffe))
                seq = 1;
            *counter = seq;
            seq = *counter;
        }
        put_word(frame + 34, seq);
        uint32_t flags = get_word(frame + 18) & XON_WINDOW_MASK;
        put_word(frame + 38, asked);
        put_word(frame + 18, flags);
    } else {
        uint32_t available = esp_mesh_available_txupQ_num(child, &args.seq_in);
        if (available == 0x4004u) {
            if (g_log_level > 2 && (log = begin_log(&timestamp)) != NULL) {
                int heap = (int)free_heap();
                log(3, tag, "I (%d) %s: %d[xrsp]mesh isn't started, heap:%d\n",
                    timestamp, tag, 1048, heap);
            }
            esp_mesh_discard_context(args.context, 0x4004u, function_name, 1050);
            return available;
        }

        if (available + 1u <= 1u) {
            put_window(frame, 0);
        } else {
            if (args.seq_in >= asked) {
                if (g_log_level > 2 && (log = begin_log(&timestamp)) != NULL) {
                    uint32_t seq = args.seq_in;
                    log(3, tag,
                        "I (%d) %s: %d[xrsp]wnd:%d, the asked:%d <= "
                        "xseqno_in:%d, child %02x:%02x:%02x:%02x:%02x:%02x"
                        "%s%s, xrsp_seqno:%d\n",
                        timestamp, tag, 1090, (int)available, (int)asked,
                        (int)seq, (unsigned)child[0], (unsigned)child[1],
                        (unsigned)child[2], (unsigned)child[3],
                        (unsigned)child[4], (unsigned)child[5],
                        asked == 1 ? restart_suffix : no_suffix,
                        seq == 0 ? reboot_suffix : no_suffix,
                        (int)response_seq);
                }
                args.seq_in = 0;
                esp_mesh_txupQ_pending_clear_xonseq(child);
            }

            uint32_t window;
            if ((uint32_t)max_window() < asked - args.seq_in) {
                if (free_heap() < 1500u && free_heap() < 1500u) {
                    put_window(frame, 0);
                    log_forced_window(g_log_level, 0, child, asked,
                                      &args.seq_in, response_seq);
                    goto response_fields;
                }

                uint32_t level = g_log_level;
                ++args.seq_in;
                log_forced_window(level, 1, child, asked, &args.seq_in,
                                  response_seq);

                uint8_t *context = args.context;
                xon_copy(context + 12, child, 6);
                uint32_t status = esp_mesh_txupQ_pending(
                    context, 1, args.seq_in, function_name, 1152);
                if (status != 0) {
                    uint32_t line = 1155;
                    if (status != 0x4004u) {
                        log = begin_log(&timestamp);
                        if (log != NULL)
                            log(2, tag,
                                "W (%d) %s: [%s,%d] not found child "
                                "%02x:%02x:%02x:%02x:%02x:%02x, err:0x%x\n",
                                timestamp, tag, source_file, 1163,
                                (unsigned)child[0], (unsigned)child[1],
                                (unsigned)child[2], (unsigned)child[3],
                                (unsigned)child[4], (unsigned)child[5],
                                (unsigned)status);
                        line = 1165;
                    }
                    esp_mesh_free_context(args.context, function_name, line);
                    return status;
                }

                (void)esp_mesh_txupQ_pending(args.context, 0, args.seq_in,
                                            function_name, 1171);
                window = 1;
            } else {
                uint32_t end = args.seq_in + available + 1u;
                window = end < asked ? 0u : end - asked;
            }

            if ((int32_t)window > 31)
                window = 31;
            put_window(frame, window);

            uint32_t affordable = free_heap() / 1500u;
            window = (get_word(frame + 18) >> 9) & 31u;
            if (affordable < window)
                window = free_heap() / 1500u;
            put_window(frame, window);
        }

response_fields:
        put_word(frame + 34, response_seq);
        put_word(frame + 38, args.seq_in);
    }

    xon_copy(frame + 22, child, 6);
    xon_copy(frame + 28, g_mesh_self_sta_addr, 6);

    uint8_t *context = args.context;
    put_half(context + 4, (uint16_t)(get_half(frame + 16) + 14u));
    volatile xon_aligned_word *context_flags =
        (volatile xon_aligned_word *)(context + 40);
    uint32_t flags = *context_flags;
    context[18] = (uint8_t)queue_id;
    *context_flags = flags | 1u;
    uint8_t root = *(const uint8_t *)&g_mesh_is_root;
    volatile uint8_t *flag_byte = context + 40;
    *flag_byte = (uint8_t)((*flag_byte & 0xf5u) | 2u | ((root & 1u) << 3));
    put_word(context + 32, UINT32_MAX);

    xon_copy(context + 12, g_mesh_self_sta_addr, 6);
    xon_copy(context + 6, child, 6);

    uint32_t queue_arg = ((xon_queue_fn)g_osi_funcs_p[40])(get_word(context + 36));
    uint32_t status = esp_mesh_push_to_tx_queue(&args, queue_arg);
    if (status != 0) {
        esp_mesh_free_context(args.context, function_name, 1230);
        esp_mesh_print_txQ_waiting();
        esp_mesh_print_rxQ_waiting();
    }
    return status;
}
