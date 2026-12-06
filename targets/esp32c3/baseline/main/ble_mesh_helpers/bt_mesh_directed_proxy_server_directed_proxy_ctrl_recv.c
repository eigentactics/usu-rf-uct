/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing identifies the six log formats by relocation, but does not
 * include their bytes. Define DP_CTRL_LC14 through DP_CTRL_LC19 to the
 * original string literals when exact log output is required. The defaults
 * preserve the logger selected and the arguments supplied by the listing.
 */
#ifndef DP_CTRL_LC14
#define DP_CTRL_LC14 "Invalid directed proxy control value: %u"
#endif
#ifndef DP_CTRL_LC15
#define DP_CTRL_LC15 "Ignoring directed proxy control for proxy type %u"
#endif
#ifndef DP_CTRL_LC16
#define DP_CTRL_LC16 "Invalid directed proxy control length for value %u"
#endif
#ifndef DP_CTRL_LC17
#define DP_CTRL_LC17 "Invalid unicast address range size: %u"
#endif
#ifndef DP_CTRL_LC18
#define DP_CTRL_LC18 "Invalid unicast address range: %s"
#endif
#ifndef DP_CTRL_LC19
#define DP_CTRL_LC19 "Failed to update directed proxy dependent node"
#endif

/* Use XLEN-wide values where only the RV32 register interface is known. */
typedef uint32_t rv_word;

struct proxy_buf {
    uint8_t *data;
    uint16_t len;
};

struct proxy_ext_funcs {
    uint8_t reserved_000[180];
    rv_word (*get_proxy_type)(rv_word client);             /* 180 */
    rv_word (*get_client_flag)(rv_word client);            /* 184 */
    rv_word (*get_status_target)(rv_word client);          /* 188 */
    rv_word (*set_client_mode)(rv_word client, rv_word);   /* 192 */
    uint8_t reserved_196[180];
    rv_word (*get_sub_state)(void *sub);                   /* 376 */
    uint8_t reserved_380[20];
    rv_word (*get_sub_flag)(void *sub);                    /* 400 */
    void (*set_sub_control)(void *sub, rv_word);           /* 404 */
    uint8_t reserved_408[4];
    rv_word (*get_range_len_present)(void *sub);           /* 412 */
    void (*set_range_len_present)(void *sub, rv_word);     /* 416 */
    uint8_t reserved_420[4];
    void (*set_range_start)(void *sub, rv_word);           /* 424 */
    uint8_t reserved_428[4];
    void (*set_range_length)(void *sub, rv_word);          /* 432 */
};

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct proxy_buf, len) == 4, "Wrong buffer layout");
_Static_assert(offsetof(struct proxy_ext_funcs, get_proxy_type) == 180,
               "Wrong callback table layout");
_Static_assert(offsetof(struct proxy_ext_funcs, set_range_length) == 432,
               "Wrong callback table layout");

extern rv_word bt_mesh_ext_buf_simple_pull_u8(struct proxy_buf *buf);
extern const struct proxy_ext_funcs *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_net_rx_get_sub(void *rx);
extern rv_word bt_mesh_ext_net_get_sub_count(void);
extern void *bt_mesh_ext_net_get_sub(uint8_t index);
extern rv_word bt_mesh_ext_sub_get_net_idx(void *sub);

extern rv_word bt_mesh_raw_uar_size_be(const uint8_t *data);
extern rv_word bt_mesh_raw_uar_valid_be(const uint8_t *data);
extern rv_word bt_mesh_raw_uar_len_present_be(const uint8_t *data);
extern rv_word bt_mesh_raw_uar_range_start_be(const uint8_t *data);
extern rv_word bt_mesh_raw_uar_range_length(const uint8_t *data);
extern const char *bt_hex(const void *data, size_t len);

extern rv_word bt_mesh_lib_log_warn(const char *format, ...);
extern rv_word bt_mesh_lib_log_info(const char *format, ...);
extern rv_word bt_mesh_lib_log_error(const char *format, ...);

extern void bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
    rv_word target, void *sub);
extern rv_word bt_mesh_directed_proxy_server_update_dep_node(
    void *sub, rv_word client, rv_word action);

