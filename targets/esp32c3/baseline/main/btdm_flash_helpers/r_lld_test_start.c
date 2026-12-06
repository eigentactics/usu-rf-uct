/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing identifies the assertion string as .LC0 but does not include
 * its bytes. Override this literal if the archive uses a different string.
 */
#ifndef LLD_TEST_ASSERT_FILE
#define LLD_TEST_ASSERT_FILE "lld_test.c"
#endif

extern uint8_t *volatile lld_test_env;
extern const volatile uint8_t rwip_priority[];

typedef void (*rf_test_fn)(uint32_t);
extern struct {
    uint32_t slot0;
    rf_test_fn volatile slot1;
} rwip_rf;

extern void *r_ke_malloc(uint32_t size, uint32_t heap);
extern uint32_t r_lld_read_clock(void);
extern void r_lld_test_evt_canceled_cbk(void *);
extern void r_lld_test_evt_start_cbk(void *);
extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_bt_rma_get_ant_by_act(uint32_t activity, uint32_t index,
                                  uint8_t *ant7, uint8_t *ant6);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);
extern uint32_t r_lld_test_freq2chnl(uint32_t frequency);
extern uint32_t r_ble_util_buf_acl_tx_alloc(uint32_t size);
extern void r_lld_test_cleanup(uint32_t in_isr);
extern void r_lld_test_set_tx_power(uint32_t power, uint32_t activity);
extern uint32_t r_sch_arb_insert(void *event);

/* Keep these as external calls rather than compiler-expanded builtins. */
extern void *test_memset(void *, int, size_t) __asm__("memset");
extern void *test_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8_AT(base, off)  (*(volatile uint8_t *)((uint8_t *)(base) + (off)))
#define U16_AT(base, off) (*(volatile alias_u16 *)((uint8_t *)(base) + (off)))
#define U32_AT(base, off) (*(volatile alias_u32 *)((uint8_t *)(base) + (off)))

enum {
    TEST_CS = 0x0400,
    TEST_TX_DESC = 0x1400
};

static void test_assert(uint32_t line)
{
    r_assert_err(NULL, LLD_TEST_ASSERT_FILE, line);
}

/* Inlined as in retail, so no stale offset is left in a1 at the one-argument
   rwip_rf call. */
static inline __attribute__((always_inline))
void em_write16(uint32_t base, unsigned offset, uint16_t value)
{
    void *p = r_emi_get_mem_addr_by_offset(base);
    U16_AT(p, offset) = value;
}

/* The read and write each perform their own address lookup. */
static void em_update16(uint32_t base, unsigned offset,
                        uint32_t clear, uint32_t set)
{
    void *p = r_emi_get_mem_addr_by_offset(base);
    uint16_t old = U16_AT(p, offset);
    p = r_emi_get_mem_addr_by_offset(base);
    U16_AT(p, offset) = (uint16_t)(((uint32_t)old & ~clear) | set);
}

static void reg_update32(uintptr_t address, uint32_t clear, uint32_t set)
{
    volatile uint32_t *p = (volatile uint32_t *)address;
    uint32_t old = *p;
    *p = (old & ~clear) | set;
}

static void zero_rx_counts(void)
{
    em_write16(TEST_CS, 74, 0);
    em_write16(TEST_CS, 76, 0);
    em_write16(TEST_CS, 78, 0);
}

static void setup_activity(uint16_t activity, uint8_t ant[2])
{
    uint32_t field;

    ant[0] = 0;
    ant[1] = 0;
    r_bt_rma_get_ant_by_act(activity, 0, ant, ant + 1);
    em_write16(TEST_CS, 0, activity);

    field = (uint32_t)ant[0] << 7;
    if (field & ~0x80u)
        test_assert(130);
    em_update16(TEST_CS, 0, 0x80u, field);

    field = (uint32_t)ant[1] << 6;
    if (field & ~0x40u)
        test_assert(142);
    em_update16(TEST_CS, 0, 0x40u, field);
}

