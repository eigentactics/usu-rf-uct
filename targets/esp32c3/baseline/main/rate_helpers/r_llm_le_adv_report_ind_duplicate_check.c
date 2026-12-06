/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;

extern void llm_util_flush_list(void *);
extern uint32_t llm_adv_is_in_duplicate_scan_duplicate_exceptional_list(
    const uint8_t *, uint8_t);
extern uint32_t llm_util_check_mesh_adv_report_list(const uint8_t *, uint32_t);

/* Forward both RV32 return registers from the hash to the lookup. */
extern uint64_t llm_hash_function_blob(const uint8_t *, uint32_t);
extern uint32_t llm_util_check_adv_report_list_by_hash(uint64_t);

/* Keep these as external calls, even for constant lengths. */
extern void *rom_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *rom_fill(void *, int, size_t) __asm__("memset");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void flush_and_clear(uint8_t *list, volatile uint8_t *flag)
{
    typedef uint32_t (*enter_fn)(void);
    typedef void (*leave_fn)(uint32_t);

    llm_util_flush_list(list);
    uint32_t token = ((enter_fn)r_osi_funcs_p[5])();
    void *volatile *osi = *(void **volatile *)&r_osi_funcs_p;
    *flag = 0;
    ((leave_fn)osi[6])(token);
}

uint32_t r_llm_le_adv_report_ind_duplicate_check(uint32_t report_addr,
                                                uint32_t address_addr)
{
    typedef uint8_t *(*get_filter_fn)(uint32_t, uint32_t);
    const uint8_t *env = p_llm_env;

    if (env[215] != 1 && (env[212] & 0x40u) == 0)
        return 1;

    uint8_t *filter =
        ((get_filter_fn)r_ip_funcs_p[585])(report_addr, address_addr);
    const uint8_t *report = (const uint8_t *)(uintptr_t)report_addr;
    const uint8_t *address = (const uint8_t *)(uintptr_t)address_addr;
    env = p_llm_env;
    uint8_t field21 = report[21];

    if ((env[212] & 1u) == 0)
        return 1;

    if (filter[36] != 0)
        flush_and_clear(filter, filter + 36);
    if (filter[37] != 0 && filter[8] != 0)
        flush_and_clear(filter + 16, filter + 37);

    uint32_t report_len = report[32];
    uint8_t field23 = report[23];
    _Alignas(uint32_t) uint8_t storage[8 + 237];
    uint8_t *key = storage + 8;
    uint8_t *payload = key + 6;

    key[0] = key[1] = key[2] = key[3] = 0;
    rom_fill(key + 4, 0, 233);

    uint32_t len = report_len > 229u ? 229u : report_len;
    rom_copy(key, address, 6);

    uint32_t data_addr = load_le32(report + 36);
    data_addr += report[40];
    rom_copy(payload, (const void *)(uintptr_t)data_addr, len);
    payload[len] = field21;
    payload[len + 1] = field23;

    uint32_t result = llm_adv_is_in_duplicate_scan_duplicate_exceptional_list(
        key, (uint8_t)(len + 8));
    if (result != 0)
        return result;

    if (filter[8] != 0 && (field21 & 0xefu) == 0 &&
        payload[1] == 0x2a && report_len > 11u) {
        result = llm_util_check_mesh_adv_report_list(payload, len);
    } else {
        const uint8_t *hash_data;
        uint32_t hash_len;
        uint8_t mode = filter[9];

        if (mode == 1) {
            hash_data = payload;
            hash_len = len + 2;
        } else if (mode == 2) {
            hash_data = key;
            hash_len = len + 8;
        } else {
            rom_copy(storage, address, 6);
            storage[6] = field21;
            storage[7] = field23;
            hash_data = storage;
            hash_len = 8;
        }

        result = llm_util_check_adv_report_list_by_hash(
            llm_hash_function_blob(hash_data, hash_len));
    }

    return (uint8_t)(result ^ 1u);
}
