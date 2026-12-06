/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the three format strings by relocation, but
 * does not include their bytes. The link must make the original strings
 * available under these names (or map these declarations to exported
 * aliases). Object-local labels cannot be resolved across translation units.
 */
static const char clear_error_fmt[] = "Invalid SSRC 0x%04x";

extern unsigned char *volatile solic_rx_rpl;
extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);

/* Model the error tail call's outgoing a0 at the RV32 ABI boundary. */
extern uintptr_t log_error_a0(const char *, ...)
    __asm__("bt_mesh_lib_log_error");

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint16_t load_u16(const unsigned char *p)
{
    return *(const volatile alias_u16 *)p;
}

/*
 * Return the outgoing a0 word. If the source-level API is void, callers
 * ignore this word.
 */
uintptr_t bt_mesh_proxy_server_solic_rpl_clear(uint16_t src)
{
    bt_mesh_lib_log_debug("ProxyServerSolicRPLClear, Addr 0x%04x", (int)src);

    if (src == 0 || src >= 0x8000u)
        return log_error_a0(clear_error_fmt, (int)src);

    for (unsigned int i = 0; ; ++i) {
        const unsigned char *config = bt_mesh_ext_config_get();

        if (i >= load_u16(config + 16))
            return (uintptr_t)config;

        unsigned int offset = i * 8u;

        if (load_u16(solic_rx_rpl + offset) == src) {
            bt_mesh_lib_log_info("Clear Solic RPL 0x%04x", (int)src);

            /* Reload the table pointer after the logging call. */
            volatile unsigned char *entry = solic_rx_rpl + offset;
            for (unsigned int j = 0; j < 8u; ++j)
                entry[j] = 0;
        }
    }
}
