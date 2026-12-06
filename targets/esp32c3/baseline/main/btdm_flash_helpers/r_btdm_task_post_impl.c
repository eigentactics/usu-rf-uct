/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct btdm_post_message {
    uint32_t header;
    void *payload;
};

struct btdm_post_osi {
    unsigned char reserved_0[56];
    int32_t (*sem_give)(void *);
    unsigned char reserved_60[24];
    int32_t (*queue_send)(void *, void *, uint32_t);
    unsigned char reserved_88[28];
    void *(*allocate)(size_t);
    unsigned char reserved_120[4];
    void (*deallocate)(void *);
};

struct btdm_post_anchor {
    unsigned char reserved_0[8];
    void *semaphore;
};

_Static_assert(sizeof(struct btdm_post_message) == 8, "RV32 message size");
_Static_assert(offsetof(struct btdm_post_message, payload) == 4, "payload offset");
_Static_assert(offsetof(struct btdm_post_osi, sem_give) == 56, "sem_give offset");
_Static_assert(offsetof(struct btdm_post_osi, queue_send) == 84, "queue_send offset");
_Static_assert(offsetof(struct btdm_post_osi, allocate) == 116, "allocate offset");
_Static_assert(offsetof(struct btdm_post_osi, deallocate) == 124, "deallocate offset");
_Static_assert(offsetof(struct btdm_post_anchor, semaphore) == 8, "semaphore offset");

extern const struct btdm_post_osi *volatile r_osi_funcs_p;
extern void *volatile g_rw_schd_queue;
extern volatile int32_t g_bt_plf_log_level;

/*
 * The disassembly does not include the contents of .LC0 or identify a
 * public symbol for .LANCHOR0. When linking separately from task.o, expose
 * aliases for these original objects and set the macros to their names.
 */
#ifndef BTDM_POST_LOG_ASM
#define BTDM_POST_LOG_ASM "w59_task_LC0"
#endif

#ifndef BTDM_POST_ANCHOR_ASM
#define BTDM_POST_ANCHOR_ASM "w59_task_LANCHOR0"
#endif

extern const char btdm_post_log[] __asm__(BTDM_POST_LOG_ASM);
extern const volatile struct btdm_post_anchor btdm_post_anchor
    __asm__(BTDM_POST_ANCHOR_ASM);

extern int ets_printf(const char *, ...);
extern void *btdm_post_memcpy(void *, const void *, size_t) __asm__("memcpy");

int32_t r_btdm_task_post_impl(uint32_t event, uint32_t subevent,
                              const void *data, int32_t length,
                              uint32_t wait)
{
    int32_t result = 0;

    if (((UINT32_C(0x2f84) >> (event & 31u)) & 1u) != 0u) {
        struct btdm_post_message message;
        message.header = (event & 0xffu) | ((subevent & 0xffu) << 8);
        message.payload = NULL;

        const struct btdm_post_osi *osi = r_osi_funcs_p;

        if (data != NULL && length > 0) {
            message.header |= UINT32_C(0x80000000);
            message.payload = osi->allocate((size_t)length);
            if (message.payload == NULL) {
                result = -2;
                goto signal;
            }
            btdm_post_memcpy(message.payload, data, (size_t)length);
        } else {
            message.payload = (void *)data;
        }

        osi = r_osi_funcs_p;
        void *queue = g_rw_schd_queue;
        int32_t sent = osi->queue_send(queue, &message, 0u - wait);

        if (wait != 0u && sent != 1) {
            if (g_bt_plf_log_level > 0)
                ets_printf(btdm_post_log);

            osi = r_osi_funcs_p;
            osi->deallocate(message.payload);
            result = -3;
        }
    }

signal:
    r_osi_funcs_p->sem_give(btdm_post_anchor.semaphore);
    return result;
}
