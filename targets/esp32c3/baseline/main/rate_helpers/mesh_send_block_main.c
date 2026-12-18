/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t is_block_running;
extern uint8_t send_block_mbox[12];
extern void *send_block_flush_mbox;
extern void *send_block_task;
extern uint8_t g_mesh_self_sta_addr[6];
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_stop_event_group;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void mesh_send_block_deinit(void);
extern void esp_mesh_send_sem_signal(void);
extern void esp_mesh_free_context(void *, const char *, unsigned);
extern void esp_mesh_discard_context(void *, uint32_t, const char *, unsigned);
/* Retail passes the message's context (message+12, lw a1,56(sp) at +0x60) as the second argument,
 * which esp_mesh_process_txupQ_pending reads (argfix batch, 2026-12-17). */
extern uint32_t esp_mesh_process_txupQ_pending(unsigned, void *);
extern uint32_t esp_mesh_available_txupQ_num(const uint8_t *, void *);
extern uint32_t esp_mesh_push_to_tcpip_queue(uint8_t **, uint32_t);
extern uint32_t esp_mesh_push_to_tx_queue(uint8_t **, uint32_t);

typedef uint32_t (*block_queue_fn)(void *, void *, uint32_t);
typedef uint32_t (*block_get_u32_fn)(void);
typedef uint32_t (*block_ms_to_ticks_fn)(uint32_t);
typedef void (*block_delay_fn)(uint32_t);
typedef uint32_t (*block_event_set_fn)(uint32_t, uint32_t);
typedef uint32_t (*block_task_delete_fn)(void *);
typedef void (*block_log_fn)(unsigned, const char *, const char *, ...);

enum {
    OSI_QUEUE_SEND       = 108 / 4,
    OSI_QUEUE_RECV       = 116 / 4,
    OSI_EVENT_SET        = 132 / 4,
    OSI_TASK_DELETE      = 152 / 4,
    OSI_TASK_DELAY       = 156 / 4,
    OSI_MS_TO_TICKS      = 160 / 4,
    OSI_FREE_HEAP        = 184 / 4,
    OSI_LOG              = 332 / 4,
    OSI_LOG_TIMESTAMP    = 340 / 4
};

