/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t is_mesh_tx_started;
extern uint32_t mesh_reassign_xseqno;
extern uint32_t mesh_xreq_seqno;
extern uint8_t mesh_xon[16];
extern uint8_t mesh_conn_leave[712];
extern uint8_t mesh_self_xonseq[12];
extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_ack_state_mbox[12];
extern uint8_t mesh_new_wnd_mbox[12];
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint8_t g_mesh_ext_cfg[208];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_create_mbox(void *, uint32_t, uint32_t);
extern void mesh_tx_task_deinit(void);
extern void mesh_tx_task_main(void *);
extern void mesh_xon_task_main(void *);

extern void *mesh_init_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef int32_t (*mesh_task_create_fn)(void *, const char *, uint32_t,
                                       void *, uint32_t, void *);

uint32_t esp_mesh_tx_task_init(void)
{
    static const char task_names[] = "MTX\0MTXON";
    volatile mesh_word_t *xon = (volatile mesh_word_t *)(void *)mesh_xon;
    volatile mesh_word_t *self_xonseq =
        (volatile mesh_word_t *)(void *)mesh_self_xonseq;
    mesh_task_create_fn task_create;

    if (is_mesh_tx_started != 0)
        return 0;

    mesh_reassign_xseqno = 0;
    mesh_xreq_seqno = 0;
    xon[0] = 0;
    xon[1] = 0;
    xon[2] = 0;
    xon[3] = 0;
    mesh_init_memset(mesh_conn_leave, 0, sizeof mesh_conn_leave);
    self_xonseq[2] = 0;
    self_xonseq[0] = 0;
    self_xonseq[1] = 0;

    uint32_t depth = g_mesh_xon_cfg_qsize + 5u;
    mesh_tx_task[8] |= 1u;
    mesh_tx_task[32] |= 1u;
    if (esp_mesh_create_mbox(mesh_tx_task, depth, 1u) != 0)
        goto fail;
    if (esp_mesh_create_mbox(mesh_tx_task + 24, g_mesh_xon_cfg_qsize + 5u, 1u) != 0)
        goto fail;

    for (unsigned i = 0; i < 14; ++i) {
        uint8_t *mbox = mesh_tx_mbox + 12u * i;

        switch (i) {
        case 5:
            depth = 2u * (g_mesh_ext_cfg[189] + 16u);
            break;
        case 6:
        case 12:
        case 13:
            depth = 1u;
            break;
        case 7:
            depth = 2u * g_mesh_ext_cfg[189] + 1u;
            break;
        case 8:
            depth = 32u;
            break;
        case 9:
            continue;
        case 10:
            depth = 4u * g_mesh_ext_cfg[189] + 2u * g_mesh_xon_cfg_qsize + 66u;
            break;
        default:
            depth = g_mesh_xon_cfg_qsize;
            break;
        }

        mbox[8] |= 1u;
        if (esp_mesh_create_mbox(mbox, depth, 4u) != 0)
            goto fail;
    }

    task_create = (mesh_task_create_fn)g_osi_funcs_p[37];
    mesh_tx_task[12] = 1;
    task_create((void *)mesh_tx_task_main, task_names, 3072u, NULL, 13u,
                mesh_tx_task + 16);
    if (*(const mesh_word_t *)(const void *)(mesh_tx_task + 16) == 0)
        goto fail;

    task_create = (mesh_task_create_fn)g_osi_funcs_p[37];
    mesh_tx_task[36] = 1;
    task_create((void *)mesh_xon_task_main, task_names + 4, 3072u, NULL, 13u,
                mesh_tx_task + 40);
    if (*(const mesh_word_t *)(const void *)(mesh_tx_task + 40) == 0)
        goto fail;

    mesh_ack_state_mbox[8] |= 1u;
    if (esp_mesh_create_mbox(mesh_ack_state_mbox, 32u, 8u) != 0)
        goto fail;
    if (esp_mesh_create_mbox(mesh_new_wnd_mbox, 32u, 16u) != 0)
        return 0x4007u;

    is_mesh_tx_started = 1;
    return 0;

fail:
    mesh_tx_task_deinit();
    return UINT32_MAX;
}
