/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint8_t mesh_tx_mbox[168];
extern void **g_osi_funcs_p;

extern int32_t mesh_get_tx_pending(int32_t *pending);
extern void esp_mesh_print_txQ_waiting(void);
extern void esp_mesh_print_rxQ_waiting(void);
extern void mesh_flush_txQ(int32_t tid, int32_t count);

/* Keep the original external memset call even when builtins are enabled. */
extern void *mesh_flush_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mailbox_word_t __attribute__((__may_alias__));
typedef int32_t (*queue_count_fn)(void *);
typedef uint32_t (*read_word_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static int32_t mailbox_waiting(unsigned offset)
{
    void **osi = g_osi_funcs_p;
    mailbox_word_t handle =
        *(const volatile mailbox_word_t *)(mesh_tx_mbox + offset);

    return ((queue_count_fn)osi[120 / 4])((void *)(uintptr_t)handle);
}

static void flush_and_log(int32_t tid, int32_t count, int line,
                          const char *format)
{
    static const char tag[] = "mesh";

    mesh_flush_txQ(tid, count);

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    log_write_fn log_write = (log_write_fn)osi[332 / 4];
    if (log_write == NULL)
        return;

    uint32_t timestamp = ((read_word_fn)osi[340 / 4])();
    uint32_t heap = ((read_word_fn)g_osi_funcs_p[184 / 4])();

    log_write(3, tag, format, timestamp, tag, line, count, heap);
}

uint32_t esp_mesh_tx_tid_flush(void)
{
    int32_t pending[6];
    mesh_flush_memset(pending, 0, sizeof pending);
    mesh_get_tx_pending(pending);
    esp_mesh_print_txQ_waiting();
    esp_mesh_print_rxQ_waiting();

    int32_t count = pending[5];
    if (count != 0) {
        flush_and_log(8, count, 1896,
                      "I (%d) %s: %d<flush>bcast, waitingQ:%d, heap:%d\n");
    } else {
        count = mailbox_waiting(12);
        if (count > 0) {
            flush_and_log(1, count, 1902,
                          "I (%d) %s: %d<flush>xon, waitingQ:%d, heap:%d\n");
        }
    }

    /* The original tests only the low byte on this little-endian target. */
    if (*(const unsigned char *)&g_mesh_is_root != 0) {
        count = mailbox_waiting(12);
        if (count != 0) {
            flush_and_log(1, count, 1911,
                          "I (%d) %s: %d<flush>xon request, waitingQ:%d, heap:%d\n");
        }

        count = mailbox_waiting(60);
        if (count != 0) {
            flush_and_log(5, count, 1917,
                          "I (%d) %s: %d<flush>mgmt, waitingQ:%d, heap:%d\n");
        }
    }

    return 0;
}