struct block_message {
    uint8_t tid;
    uint8_t reserved[3];
    void *flush_queue;
    void *reply_queue;
    uint8_t *context;
    uint32_t reason;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(sizeof(struct block_message) == 20, "unexpected message size");
_Static_assert(offsetof(struct block_message, context) == 12,
               "unexpected context offset");
_Static_assert(offsetof(struct block_message, reason) == 16,
               "unexpected reason offset");

typedef uint32_t block_word __attribute__((__may_alias__));
typedef uint16_t block_half __attribute__((__may_alias__));

static const char block_tag[] = "mesh";
static const char block_function[] = "mesh_send_block_main";
static const char block_file[] = "mesh_schedule.c";

static block_log_fn block_info_logger(void ***table_out)
{
    if (g_log_level <= 2)
        return NULL;

    void **table = g_osi_funcs_p;
    if (table == NULL)
        return NULL;

    *table_out = table;
    return (block_log_fn)table[OSI_LOG];
}

static void block_heap_log(const char *format, int line)
{
    void **table;
    block_log_fn log = block_info_logger(&table);
    if (log != NULL) {
        uint32_t timestamp = ((block_get_u32_fn)table[OSI_LOG_TIMESTAMP])();
        uint32_t heap = ((block_get_u32_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
        log(3, block_tag, format, (int)timestamp, block_tag, line, (int)heap);
    }
}

static void block_pandora_log(int line)
{
    void **table = g_osi_funcs_p;
    if (table != NULL) {
        block_log_fn log = (block_log_fn)table[OSI_LOG];
        if (log != NULL) {
            uint32_t timestamp = ((block_get_u32_fn)table[OSI_LOG_TIMESTAMP])();
            log(1, block_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                (int)timestamp, block_tag, block_file, line);
        }
    }
}

static void block_context_log(const char *format, int line,
                              const uint8_t *tid_slot, uint8_t **context_slot)
{
    void **table;
    block_log_fn log = block_info_logger(&table);
    if (log != NULL) {
        uint32_t timestamp = ((block_get_u32_fn)table[OSI_LOG_TIMESTAMP])();
        uint8_t *context = *context_slot;
        int tid = *tid_slot;
        uint32_t buffer = *(const block_word *)(context + 0);
        int length = *(const block_half *)(context + 4);

        log(3, block_tag, format, (int)timestamp, block_tag, line, tid,
            (void *)context, length, (void *)(uintptr_t)buffer);
    }
}

uint32_t mesh_send_block_main(void)
{
    struct block_message message;
    uint8_t tid = 14;
    is_block_running = 1;
    uint8_t *context = NULL;

    while (is_block_running != 0) {
        block_queue_fn receive = (block_queue_fn)g_osi_funcs_p[OSI_QUEUE_RECV];
        void *queue = (void *)(uintptr_t)*(const block_word *)send_block_mbox;
        message.reason = 0;
        message.context = NULL;
        send_block_flush_mbox = NULL;

        if (receive(queue, &message, UINT32_MAX) != 1)
            continue;

        context = message.context;
        uint32_t reason = message.reason;

        if (reason == UINT32_MAX) {
            if (context != NULL)
                block_pandora_log(358);
            break;
        }

        if (context == NULL || *(const block_word *)context == 0) {
            block_heap_log("I (%d) %s: %d[block]signal, ctx null, heap:%d\n", 365);
            esp_mesh_send_sem_signal();
            esp_mesh_free_context(context, block_function, 368);
            continue;
        }

        if (reason == 0x400d) {
            tid = message.tid;
            void *flush_queue = message.flush_queue;
            void *reply_queue = message.reply_queue;
            send_block_flush_mbox = flush_queue;

            if (flush_queue != NULL) {
                if (esp_mesh_process_txupQ_pending(tid, context) != 0)
                    block_pandora_log(423);

                block_queue_fn send = (block_queue_fn)g_osi_funcs_p[OSI_QUEUE_SEND];
                if (send(flush_queue, &context, UINT32_MAX) == 1) {
                    if (reply_queue != NULL) {
                        send = (block_queue_fn)g_osi_funcs_p[OSI_QUEUE_SEND];
                        send(reply_queue, &tid, 0);
                    }
                } else {
                    block_context_log(
                        "I (%d) %s: %d[block]error, tid:%d, ctx:%p, len:%d, buf:%p\n",
                        433, &tid, &context);
                    esp_mesh_discard_context(context, 0x400c, block_function, 435);
                }
            } else {
                block_context_log(
                    "I (%d) %s: %d[block]error, tid:%d, ctx:%p, len:%d, buf:%p, mbox null\n",
                    438, &tid, &context);
                esp_mesh_free_context(context, block_function, 440);
            }

            send_block_flush_mbox = NULL;
            esp_mesh_send_sem_signal();
            continue;
        }

        if (reason == 0x4012) {
            for (;;) {
                uint32_t available = esp_mesh_available_txupQ_num(g_mesh_self_sta_addr, NULL);
                if (available == 0x4004) {
                    block_heap_log(
                        "I (%d) %s: %d[block]mesh isn't started, heap:%d\n", 377);
                    esp_mesh_send_sem_signal();
                    esp_mesh_discard_context(context, 0x4004, block_function, 380);
                    context = NULL;
                    break;
                }
                if (available != 0)
                    break;

                void **table = g_osi_funcs_p;
                block_delay_fn delay = (block_delay_fn)table[OSI_TASK_DELAY];
                uint32_t ticks = ((block_ms_to_ticks_fn)table[OSI_MS_TO_TICKS])(10);
                delay(ticks);
                if (is_block_running == 0 || context == NULL)
                    break;
            }

            if (context != NULL) {
                uint32_t flags = *(const block_word *)(context + 40);
                uint32_t timeout_ms = *(const block_word *)(context + 36);
                *(block_word *)(context + 40) = flags | 2u;

                int is_root = *(const unsigned char *)&g_mesh_is_root != 0;
                uint32_t ticks =
                    ((block_ms_to_ticks_fn)g_osi_funcs_p[OSI_MS_TO_TICKS])(timeout_ms);
                uint32_t err = is_root
                    ? esp_mesh_push_to_tcpip_queue(&context, ticks)
                    : esp_mesh_push_to_tx_queue(&context, ticks);

                if (err != 0) {
                    void **table;
                    block_log_fn log = block_info_logger(&table);
                    if (log != NULL) {
                        uint32_t timestamp =
                            ((block_get_u32_fn)table[OSI_LOG_TIMESTAMP])();
                        if (is_root) {
                            log(3, block_tag, "I (%d) %s: %d[block]deliver toDS, err:0x%x\n",
                                (int)timestamp, block_tag, 398, (unsigned)err);
                        } else {
                            log(3, block_tag, "I (%d) %s: %d[block]push to tx q, err:0x%x\n",
                                (int)timestamp, block_tag, 404, (unsigned)err);
                        }
                    }
                    block_pandora_log(is_root ? 400 : 406);
                }
                esp_mesh_send_sem_signal();
            }
            continue;
        }

        void **table;
        block_log_fn log = block_info_logger(&table);
        if (log != NULL) {
            uint32_t timestamp = ((block_get_u32_fn)table[OSI_LOG_TIMESTAMP])();
            log(3, block_tag, "I (%d) %s: %d[block]reason:%d\n",
                (int)timestamp, block_tag, 451, (int)reason);
        }
    }

    send_block_task = NULL;
    mesh_send_block_deinit();

    uint32_t group = g_mesh_stop_event_group;
    if (group != 0)
        ((block_event_set_fn)g_osi_funcs_p[OSI_EVENT_SET])(group, 64);

    return ((block_task_delete_fn)g_osi_funcs_p[OSI_TASK_DELETE])(NULL);
}
