/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char *volatile p_llm_env;

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);
extern uint32_t r_llm_adv_hdl_to_id(uint32_t handle, uint32_t mode);
extern uint32_t r_llm_activity_free_get(uint8_t *id);
extern void r_llm_adv_set_dft_params(uint32_t id);
extern uint32_t r_ble_util_buf_adv_tx_alloc(uint32_t length);
extern void r_ble_util_buf_adv_tx_free(uint32_t offset);
extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_adv_adv_data_update_hack(uint32_t id, uint32_t length,
                                          uint32_t offset);

/* Name the external symbol without exposing this call to memcpy builtins. */
extern void *copy_adv_data(void *dst, const void *src, size_t length)
    __asm__("memcpy");

typedef unsigned char *activity_base_t __attribute__((__may_alias__));
typedef uint16_t activity_halfword_t __attribute__((__may_alias__));

int hci_le_set_adv_data_cmd_handler(const void *param, uint32_t opcode)
{
    const unsigned char *cmd = param;
    const volatile unsigned char *cmd_length = cmd;
    unsigned char *env = p_llm_env;
    volatile unsigned char *adv_mode = env + 215;
    unsigned char *activity;
    uint32_t status;
    uint32_t length;
    uint32_t id;
    uint8_t activity_id;
    uint16_t old_offset;
    uint32_t new_offset = 0;
    uint8_t state;

    if (*adv_mode == 2) {
        r_ble_log_internal_x1(0x802e017bu, 530);
        status = 12;
        goto complete;
    }

    *adv_mode = 1;
    length = *cmd_length;
    if (length > 31) {
        r_ble_log_internal_x1(0x802e017cu, (length << 8) | 18u);
        status = 18;
        goto complete;
    }

    id = r_llm_adv_hdl_to_id(255, 0);
    activity_id = (uint8_t)id;
    if (id == 255) {
        status = r_llm_activity_free_get(&activity_id);
        id = activity_id;
        if (status != 0) {
            r_ble_log_internal_x1(0x802e017du, (id << 8) | status);
            goto complete;
        }
        r_llm_adv_set_dft_params(id);
    }

    id = activity_id;
    env = p_llm_env;
    length = *cmd_length;
    activity = *(volatile activity_base_t *)(env + 8) + 68u * id;
    old_offset = *(volatile activity_halfword_t *)(activity + 40);

    if (length != 0) {
        new_offset = r_ble_util_buf_adv_tx_alloc(length);
        length = *cmd_length;
        if (new_offset == 0) {
            r_ble_log_internal_x1(0x802e017eu, (length << 8) | 7u);
            status = 7;
            goto complete;
        }

        void *dst = r_emi_get_mem_addr_by_offset(new_offset);
        copy_adv_data(dst, cmd + 1, length);
    }

    id = activity_id;
    env = p_llm_env;
    activity = *(volatile activity_base_t *)(env + 8) + 68u * id;
    *(volatile activity_halfword_t *)(activity + 40) = (uint16_t)new_offset;
    length = *cmd_length;
    state = *(volatile unsigned char *)(activity + 64);
    *(volatile activity_halfword_t *)(activity + 42) = (uint16_t)length;

    if (state == 2)
        r_lld_adv_adv_data_update_hack(id, length, new_offset);
    else if (old_offset != 0)
        r_ble_util_buf_adv_tx_free(old_offset);

    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
