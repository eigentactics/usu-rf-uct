/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint8_t *activity_table_ptr_t __attribute__((__may_alias__));
typedef uint16_t activity_halfword_t __attribute__((__may_alias__));

extern uint8_t *volatile p_llm_env;

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t value1,
                                  uint32_t value2);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint32_t status);
extern uint32_t r_llm_adv_hdl_to_id(uint32_t handle, uint32_t flags);
extern uint32_t r_llm_activity_free_get(uint8_t *id);
extern void r_llm_adv_set_dft_params(uint32_t id);
extern uint32_t r_ble_util_buf_adv_tx_alloc(uint32_t length);
extern void r_ble_util_buf_adv_tx_free(uint32_t offset);
extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_adv_scan_rsp_data_update_hack(uint32_t id, uint32_t length,
                                               uint32_t offset);
extern void *scan_rsp_memcpy(void *dst, const void *src, size_t length)
    __asm__("memcpy");

static inline volatile uint8_t *scan_rsp_activity(uint8_t *env, uint8_t id)
{
    uint8_t *table = *(volatile activity_table_ptr_t *)(env + 8);
    return table + (size_t)id * 68u;
}

int hci_le_set_scan_rsp_data_cmd_handler(const uint8_t *param, uint16_t opcode)
{
    uint32_t status;
    uint32_t mapped_id;
    uint32_t new_offset = 0;
    uint8_t id;
    uint8_t current_id;
    uint8_t length;
    uint8_t state;
    uint16_t old_offset;
    uint8_t *env = p_llm_env;
    volatile uint8_t *activity;
    const volatile uint8_t *command_length = param;

    if (((volatile uint8_t *)env)[215] == 2u) {
        r_ble_log_internal_x1(UINT32_C(0x802e017f), 530u);
        status = 12u;
        goto complete;
    }

    ((volatile uint8_t *)env)[215] = 1u;
    length = *command_length;
    if (length > 31u) {
        r_ble_log_internal_x2(UINT32_C(0x802e0180), length, 18u);
        status = 18u;
        goto complete;
    }

    mapped_id = r_llm_adv_hdl_to_id(255u, 0u);
    id = (uint8_t)mapped_id;
    if (mapped_id == 255u) {
        status = r_llm_activity_free_get(&id);
        current_id = id;
        if (status != 0u) {
            r_ble_log_internal_x1(UINT32_C(0x802e0181),
                                  ((uint32_t)current_id << 8) | status);
            goto complete;
        }
        r_llm_adv_set_dft_params(current_id);
    }

    current_id = id;
    env = p_llm_env;
    length = *command_length;
    activity = scan_rsp_activity(env, current_id);
    old_offset = *(volatile activity_halfword_t *)(activity + 50);

    if (length != 0u) {
        void *dst;

        new_offset = r_ble_util_buf_adv_tx_alloc(length);
        length = *command_length;
        if (new_offset == 0u) {
            r_ble_log_internal_x1(UINT32_C(0x802e0182),
                                  ((uint32_t)length << 8) | 7u);
            status = 7u;
            goto complete;
        }

        dst = r_emi_get_mem_addr_by_offset(new_offset);
        scan_rsp_memcpy(dst, param + 1, length);
    }

    current_id = id;
    env = p_llm_env;
    activity = scan_rsp_activity(env, current_id);
    *(volatile activity_halfword_t *)(activity + 50) = (uint16_t)new_offset;
    length = *command_length;
    state = activity[64];
    *(volatile activity_halfword_t *)(activity + 52) = length;

    if (state == 2u)
        r_lld_adv_scan_rsp_data_update_hack(current_id, length, new_offset);
    else if (old_offset != 0u)
        r_ble_util_buf_adv_tx_free(old_offset);

    status = 0u;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
