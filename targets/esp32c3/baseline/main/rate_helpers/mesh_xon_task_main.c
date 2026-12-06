/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_xon[16];
extern uint8_t mesh_new_wnd_mbox[12];
extern uint8_t mesh_ack_state_mbox[12];
extern uint8_t g_mesh_current_parent[92];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t MESH_BCAST_ADDR[6];

extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_stop_event_group;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern uint32_t g_mesh_packet_lifetime;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t mesh_reassign_xseqno;
extern void **g_osi_funcs_p;

extern void mesh_tx_tid_stop(uint32_t);
extern uint8_t *xon_task_main(uint32_t, uint8_t *, uint8_t *);
extern void esp_mesh_discard_context(void *, uint32_t, const char *, uint32_t);
extern uint32_t esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                      const char *, uint32_t);
extern uint32_t mesh_xon_deliver_packet(void *);
extern void mesh_xon_process_expired(void *, uint32_t *);
extern void mesh_xon_process_disconnected(uint32_t, void *, uint32_t *, uint32_t);
extern uint32_t mesh_xon_process_no_wnd(uint32_t, uint32_t, uint32_t);
extern uint32_t esp_mesh_get_parent_bssid(void *);
extern uint32_t esp_mesh_send_xon(const void *, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
extern uint32_t wifi_get_macaddr(uint32_t, void *);
extern uint32_t esp_wifi_mesh_tx(uint32_t, const void *, uint32_t, const void *);
extern void mesh_mutex_lock(uint32_t, const char *, uint32_t);
extern void mesh_mutex_unlock(uint32_t, const char *, uint32_t);
extern uint32_t esp_mesh_best_effort_tx(void *, uint32_t *);

extern int xon_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *xon_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*osi_unary)(uint32_t);
typedef uint32_t (*osi_binary)(uint32_t, uint32_t);
typedef uint32_t (*osi_receive)(uint32_t, void *, uint32_t);
typedef uint32_t (*osi_query)(void);
typedef void (*osi_log)(uint32_t, const char *, const char *, ...);

enum {
    OSI_RECEIVE = 116 / 4,
    OSI_QUEUE_COUNT = 120 / 4,
    OSI_SET_BITS = 132 / 4,
    OSI_TASK_DELETE = 152 / 4,
    OSI_DELAY = 156 / 4,
    OSI_MS_TO_TICKS = 160 / 4,
    OSI_FREE_HEAP = 184 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_TIME = 340 / 4
};

static uint32_t load32(const void *p)
{
    uint32_t v;
    __builtin_memcpy(&v, p, sizeof v);
    return v;
}

static uint16_t load16(const void *p)
{
    uint16_t v;
    __builtin_memcpy(&v, p, sizeof v);
    return v;
}

static void store32(void *p, uint32_t v)
{
    __builtin_memcpy(p, &v, sizeof v);
}

static void store16(void *p, uint16_t v)
{
    __builtin_memcpy(p, &v, sizeof v);
}

