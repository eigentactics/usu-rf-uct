/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_ack_state_mbox[12];
extern uint8_t mesh_new_wnd_mbox[12];
extern uint8_t is_mesh_tx_started;
extern void **g_osi_funcs_p;

extern void esp_mesh_free_context(void *, const char *, uint32_t);
extern uint32_t esp_mesh_free_mbox(void *);

/* Keep these as external memset calls even with a constant size. */
extern void *call_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef int32_t (*queue_receive_fn)(void *, void *, uint32_t);
typedef void (*delete_fn)(void *);

static void *load_handle(const uint8_t *p)
{
    return (void *)(uintptr_t)*(const alias_word *)p;
}

static void clear_word(uint8_t *p)
{
    *(volatile alias_word *)p = 0;
}

static void clear_mbox_words(uint8_t *mbox)
{
    clear_word(mbox);
    clear_word(mbox + 4);
    clear_word(mbox + 8);
}

static int32_t receive_now(void *queue, void *item)
{
    return ((queue_receive_fn)g_osi_funcs_p[29])(queue, item, 0);
}

static void drain_mbox(const uint8_t *mbox, void *item)
{
    void *queue;

    while ((queue = load_handle(mbox)) != NULL) {
        if (receive_now(queue, item) != 1)
            break;
    }
}

uint32_t mesh_tx_task_deinit(void)
{
    static const char caller[] = "mesh_tx_task_deinit";
    _Alignas(16) struct {
        uint8_t pad[3];
        uint8_t discard;
        void *context;
        uint8_t ack[8];
        uint8_t window[16];
    } scratch;
    void *handle;
    uint32_t result;

    scratch.context = NULL;
    for (size_t offset = 0; offset < sizeof mesh_tx_mbox; offset += 12) {
        uint8_t *mbox = mesh_tx_mbox + offset;
        void *queue;

        while ((queue = load_handle(mbox)) != NULL) {
            if (receive_now(queue, &scratch.context) != 1)
                break;
            esp_mesh_free_context(scratch.context, caller, 0xD7Cu);
            scratch.context = NULL;
        }
        esp_mesh_free_mbox(mbox);
        call_memset(mbox, 0, 12);
    }

    for (size_t offset = 144; offset < sizeof mesh_tx_mbox; offset += 12) {
        uint8_t *mbox = mesh_tx_mbox + offset;

        drain_mbox(mbox, &scratch.discard);
        esp_mesh_free_mbox(mbox);
        call_memset(mbox, 0, 12);
    }

    for (size_t offset = 0; offset < sizeof mesh_tx_task; offset += 24) {
        uint8_t *mbox = mesh_tx_task + offset;

        drain_mbox(mbox, &scratch.discard);
        esp_mesh_free_mbox(mbox);
        call_memset(mbox, 0, 12);
    }

    handle = load_handle(mesh_tx_task + 16);
    if (handle != NULL)
        ((delete_fn)g_osi_funcs_p[38])(handle);

    handle = load_handle(mesh_tx_task + 40);
    clear_word(mesh_tx_task + 16);
    if (handle != NULL)
        ((delete_fn)g_osi_funcs_p[38])(handle);
    clear_word(mesh_tx_task + 40);

    drain_mbox(mesh_ack_state_mbox, scratch.ack);
    esp_mesh_free_mbox(mesh_ack_state_mbox);
    clear_mbox_words(mesh_ack_state_mbox);

    drain_mbox(mesh_new_wnd_mbox, scratch.window);
    result = esp_mesh_free_mbox(mesh_new_wnd_mbox);
    clear_mbox_words(mesh_new_wnd_mbox);

    is_mesh_tx_started = 0;
    return result;
}