uint8_t r_lld_test_start(const void *params)
{
    static const uint8_t patterns[] = {
        0xf0, 0xaa, 0x00, 0xff, 0x00, 0x0f, 0x55
    };
    const uintptr_t control = 0x60031000u;
    const uintptr_t radio_test = 0x600310d0u;
    const volatile uint8_t *p = params;
    uint8_t scratch[2 + 255];
    uint8_t *env;
    uint32_t clock, mode, channel;
    uint32_t rx_phy = 0;
    uint32_t tx_phy = 0;
    uint8_t priority, priority_flags;

    if (lld_test_env != NULL)
        return 12;

    env = r_ke_malloc(44, 0);
    lld_test_env = env;
    if (env == NULL) {
        test_assert(799);
        return 12;
    }

    clock = r_lld_read_clock();
    test_memset(env, 0, 44);
    U32_AT(env, 32) = (uintptr_t)r_lld_test_evt_canceled_cbk;
    U32_AT(env, 24) = (uintptr_t)r_lld_test_evt_start_cbk;
    priority = rwip_priority[12];
    priority_flags = rwip_priority[13];
    U8_AT(env, 22) = priority;
    U32_AT(env, 16) = 2500;
    U16_AT(env, 20) = (uint16_t)(0x6000u | (priority_flags & 0x0fu));
    mode = p[0];
    U8_AT(env, 38) = (uint8_t)mode;
    U8_AT(env, 39) = p[1];

    if (mode == 0) {
        void *cs;
        rf_test_fn rf_call;

        reg_update32(control, 0x4000u, 0x4000u);
        reg_update32(radio_test, 0x08000000u, 0x08000000u);
        zero_rx_counts();

        setup_activity(29, scratch + 1);
        em_write16(TEST_CS, 26, 0x8026);
        em_write16(TEST_CS, 40, 0x00ff);
        cs = r_emi_get_mem_addr_by_offset(TEST_CS);
        rf_call = rwip_rf.slot1;
        U16_AT(cs, 42) = 0;
        rf_call(0);
    } else if (mode == 1) {
        uint32_t buffer_offset;
        uint8_t pattern, length;
        uint16_t header;

        U8_AT(env, 40) = p[2];
        U8_AT(env, 41) = p[3];
        buffer_offset = r_ble_util_buf_acl_tx_alloc(255);
        if (buffer_offset == 0) {
            r_lld_test_cleanup(0);
            return 7;
        }
        U16_AT(env, 36) = (uint16_t)buffer_offset;
        em_write16(TEST_TX_DESC, 4, (uint16_t)buffer_offset);

        reg_update32(control, 0x4000u, 0x4000u);
        reg_update32(radio_test, 0x0800u, 0x0800u);
        em_write16(TEST_CS, 68, 0);
        em_write16(TEST_CS, 70, 0);
        em_write16(TEST_CS, 72, 0);

        pattern = p[3];
        if (pattern == 0 || pattern == 3) {
            reg_update32(radio_test, 0x2000u,
                         ((uint32_t)pattern & 1u) << 13);
            reg_update32(radio_test, 0x1000u, 0x1000u);
        } else if (pattern <= 7) {
            void *dest;

            length = p[2];
            test_memset(scratch + 2, patterns[pattern - 1], length);
            dest = r_emi_get_mem_addr_by_offset(U16_AT(env, 36));
            test_memcpy(dest, scratch + 2, length);
            reg_update32(radio_test, 0x1000u, 0);
        } else {
            test_assert(711);
        }

        pattern = p[3];
        length = p[2];
        header = (uint16_t)(((uint32_t)length << 8) | pattern);
        if (pattern & 0xf0u)
            test_assert(294);
        em_write16(TEST_TX_DESC, 2, header);
        em_update16(TEST_TX_DESC, 0, 0x8000u, 0);
        em_write16(TEST_CS, 28, TEST_TX_DESC);

        setup_activity(28, scratch);
        r_lld_test_set_tx_power(0, 28);
    } else {
        test_assert(753);
    }

    em_write16(TEST_CS, 12, 0x4129);
    em_write16(TEST_CS, 14, 0x7176);
    em_write16(TEST_CS, 16, 0x5555);
    em_write16(TEST_CS, 18, 0x0055);
    channel = r_lld_test_freq2chnl(p[1]);
    if (channel & ~0x3fu)
        test_assert(975);
    em_update16(TEST_CS, 22, 0x3fu, channel);

    mode = p[0];
    if (mode == 1)
        tx_phy = (uint8_t)(p[4] - 1);
    else if (mode == 0)
        rx_phy = (uint32_t)(uint8_t)(p[4] - 1) << 2;

    if (rx_phy & ~0x0cu)
        test_assert(399);
    if (tx_phy & ~0x03u)
        test_assert(400);
    em_write16(TEST_CS, 4, (uint16_t)(0x1000u | rx_phy | tx_phy));
    zero_rx_counts();

    U32_AT(env, 4) = clock;
    if (r_sch_arb_insert(env) == 0)
        U8_AT(env, 42) = 0;
    else
        test_assert(792);
    return 0;
}