static uint8_t load_byte(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static const char task_name[] = "mesh_xon_task_main";
static const char tag[] = "mesh";
static const char source_file[] = "mesh_schedule.c";
static const char pandora[] = "E (%d) %s: [%s,%d] pandora\n\n";

static osi_log get_logger(void)
{
    void **ops = g_osi_funcs_p;
    return ops ? (osi_log)ops[OSI_LOG] : (osi_log)0;
}

static uint32_t log_time(void)
{
    return ((osi_query)g_osi_funcs_p[OSI_LOG_TIME])();
}

static void log_line(uint32_t level, const char *format, uint32_t line)
{
    osi_log log = get_logger();
    if (log) {
        uint32_t time = log_time();
        log(level, tag, format, time, tag, source_file, line);
    }
}

static void delay_ms(uint32_t ms)
{
    void **ops = g_osi_funcs_p;
    osi_unary delay = (osi_unary)ops[OSI_DELAY];
    uint32_t ticks = ((osi_unary)ops[OSI_MS_TO_TICKS])(ms);
    delay(ticks);
}

static uint32_t window_timeout(void)
{
    uint32_t limit = g_mesh_init_ps_type ? 1800u : 1200u;
    uint32_t lifetime = g_mesh_packet_lifetime;
    return lifetime < limit ? lifetime : limit;
}

static void discard(void *ctx, uint32_t reason, uint32_t line)
{
    esp_mesh_discard_context(ctx, reason, task_name, line);
}

uint32_t mesh_xon_task_main(void *arg0, void *arg1, uint32_t arg2, uint32_t arg3)
{
    uint32_t event = 14;
    uint32_t status;
    uint32_t reason = 9;
    _Alignas(8) uint8_t parent[8];
    _Alignas(16) uint8_t reply[28];
    uint32_t request_flag = 1;
    uint32_t timeout_count = 0;
    uint32_t no_window_count = 0;
    uint32_t disconnect_queue;
    uint32_t ps_queue;

    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    mesh_tx_task[44] = 0;
    disconnect_queue = load32(mesh_tx_task + 24);
    ps_queue = load32(mesh_tx_mbox + 132);

    while (load_byte(mesh_tx_task + 36)) {
        uint8_t *ctx;
        uint8_t *packet;
        uint8_t *destination;
        uint32_t flags, seq, err;
        uint8_t running;
        osi_log log;

        reason = 9;
        if (load_byte(mesh_tx_task + 44)) {
            event = 14;
            if (((osi_receive)g_osi_funcs_p[OSI_RECEIVE])(
                    load32(mesh_tx_mbox + 156), &event, UINT32_MAX) == 1) {
                mesh_tx_task[44] = 0;
                if (event == 15) {
                    uint32_t waiting =
                        ((osi_unary)g_osi_funcs_p[OSI_QUEUE_COUNT])(ps_queue);
                    if (g_log_level > 2 && (log = get_logger()) != 0) {
                        uint32_t time = log_time();
                        log(3, tag,
                            "I (%d) %s: <stop>inactive, xon ps enabled:%d, ps_tx_waiting:%d\n",
                            time, tag, g_mesh_init_ps_type != 0, waiting);
                    }
                    mesh_tx_tid_stop(1);
                }
            }
        }

        event = 14;
        if (g_mesh_init_ps_type &&
            ((osi_unary)g_osi_funcs_p[OSI_QUEUE_COUNT])(ps_queue) != 0 &&
            ((osi_receive)g_osi_funcs_p[OSI_RECEIVE])(
                ps_queue, &event, UINT32_MAX) != 1) {
            log_line(1, pandora, 0xb57);
        }

        ctx = xon_task_main(event, mesh_tx_task + 44, mesh_tx_task + 36);
        if (!load_byte(mesh_tx_task + 36))
            break;
        if (load_byte(mesh_tx_task + 44))
            continue;

        if (!ctx) {
            log_line(1, "E (%d) %s: [%s,%d] ctx NULL\n", 0xb6a);
            log_line(1, pandora, 0xb6a);
            if (load32(ctx) == 0)
                log_line(1, pandora, 0xb6a);
            discard(ctx, 8, 0xb6a);
        } else if (load32(ctx) == 0) {
            log = get_logger();
            if (log) {
                uint32_t time = log_time();
                const char *kind = (load32(ctx + 40) & 16u) ? "stop" : "";
                log(1, tag, "E (%d) %s: [%s,%d] ctx:%p<%s>, ctx->buf NULL\n",
                    time, tag, source_file, 0xb6a, (void *)ctx, kind);
                if (load32(ctx) == 0)
                    log_line(1, pandora, 0xb6a);
            } else {
                log_line(1, pandora, 0xb6a);
            }
            discard(ctx, 8, 0xb6a);
        } else if (load16(ctx + 4) < (g_mesh_topology ? 47u : 42u)) {
            log = get_logger();
            if (log) {
                uint32_t time = log_time();
                log(1, tag, "E (%d) %s: [%s,%d] invalid ctx->len:%d\n",
                    time, tag, source_file, 0xb6a, (int)load16(ctx + 4));
            }
            discard(ctx, 8, 0xb6a);
        }

        event = (load32(ctx + 40) >> 9) & 31u;
        packet = (uint8_t *)(uintptr_t)load32(ctx);
        flags = load32(packet + 18);
        if ((flags & 0x0100c000u) == 0x01000000u) {
            seq = load32(packet + 38);
            if (seq != 0 && seq != 0x0fffffffu &&
                esp_mesh_txupQ_pending(ctx, 0, seq, task_name, 0xb7a) == 0x4004u) {
                discard(ctx, 0x4004, 0xb7d);
                continue;
            }
        }

        if (load_byte(&g_mesh_is_root)) {
            if (load32(packet + 18) & 0x04000000u)
                discard(ctx, 6, 0xb85);
            else if (mesh_xon_deliver_packet(ctx) != 0)
                discard(ctx, 6, 0xb89);
            continue;
        }
        if (ctx[18] != 0) {
            discard(ctx, 6, 0xb91);
            continue;
        }

        seq = mesh_reassign_xseqno + 1u;
        mesh_reassign_xseqno = seq > 0x0ffffffeu ? 1u : seq;
        seq = mesh_reassign_xseqno;
        store32(packet + 38, seq);
        store32(mesh_xon + 4, seq);

        for (;;) {
            running = load_byte(mesh_tx_task + 36);
            if (!running) {
                discard(ctx, 6, 0xb9e);
                break;
            }

            mesh_xon_process_expired(ctx, &status);
            if (status != 0) {
                discard(ctx, 6, 0xba5);
                break;
            }

            mesh_xon_process_disconnected(disconnect_queue, ctx, &status, 0xbae);
            if (status != 0)
                break;

            destination = ctx + 6;
            if (xon_memcmp(destination, g_mesh_current_parent, 6) != 0) {
                esp_mesh_get_parent_bssid(destination);
                if (xon_memcmp(mesh_xon + 8, g_mesh_current_parent, 6) != 0) {
                    store32(mesh_xon, 0);
                    mesh_reassign_xseqno = 0;
                    goto request_window;
                }
            }

            if (load32(mesh_xon) != 0 &&
                xon_memcmp(mesh_xon + 8, g_mesh_current_parent, 6) == 0)
                goto transmit;

        request_window:
            if (mesh_reassign_xseqno == 0) {
                mesh_reassign_xseqno = 1;
                store32(packet + 38, 1);
                store32(mesh_xon + 4, 1);
                if (g_log_level > 2 && (log = get_logger()) != 0) {
                    uint32_t time = log_time();
                    log(3, tag,
                        "I (%d) %s: %d[parent change]%s, xseqno restarts from %d, wnd:%d\n",
                        time, tag, 0xbe5, "ctx", load32(packet + 38),
                        load32(mesh_xon));
                }
            }

            while (((osi_receive)g_osi_funcs_p[OSI_RECEIVE])(
                        load32(mesh_new_wnd_mbox), reply, 0) == 1) {
            }
            esp_mesh_get_parent_bssid(parent);
            err = esp_mesh_send_xon(parent, ctx[18], 0, load32(packet + 38),
                                   0, request_flag);
            store32(reply, 0);

            if (err == 0x4004u) {
                if (g_log_level > 2) {
                    log = get_logger();
                    if (log) {
                        uint32_t time = log_time();
                        uint32_t heap = ((osi_query)g_osi_funcs_p[OSI_FREE_HEAP])();
                        log(3, tag, "I (%d) %s: %d[xreq]mesh isn't started, heap:%d\n",
                            time, tag, 0xc05, heap);
                    }
                    if ((!log || g_log_level > 2) && (log = get_logger()) != 0) {
                        uint32_t time = log_time();
                        uint32_t old_seq = load32(packet + 38);
                        log(3, tag,
                            "I (%d) %s: %d[TX-XON]drop ctx, decrease xseqno, xseqno:%d-->%d, seqno:%d, wnd:%d, len:%d, err:0x%x\n",
                            time, tag, 0xc07, old_seq, old_seq - 1u,
                            load32(packet + 34), (load32(packet + 18) >> 9) & 31u,
                            (int)load16(ctx + 4), 0x4004u);
                    }
                }
                seq = mesh_reassign_xseqno - 1u;
                store32(packet + 38, seq);
                mesh_reassign_xseqno = seq;
                request_flag = 0;
                discard(ctx, 0x4004, 0xc0d);
                break;
            }

            if (err != 0) {
                if (g_log_level > 2 && (log = get_logger()) != 0) {
                    uint32_t time = log_time();
                    log(3, tag,
                        "I (%d) %s: %d[xreq]err:0x%x, send xreq to %02x:%02x:%02x:%02x:%02x:%02x, xseqno:%d\n",
                        time, tag, 0xc16, err, parent[0], parent[1], parent[2],
                        parent[3], parent[4], parent[5], load32(packet + 38));
                }
                delay_ms(err == 0x400du ? 3000u : 110u);
                request_flag = 0;
                timeout_count = 0;
            } else {
                void **ops = g_osi_funcs_p;
                osi_receive receive = (osi_receive)ops[OSI_RECEIVE];
                osi_unary to_ticks = (osi_unary)ops[OSI_MS_TO_TICKS];
                uint32_t queue = load32(mesh_new_wnd_mbox);
                uint32_t ticks = to_ticks(window_timeout());

                if (receive(queue, reply, ticks) == 1) {
                    uint32_t wnd;
                    store32(mesh_xon + 8, load32(reply + 8));
                    wnd = load32(reply);
                    store32(mesh_xon, wnd);
                    store16(mesh_xon + 12, load16(reply + 12));

                    if (wnd != 0) {
                        request_flag = running;
                        timeout_count = 0;
                        no_window_count = 0;
                    } else {
                        uint32_t no_wnd_result = mesh_xon_process_no_wnd(
                            ++no_window_count, load32(ctx + 24), load32(ctx + 28));
                        request_flag = 0;
                        if (no_wnd_result != 0) {
                            seq = mesh_reassign_xseqno - 1u;
                            store32(packet + 38, seq);
                            mesh_reassign_xseqno = seq;
                            discard(ctx, 6, 0xc2e);
                            timeout_count = 0;
                            break;
                        }
                        timeout_count = 0;
                    }
                } else {
                    log = get_logger();
                    if (log) {
                        uint32_t time = log_time();
                        int32_t max_wnd = (int32_t)g_mesh_xon_cfg_qsize /
                            (2 * (int32_t)g_mesh_ext_cfg[189] + 1);
                        uint32_t timeout = window_timeout();
                        log(2, tag,
                            "W (%d) %s: [%s,%d] [WND-RX]max_wnd:%d, %d ms timeout, seqno:%d, xseqno:%d, no_wnd_count:%d, timeout_count:%d\n",
                            time, tag, source_file, 0xc37, max_wnd, timeout,
                            load32(packet + 34), load32(packet + 38),
                            no_window_count, timeout_count);
                    }
                    ++timeout_count;
                    request_flag = 0;
                }
            }

            if (load32(mesh_xon) == 0 ||
                xon_memcmp(mesh_xon + 8, g_mesh_current_parent, 6) != 0)
                continue;

        transmit:
            seq = load32(mesh_xon);
            flags = (load32(packet + 18) & 0xffffc1ffu) | ((seq & 31u) << 9);
            store32(packet + 18, flags);

            if ((flags & 0x0800c000u) == 0 &&
                xon_memcmp(packet + 22, MESH_BCAST_ADDR, 6) != 0 &&
                ((packet[22] & 1u) == 0 || (packet[14] & 32u) != 0)) {
                mesh_mutex_lock(load32(mesh_ack_state_mbox + 4), task_name, 0xc60);
                err = esp_mesh_best_effort_tx(ctx, &reason);
                mesh_mutex_unlock(load32(mesh_ack_state_mbox + 4), task_name, 0xc62);

                if (err == 0 && reason == 1) {
                    store32(mesh_xon, load32(mesh_xon) - 1u);
                    goto discard_sent;
                }
                if (reason == 7) {
                    store32(mesh_xon, 0);
                } else {
                    seq = mesh_reassign_xseqno - 1u;
                    mesh_reassign_xseqno = seq;
                    store32(packet + 38, seq);
                }
            } else {
                uint8_t *frame = (uint8_t *)(uintptr_t)load32(ctx);
                xon_memcpy(frame, destination, 6);
                wifi_get_macaddr(ctx[18], frame + 6);
                frame[12] = 0xee;
                frame[13] = 0xee;

                for (;;) {
                    err = esp_wifi_mesh_tx(ctx[18], (void *)(uintptr_t)load32(ctx),
                                           load16(ctx + 4), destination);
                    if ((load32(packet + 18) & 0x01000000u) == 0 || err != 84)
                        break;
                    delay_ms(10);
                    if ((load32(packet + 18) & 0x01000000u) == 0)
                        goto discard_sent;
                }
            }

            if (err == 0 && reason == 1)
                store32(mesh_xon, load32(mesh_xon) - 1u);

        discard_sent:
            discard(ctx, reason, 0xca6);
            if (err == 0x4004u)
                mesh_tx_tid_stop(1);
            break;
        }
    }

    mesh_tx_tid_stop(1);
    uint32_t stop_group = g_mesh_stop_event_group;
    store32(mesh_tx_task + 40, 0);
    if (stop_group != 0)
        ((osi_binary)g_osi_funcs_p[OSI_SET_BITS])(stop_group, 4);

    log_line(2, "W (%d) %s: [%s,%d] <done>MESH_STOP_EVENT_BIT_XON\n", 0xcb4);
    log_line(2, "W (%d) %s: [%s,%d] <stop>xon\n", 0xcb5);
    return ((osi_unary)g_osi_funcs_p[OSI_TASK_DELETE])(0);
}
