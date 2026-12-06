/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the three format strings but does not include
 * their contents. The link must expose the original strings under these
 * names (or map these references to them). ELF-local labels in the archive
 * are not directly resolvable from a separate translation unit.
 */

extern unsigned char *prb_srv;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_private_beacon_enable(void);
extern void bt_mesh_private_beacon_disable(void);
extern void bt_mesh_timer_cancel(uintptr_t timer);
extern void bt_mesh_timer_submit(uintptr_t timer, uint32_t delay);
extern void bt_mesh_private_beacon_timer_reset(void);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

/* These tail-call targets supply the outgoing RV32 a0 value. */
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int send_private_beacon_status(void *model, void *ctx);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uintptr_t alias_word __attribute__((__may_alias__));

static inline uint16_t buffer_length(const void *buf)
{
    return *(const alias_u16 *)((const unsigned char *)buf + 4);
}

static inline uintptr_t server_timer(const unsigned char *srv)
{
    return *(const alias_word *)(srv + 8);
}

static inline unsigned char *load_server(void)
{
    return *(unsigned char *volatile *)&prb_srv;
}

int private_beacon_set(void *model, void *ctx, void *buf)
{
    uint16_t len = buffer_length(buf);
    if (len != 1 && len != 2)
        return bt_mesh_lib_log_error("Invalid private beacon set len %d", (int)len);

    uint8_t state = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (state > 1)
        return bt_mesh_lib_log_error("Invalid private_beacon 0x%02x", (int)state);

    unsigned char *srv = load_server();
    if (srv[4] != state) {
        srv[4] = state;
        if (state != 0)
            bt_mesh_private_beacon_enable();
        else
            bt_mesh_private_beacon_disable();
        srv = load_server();
    }

    if (buffer_length(buf) == 1) {
        uint8_t interval = bt_mesh_ext_buf_simple_pull_u8(buf);
        srv[5] = interval;
        srv = load_server();
    }

    if (srv[4] == 1 && srv[5] != 0) {
        bt_mesh_lib_log_info("Update random field of MPB every %ds", (int)srv[5] * 10);
        srv = load_server();
        bt_mesh_timer_submit(server_timer(srv), (uint32_t)srv[5] * 10000u);
        bt_mesh_private_beacon_timer_reset();
    } else {
        bt_mesh_timer_cancel(server_timer(srv));
    }

    return send_private_beacon_status(model, ctx);
}
