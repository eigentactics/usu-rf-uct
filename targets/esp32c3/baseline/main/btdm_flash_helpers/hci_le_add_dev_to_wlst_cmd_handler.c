/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *p_llm_env;

extern uint32_t r_llm_is_wl_accessible(void);
extern void r_ble_log_internal_x1(uint32_t descriptor, uint32_t argument);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);
extern void lld_peer_rpa_to_id(uint8_t *address, uint8_t *address_type);
extern uint32_t r_llm_dev_list_search(const uint8_t *address, uint32_t address_type);
extern uint32_t r_llm_dev_list_empty_entry(void);
extern uint32_t r_llm_is_dev_connected(const uint8_t *address, uint32_t address_type);
extern void r_lld_white_list_add(uint32_t index, const uint8_t *address,
                                 uint32_t address_type);

/* Keep both copies as calls to the external memcpy symbol. */
extern void *external_memcpy(void *dst, const void *src, size_t count)
    __asm__("memcpy");

int hci_le_add_dev_to_wlst_cmd_handler(const uint8_t *params, uint32_t opcode)
{
    _Alignas(8) uint8_t scratch[14];
    uint8_t *const address_type = scratch + 7;
    uint8_t *const address = scratch + 8;
    uint32_t status = 0x0c;
    uint32_t index;
    uint8_t *entry;
    uint8_t flags;

    if (r_llm_is_wl_accessible() == 0)
        goto complete;

    const uint8_t type = params[0];
    if ((uint8_t)(type - 2) <= 252u) {
        r_ble_log_internal_x1(0x802e01cau, ((uint32_t)type << 8) | 0x12u);
        status = 0x12;
        goto complete;
    }

    *address_type = type;
    external_memcpy(address, params + 1, 6);
    lld_peer_rpa_to_id(address, address_type);
    index = r_llm_dev_list_search(address, *address_type);

    status = 0;
    if (index <= 11u) {
        if ((p_llm_env[index * 10u + 45u] & 2u) != 0) {
            r_ble_log_internal_x1(0x602e01cbu, index);
            goto complete;
        }
    } else {
        index = r_llm_dev_list_empty_entry();
        if (index == 12u) {
            r_ble_log_internal_x1(0x802e01ccu, 0x0c07u);
            status = 7;
            goto complete;
        }
    }

    entry = p_llm_env + index * 10u;
    external_memcpy(entry + 36, address, 6);
    flags = ((volatile uint8_t *)entry)[45];
    ((volatile uint8_t *)entry)[44] = *address_type;
    ((volatile uint8_t *)entry)[45] = (uint8_t)(flags | 3u);

    if (r_llm_is_dev_connected(address, *address_type) == 0)
        r_lld_white_list_add(index, address, *address_type);

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
