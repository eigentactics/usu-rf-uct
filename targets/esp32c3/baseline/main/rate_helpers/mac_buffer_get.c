/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t txbuffer[20480];
extern uint32_t TXBUF_START;
extern uint32_t PSDU0_OFFSET;
extern uint32_t PSDU1_OFFSET;
extern uint32_t PSDU2_OFFSET;
extern uint32_t PSDU3_OFFSET;

extern uint8_t RX_ampdu_entry0_buf[1200];
extern uint8_t RX_ampdu_entrysd0_buf[400];
extern uint8_t RX_ampdu_buff0_buf[16384];
extern uint8_t RX_aplenbk[576];
extern uint8_t RX_aplkbk[1776];
extern uint8_t RX_bufflk[768];

extern uint32_t RX_ampdu_entry0_start;
extern uint32_t RX_ampdu_entrysd0_start;
extern uint32_t RX_ampdu_buff0_start;
extern uint32_t RX_aplenbk_start;
extern uint32_t RX_aplkbk_start;
extern uint32_t RX_bufflk_start;

uint32_t mac_buffer_get(void *arg0, void *arg1)
{
    (void)arg1;

    TXBUF_START = (uint32_t)(uintptr_t)txbuffer;
    PSDU0_OFFSET = (uint32_t)(uintptr_t)(txbuffer + 0x400);
    PSDU1_OFFSET = (uint32_t)(uintptr_t)(txbuffer + 0xc00);
    PSDU3_OFFSET = (uint32_t)(uintptr_t)(txbuffer + 0x1300);

    RX_ampdu_entry0_start = (uint32_t)(uintptr_t)RX_ampdu_entry0_buf;
    RX_ampdu_entrysd0_start = (uint32_t)(uintptr_t)RX_ampdu_entrysd0_buf;
    RX_ampdu_buff0_start = (uint32_t)(uintptr_t)RX_ampdu_buff0_buf;
    RX_aplenbk_start = (uint32_t)(uintptr_t)RX_aplenbk;
    RX_aplkbk_start = (uint32_t)(uintptr_t)RX_aplkbk;

    PSDU2_OFFSET = (uint32_t)(uintptr_t)(txbuffer + 0x1200);
    RX_bufflk_start = (uint32_t)(uintptr_t)RX_bufflk;

    /* The original leaves the first argument unchanged in a0. */
    return (uint32_t)(uintptr_t)arg0;
}
