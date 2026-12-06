/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies these objects by assembler-local labels.
 * When linking this replacement separately, expose aliases for the original
 * objects and set these macros to the aliases' assembler names. The anchor
 * alias must name the anchor base, not the handle at base + 8.
 */
#ifndef BTDM_TASK_ANCHOR_ASM
#define BTDM_TASK_ANCHOR_ASM "w59_task_LANCHOR0"
#endif

#ifndef BTDM_TASK_ASSERT_TEXT_ASM
#define BTDM_TASK_ASSERT_TEXT_ASM "w59_task_LC1"
#endif

typedef void (*yield_slot_t)(void);
typedef int32_t (*give_from_isr_t)(void *, int32_t *);
typedef int32_t (*send_from_isr_t)(void *, const void *, int32_t *);

struct osi_slots {
    unsigned char pad0[32];
    yield_slot_t yield;
    unsigned char pad1[12];
    give_from_isr_t give;
    unsigned char pad2[36];
    send_from_isr_t send;
};

struct task_anchor {
    unsigned char pad[8];
    void *semaphore;
};

struct task_message {
    uint8_t task;
    uint8_t signal;
    uint16_t reserved;
    uint32_t parameter;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct osi_slots, yield) == 32, "yield slot");
_Static_assert(offsetof(struct osi_slots, give) == 48, "give slot");
_Static_assert(offsetof(struct osi_slots, send) == 88, "send slot");
_Static_assert(offsetof(struct task_anchor, semaphore) == 8, "handle slot");
_Static_assert(offsetof(struct task_message, parameter) == 4, "message layout");
_Static_assert(sizeof(struct task_message) == 8, "message size");

extern const volatile struct osi_slots *volatile r_osi_funcs_p;
extern void *volatile g_rw_schd_queue;
extern const volatile struct task_anchor task_anchor
    __asm__(BTDM_TASK_ANCHOR_ASM);
extern const char task_assert_text[] __asm__(BTDM_TASK_ASSERT_TEXT_ASM);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

/*
 * The original leaves the give callback's result in a0 when entering the
 * yield slot. Tail-jump with that register intact, without assuming that
 * the yield callback has a one-argument C prototype.
 */
extern void dispatch_yield(int32_t, yield_slot_t)
    __asm__(".Lbtdm_post_isr_dispatch_yield");

__asm__(
    ".pushsection .text.r_btdm_task_post_from_isr_impl,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".type .Lbtdm_post_isr_dispatch_yield, @function\n"
    ".Lbtdm_post_isr_dispatch_yield:\n"
    "jr a1\n"
    ".size .Lbtdm_post_isr_dispatch_yield, .-.Lbtdm_post_isr_dispatch_yield\n"
    ".popsection\n"
);

__attribute__((section(".text.r_btdm_task_post_from_isr_impl")))
int32_t r_btdm_task_post_from_isr_impl(uint32_t task, uint32_t signal,
                                     uint32_t parameter, uint32_t may_yield)
{
    union {
        struct task_message message;
        int32_t woken;
    } slot;

    if (((UINT32_C(0x2f84) >> (task & UINT32_C(31))) & UINT32_C(1)) != 0) {
        send_from_isr_t send = r_osi_funcs_p->send;

        slot.message.task = (uint8_t)task;
        slot.message.signal = (uint8_t)signal;
        slot.message.reserved = 0;
        slot.message.parameter = parameter;

        if (send(g_rw_schd_queue, &slot.message, NULL) != 1)
            r_assert_param(task, signal, task_assert_text, 97);
    }

    const volatile struct osi_slots *osi = r_osi_funcs_p;
    slot.woken = 0;
    give_from_isr_t give = osi->give;
    int32_t give_result = give(task_anchor.semaphore, &slot.woken);

    if (may_yield != 0 && slot.woken != 0)
        dispatch_yield(give_result, r_osi_funcs_p->yield);

    return 0;
}
