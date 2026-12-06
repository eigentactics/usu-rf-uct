/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *mutex, const char *caller, uint32_t line);
/* The original forwards the value left in a0 by this call. */
extern uint32_t mesh_mutex_unlock(void *mutex, const char *caller,
                                  uint32_t line);
extern void esp_mesh_free_context(void *context, const char *caller,
                                  uint32_t line);

typedef uint32_t mailbox_word_t __attribute__((__may_alias__));
typedef uint32_t (*queue_receive_t)(void *queue, void *item, uint32_t ticks);

static inline uint8_t *tx_mailbox(uint32_t index)
{
    return mesh_tx_mbox + index * 12u;
}

static inline void *mailbox_handle(const uint8_t *entry, uint32_t offset)
{
    return (void *)(uintptr_t)
        *(const volatile mailbox_word_t *)(entry + offset);
}

static inline uint32_t queue_receive(void *queue, uint32_t *item)
{
    return ((queue_receive_t)g_osi_funcs_p[29])(queue, item, 0);
}

uint32_t mesh_flush_txQ(uint32_t queue_id)
{
    static const char caller[] = "mesh_flush_txQ";
    uint32_t context = 0;
    uint32_t index = 0;
    uint8_t *const entry = tx_mailbox(queue_id);

    if (queue_id <= 8u) {
        mesh_mutex_lock(mailbox_handle(entry, 4), caller, 1851);
        for (;;) {
            void *queue = mailbox_handle(entry, 0);
            if (queue == 0 || queue_receive(queue, &context) != 1u)
                break;

            esp_mesh_free_context((void *)(uintptr_t)context, caller, 1857);
            context = 0;
        }
        return mesh_mutex_unlock(mailbox_handle(entry, 4), caller, 1860);
    }

    const uint8_t threshold = (uint8_t)(queue_id - 10u);
    for (;;) {
        void *queue = mailbox_handle(entry, 0);
        if (queue == 0)
            return 0;

        uint32_t received = queue_receive(queue, &index);
        if (received != 1u)
            return received;
        if (received < threshold)
            continue;

        mesh_mutex_lock(mailbox_handle(tx_mailbox(index), 4), caller, 1868);

        queue = mailbox_handle(tx_mailbox(index), 0);
        if (queue != 0 && queue_receive(queue, &context) == received) {
            esp_mesh_free_context((void *)(uintptr_t)context, caller, 1875);
            context = 0;
        }

        mesh_mutex_unlock(mailbox_handle(tx_mailbox(index), 4), caller, 1878);
    }
}
