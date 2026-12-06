/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct scan_node {
    struct scan_node *volatile next;
    unsigned char key[8];
};

struct scan_list {
    struct scan_node *volatile first;
    struct scan_node *last;
};

struct scan_state {
    unsigned char reserved[40];
    volatile uint32_t enabled;
    struct scan_list lists[2];
};

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(sizeof(struct scan_node) == 12, "Node size");
_Static_assert(offsetof(struct scan_node, key) == 4, "Node key offset");
_Static_assert(sizeof(struct scan_list) == 8, "List size");
_Static_assert(offsetof(struct scan_state, enabled) == 40, "Mask offset");
_Static_assert(offsetof(struct scan_state, lists) == 44, "First list offset");

/*
 * Bind these names to the original llm.o storage slot and helper. If either
 * symbol is local, export an alias from llm.o and set the corresponding
 * macro to that alias's assembler name. The anchor names the pointer slot,
 * not the state object it points to.
 */
#ifndef LLM_SCAN_ANCHOR_ASM
#define LLM_SCAN_ANCHOR_ASM "w59_llm_LANCHOR0"
#endif
#ifndef LLM_FLUSH_LIST_ASM
#define LLM_FLUSH_LIST_ASM "llm_util_flush_list"
#endif
extern struct scan_state *volatile llm_scan_anchor __asm__(LLM_SCAN_ANCHOR_ASM);
extern void llm_flush_list(struct scan_list *) __asm__(LLM_FLUSH_LIST_ASM);

extern void *r_ke_malloc(uint32_t, uint32_t);
extern void r_ke_free(void *);
extern void r_co_list_push_front(struct scan_list *, struct scan_node *);
extern void r_co_list_extract(struct scan_list *, struct scan_node *);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);

/* Use non-builtin C names so the library calls are retained. */
extern int scan_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t r_llm_update_duplicate_scan_exceptional_list(
    uint32_t operation, uint32_t selector, const void *key)
{
    struct scan_state *state;
    uint32_t status;

    switch (operation) {
    case 0:
    case 1:
        if (key == NULL) {
            status = 18;
            goto error;
        }
        state = llm_scan_anchor;
        if (selector > 6) {
            status = 18;
            goto error;
        }
        break;

    case 2:
        state = llm_scan_anchor;
        state->enabled &= ~selector;
        if (selector & UINT32_C(1))
            llm_flush_list(&state->lists[0]);
        if (selector & UINT32_C(2))
            llm_flush_list(&state->lists[1]);
        r_ble_log_internal_x1(UINT32_C(0x40c10169), selector);
        return 0;

    default:
        status = 12;
        goto error;
    }

    const uint32_t bit = UINT32_C(1) << selector;
    if (selector >= 2) {
        if (operation == 0)
            state->enabled |= bit;
        else
            state->enabled &= ~bit;
        return 0;
    }

    struct scan_list *list = &state->lists[selector];
    const uint32_t key_len = selector == 0 ? 6 : 4;
    struct scan_node *node = list->first;
    while (node != NULL) {
        if (scan_memcmp(node->key, key, key_len) == 0)
            break;
        node = node->next;
    }

    if (operation == 0) {
        if (node != NULL)
            return 0;

        node = r_ke_malloc(12, 0);
        if (node == NULL) {
            status = 7;
            goto error;
        }

        scan_memcpy(node->key, key, key_len);
        r_co_list_push_front(list, node);
        state->enabled |= bit;
        r_ble_log_internal_x2(UINT32_C(0x40c1016a), selector, key_len << 8);
        return 0;
    }

    uint32_t removed = 0;
    if (node != NULL) {
        r_co_list_extract(list, node);
        r_ke_free(node);
        removed = 1;
    }

    if (state->lists[0].first == NULL)
        state->enabled &= ~UINT32_C(1);
    if (state->lists[1].first == NULL)
        state->enabled &= ~UINT32_C(2);

    r_ble_log_internal_x2(UINT32_C(0x40c1016b), selector,
                          (key_len << 8) | removed);
    return 0;

error:
    r_ble_log_internal_x2(UINT32_C(0x80c1016c), selector,
                          (status << 8) | operation);
    return status;
}
