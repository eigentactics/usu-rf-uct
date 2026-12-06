/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct osi_hooks {
    unsigned char reserved[20];
    void (*enter)(void);
    void (*leave)(void);
};

struct adv_tx_node {
    struct adv_tx_node *next;
    uint16_t offset;
};

struct co_list;

extern const struct osi_hooks *r_osi_funcs_p;
extern unsigned char *p_ble_util_buf_env;

extern struct adv_tx_node *r_co_list_pop_front(struct co_list *list);
extern void r_co_list_push_back(struct co_list *list, struct adv_tx_node *node);
extern int32_t r_emi_alloc_em_mapping_by_offset(uint32_t offset, int32_t length);
extern void r_ble_log_internal_x3(uint32_t event, struct adv_tx_node *node,
                                  int32_t length, uint32_t offset);

_Static_assert(offsetof(struct osi_hooks, enter) == 20, "OSI enter slot");
_Static_assert(offsetof(struct osi_hooks, leave) == 24, "OSI leave slot");
_Static_assert(offsetof(struct adv_tx_node, offset) == 4, "TX node offset");

uint16_t r_ble_util_buf_adv_tx_alloc(int32_t length)
{
    if (length > 1652)
        return 0;

    r_osi_funcs_p->enter();
    struct adv_tx_node *node =
        r_co_list_pop_front((struct co_list *)(p_ble_util_buf_env + 24));
    r_osi_funcs_p->leave();

    if (node == NULL)
        return 0;

    if (r_emi_alloc_em_mapping_by_offset(node->offset, length) != 0) {
        r_osi_funcs_p->enter();
        r_co_list_push_back((struct co_list *)(p_ble_util_buf_env + 24), node);
        r_osi_funcs_p->leave();
        return 0;
    }

    r_ble_log_internal_x3(UINT32_C(0x20c0006d), node, length, node->offset);
    return node->offset;
}
