/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

extern uintptr_t r_ble_ll_qa_config_get(void *event);
extern void r_llm_update_duplicate_scan_count(uintptr_t qa_config);
extern void r_assert_err(const char *condition, const char *file, int line);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void lld_scan_sched_optimize(void *event, int32_t limit);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);
extern uintptr_t r_lld_scan_evt_start_cbk(void *event);
extern volatile unsigned char g_scan_forever;

/*
 * Bind this symbol to the NUL-terminated string referenced by .LC0 in
 * lld_scan.o. The supplied disassembly does not include the string bytes.
 */
extern const char lld_scan_evt_start_cbk_eco_assert_file[] __asm__("w59_lld_scan_LC0");

uintptr_t r_lld_scan_evt_start_cbk_eco(void *event)
{
    const uintptr_t evt = (uintptr_t)event;
    const uintptr_t qa = r_ble_ll_qa_config_get(event);

    if (evt != 0) {
        uint16_t count16 = *(volatile const scan_u16 *)(evt + 50u);
        uint32_t count32 = *(volatile const scan_u32 *)(evt + 36u);

        if (count32 == count16)
            r_llm_update_duplicate_scan_count(qa);

        uint16_t config = *(volatile const scan_u16 *)(qa + 24u);
        if (config != 0) {
            uint32_t index = *(volatile const unsigned char *)(evt + 56u);

            if ((config & 0xc0u) != 0)
                r_assert_err(0, lld_scan_evt_start_cbk_eco_assert_file, 975);

            uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
            uintptr_t offset = 90u * index + 22u;
            uint16_t old = *(volatile const scan_u16 *)(base + offset);

            base = r_emi_get_mem_addr_by_offset(1024u);
            *(volatile scan_u16 *)(base + offset) =
                (uint16_t)((old & 0xffc0u) | (config & 0xffu));
        }

        lld_scan_sched_optimize(event, -1);
    }

    unsigned char forever = g_scan_forever;
    uint32_t index = *(volatile const unsigned char *)(evt + 56u);

    if (forever != 0 &&
        *(volatile const unsigned char *)(evt + 60u) != 2u) {
        uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
        uint16_t state =
            *(volatile const scan_u16 *)(base + 90u * index + 32u);

        if (state != 1u) {
            index = *(volatile const unsigned char *)(evt + 56u);
            base = r_emi_get_mem_addr_by_offset(1024u);
            *(volatile scan_u16 *)(base + 90u * index + 32u) = 0;
            *(volatile scan_u32 *)(evt + 36u) = UINT32_MAX;
        }
    }

    uint32_t arg1 = *(volatile const scan_u32 *)(evt + 4u);
    index = *(volatile const unsigned char *)(evt + 56u);
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    uint32_t timing = *(volatile const scan_u32 *)(evt + 8u);
    uint32_t arg3 = *(volatile const unsigned char *)(evt + 56u);
    uint16_t control = *(volatile const scan_u16 *)(base + 90u * index);

    r_ble_log_internal_x3(0x40410138u, arg1,
                          (timing << 16) | (control & 0x1fu), arg3);
    return r_lld_scan_evt_start_cbk(event);
}
