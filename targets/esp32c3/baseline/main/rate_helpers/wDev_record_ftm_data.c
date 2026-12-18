/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 the call below compiles to a sibling call with the caller's a1 (frame) still in
 * place, so the callee, (rx_info, frame), gets both. Xtensa's windowed ABI has no sibling call, so the Xtensa
 * build passes the frame explicitly (S3 port-glue audit D9). */
extern void wDev_record_ftm_data_local(void *rx_info, void *frame);

void wDev_record_ftm_data(void *context, void *frame)
{
    const unsigned char *bytes = frame;

    if ((bytes[0] & 0xf0u) == 0xd0u && (bytes[4] & 1u) == 0)
        wDev_record_ftm_data_local(context, frame);
}
#else
/* Retail tail-calls the local function with a0-a1 untouched, and it reads a1 (the frame) (argfix batch, 2026-12-17). */
extern void wDev_record_ftm_data_local(void *rx_info, void *frame);

void wDev_record_ftm_data(void *context, void *frame)
{
    const unsigned char *bytes = frame;

    /* On little-endian RV32, the halfword mask selects bits in byte 0. */
    if ((bytes[0] & 0xf0u) == 0xd0u && (bytes[4] & 1u) == 0)
        wDev_record_ftm_data_local(context, frame);
}
#endif
