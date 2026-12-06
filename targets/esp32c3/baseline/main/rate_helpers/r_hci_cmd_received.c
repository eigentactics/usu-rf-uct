/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_env[];
extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*fn1_t)(uint32_t);
typedef uint32_t (*fn3_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn4_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_fn_t)(uint32_t, const char *, uint32_t);
typedef uint32_t (*report_fn_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*unpack_fn_t)(uint32_t, uint32_t, uint16_t *, uint32_t, uint32_t);

static const char source_file[] = "hci_tl.c";

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint32_t reject_cmd(uint32_t descriptor, uint32_t opcode,
                           uint32_t status, uint32_t params)
{
    return ((fn4_t)r_ip_funcs_p[48 / 4])(descriptor, opcode, status, params);
}

static uint32_t unpack_params(const uint8_t *descriptor, uint32_t handler,
                              uint32_t output, uint32_t params,
                              uint16_t *output_len, uint32_t input_len)
{
    if (descriptor[2] & 0x40u) {
        return (uint8_t)((unpack_fn_t)(uintptr_t)handler)(
            output, params, output_len, (uint16_t)input_len, handler);
    }

    /* r_co_util_unpack(out, in, out_len, in_len, format): the format is the
       descriptor's word at +4, as retail passes it. */
    return ((unpack_fn_t)r_modules_funcs_p[24 / 4])(
        output, params, output_len, (uint16_t)input_len, handler);
}

uint32_t r_hci_cmd_received(uint32_t opcode, uint32_t param_len,
                            uint32_t params)
{
    uint32_t descriptor_addr =
        ((fn3_t)r_ip_funcs_p[144 / 4])(opcode, param_len, params);
    const uint8_t *descriptor = (const uint8_t *)(uintptr_t)descriptor_addr;
    uint32_t destination;

    if (hci_tl_env[21] & 0x80u)
        ((assert_fn_t)r_plf_funcs_p[8 / 4])(0, source_file, 1533);

    if (opcode != 0x0c35u)
        hci_tl_env[21] = (uint8_t)(hci_tl_env[21] - 1u);

    if (descriptor_addr == 0)
        return reject_cmd(0, opcode, 1, 0);

    if (hci_tl_env[21] & 0x80u)
        return reject_cmd(descriptor_addr, opcode, 7, 0);

    uint32_t route = descriptor[2] & 0x0fu;
    switch (route) {
    case 0:
    case 2:
        destination = 0;
        break;

    case 1:
    case 3: {
        const uint8_t *payload = (const uint8_t *)(uintptr_t)params;
        if (param_len > 1) {
            uint32_t handle = ((uint32_t)payload[1] << 8) | payload[0];
            uint32_t config_addr = ((fn1_t)r_plf_funcs_p[32 / 4])(route);
            const uint8_t *config = (const uint8_t *)(uintptr_t)config_addr;

            if (handle < config[0] && hci_env[24u + handle] != 0) {
                destination = (uint16_t)((handle << 8) | 1u);
                break;
            }
        }

        if (opcode == 0x0406u) {
            uint32_t handle_low = payload[0];
            reject_cmd(descriptor_addr, opcode, 0, params);
            return ((fn3_t)r_ip_funcs_p[1388 / 4])(
                handle_low, 0, payload[2]);
        }

        return reject_cmd(descriptor_addr, opcode, 2, params);
    }

    case 8:
        destination = 2;
        break;

    case 9:
        destination = 3;
        break;

    default:
        return ((report_fn_t)r_plf_funcs_p[12 / 4])(
            route, opcode, source_file, 1681);
    }

    uint16_t output_len = 0;
    uint32_t status = 0;

    if (param_len != 0) {
        uint32_t handler = read_le32(descriptor + 4);
        if (handler == 0) {
            status = 4;
        } else {
            status = unpack_params(descriptor, handler, 0, params,
                                   &output_len, param_len);
            if (status == 1)
                return reject_cmd(descriptor_addr, opcode, 18, 0);
        }
    }

    uint32_t message = ((fn4_t)r_modules_funcs_p[200 / 4])(
        0x1105u, destination, opcode, output_len);

    if (status != 0)
        ((report_fn_t)r_plf_funcs_p[12 / 4])(
            status, opcode, source_file, 1725);

    if (message == 0)
        return reject_cmd(descriptor_addr, opcode, 7, 0);

    if (output_len != 0) {
        uint32_t handler = read_le32(descriptor + 4);
        if (handler != 0)
            status = unpack_params(descriptor, handler, message, params,
                                   &output_len, param_len);
    }

    if (status != 0)
        ((report_fn_t)r_plf_funcs_p[12 / 4])(
            status, opcode, source_file, 1749);

    return ((fn1_t)r_modules_funcs_p[224 / 4])(message);
}
