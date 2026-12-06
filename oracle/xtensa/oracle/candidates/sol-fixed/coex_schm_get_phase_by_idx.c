/* Coordinator fix (Claude) of the Sol worker submission ports/esp32s3/oracle/candidates/sol/pilot-02a/coex_schm_get_phase_by_idx.c: only the access widths of coex_schm_env changed (round 12 observes RAM access width): its declaration gains __attribute__((aligned(4))), its real alignment; otherwise byte-for-byte the worker's code. */
#include <stddef.h>
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

const uint8_t *coex_schm_get_phase_by_idx(int index)
{
    if (coex_schm_lock() != 0)
        return NULL;

    const uint8_t *result = NULL;
    const uint8_t *scheme =
        *(const uint8_t *const volatile *)(const void *)coex_schm_env;

    if (scheme != NULL) {
        uint8_t phase_count = *(const volatile uint8_t *)scheme;

        if (index < (int)phase_count) {
            /* The signed comparison admits negative indices. The address
               calculation wraps at 32 bits on ESP32-S3. */
            uintptr_t address = (uintptr_t)scheme + (uintptr_t)index * 4u + 2u;
            result = (const uint8_t *)address;
        }
    }

    (void)coex_schm_unlock();
    return result;
}
