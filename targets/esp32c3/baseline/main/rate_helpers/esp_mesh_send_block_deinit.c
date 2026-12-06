/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_block_running;
extern uint8_t send_block_mbox[12];
extern void *send_block_flush_mbox;
extern uint32_t g_mesh_stop_event_group;
extern void **g_osi_funcs_p;

extern void esp_mesh_free_context(void *, const char *, int);

typedef int32_t (*queue_send_fn)(void *, const void *, uint32_t);
typedef int32_t (*queue_recv_fn)(void *, void *, uint32_t);
typedef uint32_t (*event_wait_fn)(void *, uint32_t, int32_t, int32_t,
                                  uint32_t);

typedef uint32_t mailbox_word __attribute__((__may_alias__));

uint32_t esp_mesh_send_block_deinit(void);

/* The inactive path leaves the incoming RV32 a0 register unchanged. */
__asm__(
    ".pushsection .text.esp_mesh_send_block_deinit,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl esp_mesh_send_block_deinit\n"
    ".type esp_mesh_send_block_deinit,@function\n"
    "esp_mesh_send_block_deinit:\n"
    "tail mesh_send_block_deinit_impl\n"
    ".size esp_mesh_send_block_deinit,.-esp_mesh_send_block_deinit\n"
    ".popsection\n"
);

static uint32_t __attribute__((__used__, __noinline__, __noclone__))
mesh_send_block_deinit_impl(uint32_t incoming_a0)
{
    void *context = 0;

    if (is_block_running == 0)
        return incoming_a0;

    is_block_running = 0;

    void *send_queue =
        (void *)(uintptr_t)*(const mailbox_word *)(const void *)send_block_mbox;

    if (send_queue != 0) {
        uint32_t stop_message[5] = {0, 0, 0, 0, UINT32_MAX};
        queue_send_fn send = (queue_send_fn)g_osi_funcs_p[108 / 4];
        (void)send(send_queue, stop_message, 0);
    }

    for (;;) {
        void *flush_queue = send_block_flush_mbox;
        if (flush_queue == 0)
            break;

        queue_recv_fn receive = (queue_recv_fn)g_osi_funcs_p[116 / 4];
        if (receive(flush_queue, &context, 0) != 1)
            break;

        esp_mesh_free_context(context, "esp_mesh_send_block_deinit", 0x0de6);
        context = 0;
    }

    event_wait_fn wait = (event_wait_fn)g_osi_funcs_p[140 / 4];
    void *event_group = (void *)(uintptr_t)g_mesh_stop_event_group;
    send_block_flush_mbox = 0;
    return wait(event_group, 64, 0, 1, UINT32_MAX);
}
