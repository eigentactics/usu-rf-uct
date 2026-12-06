/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t lld_init_env[];
extern uint8_t co_rate_to_phy[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

/* Use the library symbols without allowing builtin expansion of the calls. */
extern void *tx_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *tx_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t tx_u16 __attribute__((__may_alias__));
typedef uint32_t tx_u32 __attribute__((__may_alias__));

static inline uint8_t tx_read8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t tx_read16(uintptr_t addr)
{
    return *(const volatile tx_u16 *)addr;
}

static inline uint32_t tx_read32(uintptr_t addr)
{
    return *(const volatile tx_u32 *)addr;
}

static inline void tx_write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void tx_write16(uintptr_t addr, uint16_t value)
{
    *(volatile tx_u16 *)addr = value;
}

static inline void tx_write32(uintptr_t addr, uint32_t value)
{
    *(volatile tx_u32 *)addr = value;
}

static inline uintptr_t tx_table(void **const *symbol)
{
    return (uintptr_t)*(void **const volatile *)symbol;
}

typedef uintptr_t (*tx_map_fn)(uint32_t);
typedef uint32_t (*tx_gate_fn)(uint32_t, uint32_t);
typedef uint32_t (*tx_check_fn)(uintptr_t);
typedef uintptr_t (*tx_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*tx_timestamp_fn)(uint32_t);
typedef void (*tx_notify_fn)(void *);

static inline tx_map_fn tx_mapper(void)
{
    return (tx_map_fn)(uintptr_t)tx_read32(tx_table(&r_plf_funcs_p) + 188u);
}

uint32_t r_lld_init_process_pkt_tx(uint32_t index)
{
    const uintptr_t env = tx_read32((uintptr_t)lld_init_env);
    const uintptr_t activity = tx_read32(env + (index << 2));
    const tx_gate_fn enter = (tx_gate_fn)(uintptr_t)
        tx_read32(tx_table(&r_ip_funcs_p) + 2112u);
    const uint8_t descriptor_index = tx_read8(env + 44u);
    const uint32_t result = enter(1u, index);

    if (result != 0u)
        return result;

    const uint32_t descriptor_offset =
        14u * (uint8_t)(9u * descriptor_index);
    const tx_map_fn initial_map = tx_mapper();

    if (tx_read8(env + 80u) == 0u)
        goto clear_pending;

    const uintptr_t descriptor = initial_map(0x1400u) + descriptor_offset;
    if ((tx_read16(descriptor) & 0x8000u) == 0u)
        goto clear_pending;

    const tx_check_fn check = (tx_check_fn)(uintptr_t)
        tx_read32(tx_table(&r_ip_funcs_p) + 1972u);
    if (check(descriptor) != 0u)
        goto clear_pending;

    const tx_alloc_fn alloc = (tx_alloc_fn)(uintptr_t)
        tx_read32(tx_table(&r_modules_funcs_p) + 200u);
    const uintptr_t message = alloc(521u, 0u, 255u, 56u);
    const uint8_t rate = tx_read8(env + 78u);
    const uint8_t phy = tx_read8((uintptr_t)co_rate_to_phy + rate);
    const tx_timestamp_fn get_timestamp = (tx_timestamp_fn)(uintptr_t)
        tx_read32(tx_table(&r_ip_funcs_p) + 1160u);
    const uint32_t timestamp = get_timestamp(index);

    tx_memset((void *)message, 0, 56u);
    tx_write8(message + 32u, tx_read8(env + 51u) & 1u);

    const uint16_t rx = tx_read16(env + 76u);
    if (rx == 0u) {
        tx_memcpy((void *)(message + 14u),
                  (const void *)(activity + 50u), 6u);
    } else {
        uintptr_t source = tx_mapper()((uint16_t)(rx + 24u));
        tx_memcpy((void *)(message + 14u), (const void *)source, 6u);

        const uint32_t rx_offset =
            52u * (uint8_t)(((uint32_t)rx - 0x0c60u) / 52u);

        if ((tx_read8(env + 50u) & 2u) != 0u) {
            const uintptr_t header = tx_mapper()(0x0c60u) + rx_offset;
            if ((tx_read16(header) & 0x0080u) != 0u) {
                const uint16_t current_rx = tx_read16(env + 76u);
                source = tx_mapper()((uint16_t)(current_rx + 46u));
                tx_memcpy((void *)(message + 2u), (const void *)source, 6u);
            }
        }

        uintptr_t header = tx_mapper()(0x0c60u) + rx_offset;
        if ((tx_read16(header) & 0x0008u) != 0u) {
            const uint16_t current_rx = tx_read16(env + 76u);
            source = tx_mapper()((uint16_t)(current_rx + 18u));
            tx_memcpy((void *)(message + 8u), (const void *)source, 6u);
            header = tx_mapper()(0x0c60u) + rx_offset;
            tx_write8(message + 32u, 2u | (tx_read16(header) & 1u));
        }
    }

    tx_memcpy((void *)(message + 20u), (const void *)(env + 52u), 4u);

    const uintptr_t phy_params = env + 10u * phy;
    tx_write16(message + 24u, tx_read16(phy_params + 2u));
    tx_write16(message + 26u, tx_read16(phy_params + 4u));
    tx_memcpy((void *)(message + 33u), (const void *)(env + 45u), 5u);
    tx_write8(message + 38u, tx_read8(phy_params + 10u));
    tx_write8(message + 39u, tx_read8(env + 78u));
    tx_write16(message + 40u, tx_read16(phy_params + 6u));
    tx_write16(message + 42u, tx_read16(phy_params + 8u));
    void *const notify_arg =
        tx_memcpy((void *)(message + 44u), (const void *)(env + 56u), 3u);

    tx_write8(message + 47u, tx_read8(env + 59u));
    tx_write8(message + 48u, tx_read8(env + 60u));
    tx_write8(message + 49u, tx_read8(env + 61u));
    const uint16_t first = tx_read16(activity + 56u);
    const uint16_t second = tx_read16(activity + 58u);
    tx_write32(message + 28u, timestamp);
    tx_write8(message + 51u, first != second);
    tx_write8(message + 52u, tx_read8(env + 88u));
    tx_write8(message + 1u, 1u);
    tx_write8(message, tx_read8(env + 44u));

    const uintptr_t notify_table = tx_table(&r_ip_funcs_p);
    tx_write32(env + 8u, (uint32_t)message);
    ((tx_notify_fn)(uintptr_t)tx_read32(notify_table + 1108u))(notify_arg);
    goto finish;

clear_pending:
    tx_write8(env + 80u, 0u);

finish:
    {
        const uintptr_t read_base = tx_mapper()(0x1400u);
        const uintptr_t write_table = tx_table(&r_plf_funcs_p);
        const uint16_t control = tx_read16(read_base + descriptor_offset);
        const tx_map_fn write_map =
            (tx_map_fn)(uintptr_t)tx_read32(write_table + 188u);
        const uintptr_t write_base = write_map(0x1400u);
        const uintptr_t exit_table = tx_table(&r_ip_funcs_p);
        tx_write16(write_base + descriptor_offset, control & 0x7fffu);
        const tx_gate_fn leave =
            (tx_gate_fn)(uintptr_t)tx_read32(exit_table + 2112u);
        return leave(0u, index);
    }
}
