/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * Bind this reference to the original .LC1 format string from sar_cli.c.o.
 * The disassembly does not provide its bytes. If .LC1 is object-local,
 * expose it under a linkable alias and override SAR_STATUS_LOG_FORMAT_ASM.
 */
#ifndef SAR_STATUS_LOG_FORMAT_ASM
#define SAR_STATUS_LOG_FORMAT_ASM ".LC1"
#endif

extern const char sar_status_log_format[] __asm__(SAR_STATUS_LOG_FORMAT_ASM);

/* These declarations model the RV32 argument and return registers. */
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uintptr_t sar_client_recv(void *model, void *ctx, void *status,
                                 unsigned int len);

uintptr_t sar_transmitter_status(void *model, void *ctx, void *buf)
{
    uint16_t len;
    uint32_t status = 0;
    unsigned char *bytes = (unsigned char *)&status;

    memcpy(&len, (const unsigned char *)buf + 4, sizeof len);
    if (len != 4)
        return bt_mesh_lib_log_error("Invalid SAR Transmitter Status (len %d)", (int)len);

    bytes[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    bytes[1] = bt_mesh_ext_buf_simple_pull_u8(buf);
    bytes[2] = bt_mesh_ext_buf_simple_pull_u8(buf);
    bytes[3] = (unsigned char)(bt_mesh_ext_buf_simple_pull_u8(buf) & 0x0fU);

    return sar_client_recv(model, ctx, &status, len);
}
