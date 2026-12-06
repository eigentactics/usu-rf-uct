/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_ack_state_mbox[12];
extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t g_is_wifi_connected;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_stop_event_group;
extern uint32_t g_log_level;
extern uint32_t mesh_w50_mesh_tx_fail_cnt_8;
extern void **g_osi_funcs_p;

extern void mesh_tx_tid_stop(uint32_t);
extern void *tx_task_main(uint32_t, volatile uint8_t *, volatile uint8_t *);
extern void esp_mesh_discard_context(void *, uint32_t, const char *, uint32_t);
extern uint32_t esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                      const char *, uint32_t);
extern void mesh_mutex_lock(void *, const char *, uint32_t);
extern void mesh_mutex_unlock(void *, const char *, uint32_t);
extern uint32_t esp_mesh_best_effort_tx(void *, uint32_t *);
extern void wifi_get_macaddr(uint32_t, void *);
extern uint32_t esp_wifi_mesh_tx(uint32_t, void *, uint32_t, const void *);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern void route_announce_timer_start(void);
extern int esp_mesh_get_layer(void);

/* Keep the calls to these symbols even when their lengths are constant. */
extern void *mesh_lib_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *mesh_lib_memset(void *, int, size_t) __asm__("memset");
extern int mesh_lib_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef uint32_t (*queue_receive_fn)(void *, void *, uint32_t);
typedef uint32_t (*queue_count_fn)(void *);
typedef uint32_t (*clock_fn)(void);
typedef uint32_t (*ticks_fn)(uint32_t);
typedef void (*delay_fn)(uint32_t);
typedef void (*event_set_fn)(void *, uint32_t);
typedef uint32_t (*task_delete_fn)(void *);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

enum {
    OSI_QUEUE_RECEIVE = 116 / 4,
    OSI_QUEUE_COUNT   = 120 / 4,
    OSI_EVENT_SET     = 132 / 4,
    OSI_TASK_DELETE   = 152 / 4,
    OSI_TASK_DELAY    = 156 / 4,
    OSI_MS_TO_TICKS   = 160 / 4,
    OSI_LOG           = 332 / 4,
    OSI_CLOCK         = 340 / 4
};

static const char task_name[] = "mesh_tx_task_main";
static const char tag[] = "mesh";
static const char source_file[] = "mesh_schedule.c";
static const char fmt_inactive[] =
    "I (%d) %s: <stop>inactive, tx ps enabled:%d, ps_tx_waiting:%d\n";
static const char fmt_pandora[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char fmt_null_ctx[] = "E (%d) %s: [%s,%d] ctx NULL\n";
static const char fmt_null_buf[] =
    "E (%d) %s: [%s,%d] ctx:%p<%s>, ctx->buf NULL\n";
static const char fmt_bad_len[] = "E (%d) %s: [%s,%d] invalid ctx->len:%d\n";
static const char fmt_switch[] =
    "I (%d) %s: %d<layer:%d>%s %s to %02x:%02x:%02x:%02x:%02x:%02x\n";
static const char fmt_done[] =
    "W (%d) %s: [%s,%d] <done>MESH_STOP_EVENT_BIT_TX\n";
static const char fmt_stop[] = "W (%d) %s: [%s,%d] <stop>tx\n";

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t x)
{
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
    p[2] = (uint8_t)(x >> 16);
    p[3] = (uint8_t)(x >> 24);
}

static void *load_pointer(const uint8_t *p)
{
    return (void *)(uintptr_t)load_le32(p);
}

static unsigned mesh_header_size(void)
{
    return g_mesh_topology ? 33u : 28u;
}

static int has_option(const uint8_t *frame, uint32_t flags)
{
    if ((flags & 0x01000000u) &&
        (uint32_t)frame[15] * 4u - mesh_header_size() > 3u)
        return 1;
    if ((flags & 0x00800000u) &&
        (uint32_t)frame[15] * 4u - mesh_header_size() > 2u)
        return 1;
    return 0;
}

static log_fn get_logger(void ***table)
{
    *table = g_osi_funcs_p;
    return *table ? (log_fn)(*table)[OSI_LOG] : (log_fn)0;
}

static void log_at(unsigned level, const char *format, unsigned line)
{
    void **osi;
    log_fn log = get_logger(&osi);
    if (log) {
        uint32_t now = ((clock_fn)osi[OSI_CLOCK])();
        log(level, tag, format, now, tag, source_file, line);
    }
}

