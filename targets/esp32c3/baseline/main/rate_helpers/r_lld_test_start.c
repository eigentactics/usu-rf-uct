/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t lld_test_env[];
extern uint8_t rwip_priority[];
extern uint8_t rwip_rf[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

typedef void *(*alloc_fn)(uint32_t, uint32_t);
typedef uint32_t (*get_time_fn)(void);
typedef uint32_t (*alloc_tx_fn)(uint32_t);
typedef void (*cleanup_arg_fn)(uint32_t);
typedef uint32_t (*channel_fn)(uint32_t);
typedef void (*tx_power_fn)(uint32_t, uint32_t);
typedef uint32_t (*schedule_fn)(void *);
typedef void (*get_antenna_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*rf_control_fn)(uint32_t);
typedef void *(*em_map_fn)(uint32_t);

enum {
    TEST_CS = 0x400,
    TEST_TX_DESC = 0x1400
};

static uint32_t read32(const void *base, size_t offset)
{
    return *(const volatile word_t *)((const uint8_t *)base + offset);
}

static void write32(void *base, size_t offset, uint32_t value)
{
    *(volatile word_t *)((uint8_t *)base + offset) = value;
}

static uint16_t read16(const void *base, size_t offset)
{
    return *(const volatile halfword_t *)((const uint8_t *)base + offset);
}

static void write16(void *base, size_t offset, uint16_t value)
{
    *(volatile halfword_t *)((uint8_t *)base + offset) = value;
}

static void write8(void *base, size_t offset, uint8_t value)
{
    ((volatile uint8_t *)base)[offset] = value;
}

static void update_reg(uintptr_t address, uint32_t mask, uint32_t bits)
{
    volatile word_t *reg = (volatile word_t *)address;
    uint32_t old = *reg;
    *reg = (old & ~mask) | bits;
}

static em_map_fn em_mapper(void)
{
    return (em_map_fn)r_plf_funcs_p[188 / 4];
}

static void *em_map(uint32_t offset)
{
    return em_mapper()(offset);
}

static uint16_t cs_read(size_t offset)
{
    return read16(em_map(TEST_CS), offset);
}

static void cs_write(size_t offset, uint16_t value)
{
    write16(em_map(TEST_CS), offset, value);
}

static void test_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_test.c", line);
}

/* Keep the library calls even when the size is constant or zero. */
static void lib_fill(void *dst, int byte, size_t len)
{
    void *(*volatile fn)(void *, int, size_t) = memset;
    (void)fn(dst, byte, len);
}

static void lib_copy(void *dst, const void *src, size_t len)
{
    void *(*volatile fn)(void *, const void *, size_t) = memcpy;
    (void)fn(dst, src, len);
}

static void clear_rx_counters(void)
{
    cs_write(74, 0);
    cs_write(76, 0);
    cs_write(78, 0);
}

static void set_antenna0(const uint8_t *antenna)
{
    uint32_t bits = (uint32_t)*antenna << 7;
    if ((bits & ~UINT32_C(0x80)) != 0)
        test_assert(130);
    uint16_t old = cs_read(0);
    cs_write(0, (uint16_t)((old & ~UINT32_C(0x80)) | bits));
}

static uint32_t antenna1_bits(const uint8_t *antenna)
{
    uint32_t bits = (uint32_t)*antenna << 6;
    if ((bits & ~UINT32_C(0x40)) != 0)
        test_assert(142);
    return bits;
}