/* Preserve the value in a0, including on the original tail-call paths. */
rv_word bt_mesh_directed_proxy_server_directed_proxy_ctrl_recv(
    rv_word client, void *rx, struct proxy_buf *buf)
{
    const rv_word control = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (control > 1u)
        return bt_mesh_lib_log_warn("Prohibit value of use_directed: 0x%02x", control);

    const rv_word proxy_type = bt_mesh_ext_funcs_get()->get_proxy_type(client);
    const rv_word client_flag = bt_mesh_ext_funcs_get()->get_client_flag(client);
    const rv_word status_target =
        bt_mesh_ext_funcs_get()->get_status_target(client);

    if (((proxy_type - 4u) & 0xfbu) == 0)
        return bt_mesh_lib_log_info("Ignore Directed Proxy Control, proxy client type 0x%02x", proxy_type);

    const uint16_t len = buf->len;
    if (control == 0u) {
        if (len != 0)
            return bt_mesh_lib_log_error("Invalid Directed Proxy Control, use_directed 0x%02x, len %d", control, (rv_word)len);
    } else {
        if (len <= 1u)
            return bt_mesh_lib_log_error("Invalid Directed Proxy Control, use_directed 0x%02x, len %d", control, (rv_word)len);

        const rv_word expected = bt_mesh_raw_uar_size_be(buf->data);
        const uint16_t actual = buf->len;
        if (expected != actual)
            return bt_mesh_lib_log_error("Invalid Proxy Client Unicast Addr Range (len %d)", (unsigned int)actual);

        if (bt_mesh_raw_uar_valid_be(buf->data) == 0) {
            return bt_mesh_lib_log_warn("Invalid Proxy Client UAR:%s", bt_hex(buf->data, buf->len));
        }
    }

    void *sub = bt_mesh_ext_net_rx_get_sub(rx);
    if ((uint8_t)(proxy_type - 1u) <= 1u) {
        if (proxy_type == 2u &&
            bt_mesh_ext_funcs_get()->get_sub_flag(sub) == 1u &&
            bt_mesh_ext_funcs_get()->get_sub_state(sub) == 1u &&
            control == 0u) {
            if (bt_mesh_directed_proxy_server_update_dep_node(sub, client, 0u))
                (void)bt_mesh_lib_log_error("Disable use_directed, failed to update dependent node");
            bt_mesh_ext_funcs_get()->set_sub_control(sub, 0u);
        } else {
            bt_mesh_ext_funcs_get()->set_sub_control(sub, control);
            if (control == 1u &&
                bt_mesh_ext_funcs_get()->get_sub_state(sub) == 1u) {
                void (*set_field)(void *, rv_word);
                rv_word value;

                set_field = bt_mesh_ext_funcs_get()->set_range_len_present;
                value = bt_mesh_raw_uar_len_present_be(buf->data);
                set_field(sub, value);

                set_field = bt_mesh_ext_funcs_get()->set_range_start;
                value = bt_mesh_raw_uar_range_start_be(buf->data);
                set_field(sub, value);

                if (bt_mesh_ext_funcs_get()->get_range_len_present(sub) != 0) {
                    set_field = bt_mesh_ext_funcs_get()->set_range_length;
                    value = bt_mesh_raw_uar_range_length(buf->data);
                    set_field(sub, value);
                }
            }
        }
        bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
            status_target, sub);
    }

    if (client_flag != 0)
        return bt_mesh_ext_funcs_get()->set_client_mode(client, 8u);

    bt_mesh_ext_funcs_get()->set_client_mode(client, 2u);

    rv_word index = 0;
    rv_word count = bt_mesh_ext_net_get_sub_count();
    while (index < count) {
        void *other = bt_mesh_ext_net_get_sub((uint8_t)index);
        if (other != sub && bt_mesh_ext_sub_get_net_idx(other) != 0xffffu)
            bt_mesh_ext_funcs_get()->set_sub_control(other, 0u);

        count = bt_mesh_ext_net_get_sub_count();
        ++index;
    }

    return (uint8_t)index;
}