static void delay_for_retry(void)
{
    void **osi = g_osi_funcs_p;
    delay_fn delay = (delay_fn)osi[OSI_TASK_DELAY];
    uint32_t ticks = ((ticks_fn)osi[OSI_MS_TO_TICKS])(10);
    delay(ticks);
}

struct nwk_event {
    uint32_t id;
    struct {
        uint8_t kind;
        uint8_t padding[3];
        uint32_t value;
        uint8_t tail[172];
    } data;
};

static void prepare_event(struct nwk_event *event, uint8_t kind,
                          const uint8_t *frame)
{
    mesh_lib_memset(&event->data, 0, 180);
    event->id = 37;
    event->data.kind = kind;
    event->data.value = load_le32(frame + 34);
}

uint32_t mesh_tx_task_main(void *arg0, void *arg1, uint32_t arg2, uint32_t arg3)
{
    volatile uint8_t *running = mesh_tx_task + 12;
    volatile uint8_t *inactive = mesh_tx_task + 20;
    uint8_t tid = 14;
    uint32_t discard_reason = 9;
    struct nwk_event event;
    void *ps_queue;

    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    *inactive = 0;
    ps_queue = load_pointer(mesh_tx_mbox + 120);

    while (*running) {
        uint8_t *ctx;
        uint8_t *frame;
        uint8_t *option;
        uint32_t flags;
        uint32_t status = 0;
        void **osi;
        log_fn log;

        discard_reason = 9;
        if (*inactive) {
            tid = 14;
            if (((queue_receive_fn)g_osi_funcs_p[OSI_QUEUE_RECEIVE])(
                    load_pointer(mesh_tx_mbox + 144), &tid, UINT32_MAX) == 1) {
                uint8_t received = tid;
                *inactive = 0;
                if (received == 15) {
                    uint32_t waiting =
                        ((queue_count_fn)g_osi_funcs_p[OSI_QUEUE_COUNT])(ps_queue);
                    if (g_log_level > 2 && (log = get_logger(&osi)) != 0) {
                        uint32_t now = ((clock_fn)osi[OSI_CLOCK])();
                        log(3, tag, fmt_inactive, now, tag,
                            g_mesh_init_ps_type != 0, waiting);
                    }
                    mesh_tx_tid_stop(0);
                }
            }
        }

        tid = 14;
        if (g_mesh_init_ps_type &&
            ((queue_count_fn)g_osi_funcs_p[OSI_QUEUE_COUNT])(ps_queue) != 0 &&
            ((queue_receive_fn)g_osi_funcs_p[OSI_QUEUE_RECEIVE])(
                ps_queue, &tid, UINT32_MAX) != 1)
            log_at(1, fmt_pandora, 0x8b0);

        ctx = tx_task_main(tid, inactive, running);
        if (!*running)
            break;
        if (*inactive)
            continue;

        if (!ctx) {
            log_at(1, fmt_null_ctx, 0x8c0);
            log_at(1, fmt_pandora, 0x8c0);
            goto recheck_buffer;
        }
        if (!load_pointer(ctx)) {
            log = get_logger(&osi);
            if (log) {
                uint32_t now = ((clock_fn)osi[OSI_CLOCK])();
                const char *label = (load_le32(ctx + 40) & 16u) ? "stop" : "";
                log(1, tag, fmt_null_buf, now, tag, source_file, 0x8c0,
                    (void *)ctx, label);
            }
        recheck_buffer:
            if (!load_pointer(ctx))
                log_at(1, fmt_pandora, 0x8c0);
        } else {
            unsigned minimum = mesh_header_size() + 14u;
            if (load_le16(ctx + 4) >= minimum)
                goto prepare_frame;
            log = get_logger(&osi);
            if (log) {
                uint32_t now = ((clock_fn)osi[OSI_CLOCK])();
                log(1, tag, fmt_bad_len, now, tag, source_file, 0x8c0,
                    load_le16(ctx + 4));
            }
        }
        esp_mesh_discard_context(ctx, 8, task_name, 0x8c0);

    prepare_frame:
        tid = (uint8_t)((load_le32(ctx + 40) >> 9) & 31u);
        {
            unsigned header_size = mesh_header_size();
            frame = load_pointer(ctx);
            option = frame + 14u + header_size;
        }
        flags = load_le32(frame + 18);

        if (tid != 8 && (flags & 0x0100c000u) == 0x01000000u) {
            uint32_t seq = load_le32(frame + 38);
            if (seq != 0 && seq != 0x0fffffffu &&
                esp_mesh_txupQ_pending(ctx, 2, seq, task_name, 0x8f3) == 0x4004) {
                esp_mesh_discard_context(ctx, 0x4004, task_name, 0x8fc);
                continue;
            }
        }
        if (tid != 6 && tid != 7)
            store_le32(frame + 38, 0x0fffffffu);

        flags = load_le32(frame + 18);
        if (!(flags & 0x0800c000u) &&
            mesh_lib_memcmp(frame + 22, MESH_BCAST_ADDR, 6) != 0 &&
            (!(frame[22] & 1u) || (frame[14] & 32u))) {
            int option_four = has_option(frame, flags) && option[0] == 4;
            if (!option_four || !(load_le32(ctx + 40) & 1u)) {
                if (!option_four || g_is_wifi_connected) {
                    mesh_mutex_lock(load_pointer(mesh_ack_state_mbox + 4),
                                    task_name, 0x937);
                    status = esp_mesh_best_effort_tx(ctx, &discard_reason);
                    mesh_mutex_unlock(load_pointer(mesh_ack_state_mbox + 4),
                                      task_name, 0x939);
                }
                goto finish_context;
            }
        }

        {
            uint8_t *link_frame = load_pointer(ctx);
            mesh_lib_memcpy(link_frame, ctx + 6, 6);
            wifi_get_macaddr(ctx[18], link_frame + 6);
            link_frame[12] = 0xee;
            link_frame[13] = 0xee;
        }

        for (;;) {
            if (tid == 5 && has_option(frame, load_le32(frame + 18))) {
                uint8_t kind = option[0];
                if ((kind == 3 || kind == 4) &&
                    ((uint8_t)g_mesh_is_root || !g_is_wifi_connected)) {
                    if (kind == 4 && has_option(frame, load_le32(frame + 18))) {
                        prepare_event(&event, 7, frame);
                        if (esp_mesh_push_to_nwk_queue(&event, 0))
                            log_at(1, fmt_pandora, 0x952);
                    }
                    status = 0;
                    break;
                }
            }

            status = esp_wifi_mesh_tx(ctx[18], load_pointer(ctx),
                                     load_le16(ctx + 4), ctx + 6);
            flags = load_le32(frame + 18);
            if (status == 0)
                break;
            if ((flags & 0x01000000u) && status == 84) {
                delay_for_retry();
            } else if (has_option(frame, flags) && option[0] == 4) {
                prepare_event(&event, 8, frame);
                delay_for_retry();
                if (esp_mesh_push_to_nwk_queue(&event, 0))
                    log_at(1, fmt_pandora, 0x969);
            }
            if (!(load_le32(frame + 18) & 0x01000000u) || status != 84)
                break;
        }

        if (g_is_wifi_connected && !(uint8_t)g_mesh_is_root && tid == 5 &&
            (load_le32(ctx + 40) & 1u) &&
            has_option(frame, load_le32(frame + 18)) && option[0] == 3)
            route_announce_timer_start();

        if (tid == 5 && has_option(frame, load_le32(frame + 18)) &&
            option[0] == 1 && (load_le32(ctx + 40) & 1u) &&
            g_log_level > 2 && (log = get_logger(&osi)) != 0) {
            uint32_t now = ((clock_fn)osi[OSI_CLOCK])();
            int layer = esp_mesh_get_layer();
            const char *direction = (load_le32(ctx + 40) & 1u) ?
                                    "xmit" : "forward";
            const char *kind = option[3] ? "MESH_PKT_ROOT_SWITCH_ACK" :
                                           "MESH_PKT_ROOT_SWITCH_REQ";
            log(3, tag, fmt_switch, now, tag, 0x97b, layer, direction, kind,
                (unsigned)frame[22], (unsigned)frame[23], (unsigned)frame[24],
                (unsigned)frame[25], (unsigned)frame[26], (unsigned)frame[27]);
        }

    finish_context:
        if (status != 0)
            ++mesh_w50_mesh_tx_fail_cnt_8;
        esp_mesh_discard_context(ctx, discard_reason, task_name, 0x9d1);
        if (status == 0x4004)
            mesh_tx_tid_stop(0);
    }

    mesh_tx_tid_stop(0);
    {
        uint32_t stop_group = g_mesh_stop_event_group;
        *(volatile mesh_word *)(mesh_tx_task + 16) = 0;
        if (stop_group != 0)
            ((event_set_fn)g_osi_funcs_p[OSI_EVENT_SET])(
                (void *)(uintptr_t)stop_group, 2);
    }
    log_at(2, fmt_done, 0x9dc);
    log_at(2, fmt_stop, 0x9dd);
    return ((task_delete_fn)g_osi_funcs_p[OSI_TASK_DELETE])(NULL);
}