uint32_t r_lld_test_start(void *arg)
{
    const volatile uint8_t *params = arg;
    const uintptr_t radio_ctrl = UINT32_C(0x60031000);
    const uintptr_t test_ctrl = UINT32_C(0x600310d0);
    _Alignas(16) uint8_t scratch[272];
    uint8_t *payload = scratch + 16;

    if (read32(lld_test_env, 0) != 0)
        return 12;

    void *env = ((alloc_fn)r_modules_funcs_p[288 / 4])(44, 0);
    write32(lld_test_env, 0, (uint32_t)(uintptr_t)env);
    if (env == NULL) {
        test_assert(799);
        return 12;
    }

    uint32_t start_time = ((get_time_fn)r_ip_funcs_p[612 / 4])();
    lib_fill(env, 0, 44);

    void **ip = r_ip_funcs_p;
    write32(env, 32, (uint32_t)(uintptr_t)ip[504 / 4]);
    write32(env, 24, (uint32_t)(uintptr_t)ip[508 / 4]);

    uint8_t priority = rwip_priority[12];
    uint8_t priority_flags = rwip_priority[13];
    write8(env, 22, priority);
    write32(env, 16, 2500);
    write16(env, 20, (uint16_t)(0x6000 | (priority_flags & 15)));

    uint8_t type = params[0];
    write8(env, 38, type);
    write8(env, 39, params[1]);

    if (type == 0) {
        update_reg(radio_ctrl, 0x4000, 0x4000);
        update_reg(test_ctrl, 0x08000000, 0x08000000);
        clear_rx_counters();

        uint8_t *antenna = payload - 1;
        antenna[0] = 0;
        antenna[1] = 0;
        ((get_antenna_fn)r_modules_funcs_p[480 / 4])
            (29, 0, antenna, antenna + 1);

        cs_write(0, 29);
        set_antenna0(antenna);
        uint32_t bits = antenna1_bits(antenna + 1);

        uint16_t old = cs_read(0);
        void *cs = em_map(TEST_CS);
        em_map_fn map = em_mapper();
        write16(cs, 0, (uint16_t)((old & ~UINT32_C(0x40)) | bits));
        write16(map(TEST_CS), 26, 0x8026);

        cs_write(40, 255);
        cs = em_map(TEST_CS);
        rf_control_fn rf_control = (rf_control_fn)(uintptr_t)read32(rwip_rf, 4);
        write16(cs, 42, 0);
        rf_control(0);
    } else if (type == 1) {
        write8(env, 40, params[2]);
        write8(env, 41, params[3]);

        uint32_t tx_buffer = ((alloc_tx_fn)ip[196 / 4])(255);
        if (tx_buffer == 0) {
            /* r_ip_funcs_p[125] = r_lld_test_cleanup(arg): retail passes a0 = the
               allocation result, 0 here. */
            ((cleanup_arg_fn)r_ip_funcs_p[500 / 4])(tx_buffer);
            return 7;
        }

        write16(env, 36, (uint16_t)tx_buffer);
        write16(em_map(TEST_TX_DESC), 4, (uint16_t)tx_buffer);
        update_reg(radio_ctrl, 0x4000, 0x4000);
        update_reg(test_ctrl, 0x0800, 0x0800);

        cs_write(68, 0);
        cs_write(70, 0);
        cs_write(72, 0);

        uint8_t pattern = params[3];
        if (pattern == 0 || pattern == 3) {
            update_reg(test_ctrl, 0x2000, (uint32_t)(pattern & 1) << 13);
            update_reg(test_ctrl, 0x1000, 0x1000);
        } else if (pattern <= 7) {
            static const uint8_t fill[] = {
                0xf0, 0xaa, 0x00, 0xff, 0x00, 0x0f, 0x55
            };
            size_t len = params[2];
            lib_fill(payload, fill[pattern - 1], len);
            void *dst = em_map(read16(env, 36));
            lib_copy(dst, payload, len);
            update_reg(test_ctrl, 0x1000, 0);
        } else {
            test_assert(711);
        }

        uint8_t header_type = params[3];
        uint8_t header_len = params[2];
        uint16_t header = (uint16_t)(((uint16_t)header_len << 8) | header_type);
        if ((header_type & 0xf0) != 0)
            test_assert(294);
        write16(em_map(TEST_TX_DESC), 2, header);

        uint16_t desc = read16(em_map(TEST_TX_DESC), 0);
        void *tx_desc = em_map(TEST_TX_DESC);
        em_map_fn map = em_mapper();
        write16(tx_desc, 0, (uint16_t)(desc & 0x7fff));
        write16(map(TEST_CS), 28, TEST_TX_DESC);

        uint8_t *antenna = payload - 2;
        antenna[0] = 0;
        antenna[1] = 0;
        ((get_antenna_fn)r_modules_funcs_p[480 / 4])
            (28, 0, antenna, antenna + 1);

        cs_write(0, 28);
        set_antenna0(antenna);
        uint32_t bits = antenna1_bits(antenna + 1);

        uint16_t old = cs_read(0);
        void *cs = em_map(TEST_CS);
        tx_power_fn set_power = (tx_power_fn)r_ip_funcs_p[532 / 4];
        write16(cs, 0, (uint16_t)((old & ~UINT32_C(0x40)) | bits));
        set_power(0, 28);
    } else {
        test_assert(753);
    }

    cs_write(12, 0x4129);
    cs_write(14, 0x7176);
    cs_write(16, 0x5555);
    cs_write(18, 0x0055);

    uint32_t channel = ((channel_fn)r_ip_funcs_p[512 / 4])(params[1]);
    if ((channel & ~UINT32_C(0x3f)) != 0)
        test_assert(975);
    uint16_t old_channel = cs_read(22);
    cs_write(22, (uint16_t)((old_channel & ~UINT32_C(0x3f)) | channel));

    uint32_t rx_phy = 0;
    uint32_t tx_phy = 0;
    type = params[0];
    if (type == 1)
        tx_phy = (uint8_t)(params[4] - 1);
    else if (type == 0)
        rx_phy = (uint32_t)(uint8_t)(params[4] - 1) << 2;

    if ((rx_phy & ~UINT32_C(0x0c)) != 0)
        test_assert(399);
    if ((tx_phy & ~UINT32_C(0x03)) != 0)
        test_assert(400);
    cs_write(4, (uint16_t)(0x1000 | rx_phy | tx_phy));

    clear_rx_counters();
    schedule_fn schedule = (schedule_fn)r_ip_funcs_p[1712 / 4];
    write32(env, 4, start_time);
    if (schedule(env) == 0)
        write8(env, 42, 0);
    else
        test_assert(792);

    return 0;
}
