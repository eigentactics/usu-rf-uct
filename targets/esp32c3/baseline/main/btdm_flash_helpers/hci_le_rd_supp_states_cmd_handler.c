/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern void r_hci_send_2_host(void *param);

/* The retail relocation target .LANCHOR0 is llm_hci.o's own
   llm_local_le_states (8 bytes, ff ff ff ff ff 03 00 00). The global name
   is also assigned by esp32c3.rom.ld (0x3ff1ef14) and the firmware link
   binds it there, so bind the member's copy through the rewrite's export. */
extern const uint8_t llm_local_le_states[8] __asm__("w59_llm_hci_LANCHOR0");

/* Use a separate C identifier so GCC retains the external memcpy call. */
extern void *copy_supported_states(void *dst, const void *src, size_t n)
    __asm__("memcpy");

int hci_le_rd_supp_states_cmd_handler(void)
{
    uint8_t *param = r_ke_msg_alloc(0x1101, 0, 0x201c, 9);

    copy_supported_states(param + 1, llm_local_le_states, 8);
    param[0] = 0;
    r_hci_send_2_host(param);
    return 0;
}
