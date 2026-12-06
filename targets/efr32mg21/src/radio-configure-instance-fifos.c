/*
 * Reconstructed EFR32xG21 RAIL radio instance FIFO initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct fifo_configuration {
    uint32_t reserved[4];
    volatile uint16_t rx_size;
    volatile uint16_t aux_size;
    volatile uint16_t tx_size;
    volatile uint16_t tx_initial;
    void *volatile rx_buffer;
    void *volatile aux_buffer;
    void *volatile tx_buffer;
};

typedef uint32_t fifo_word_t __attribute__((may_alias));
extern uint32_t sli_rail_f70cad743ef3526a2ef7ac090e6c385a(struct fifo_configuration *);
extern uint32_t sli_rail_9dfb9cacac091b613ec2464298e8e604(struct fifo_configuration *, void *, volatile uint16_t *);
extern uint32_t sli_rail_705827075d9b54aaab0fdf12a337d2ed(struct fifo_configuration *, void *, volatile uint16_t *);
extern uint32_t sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9(struct fifo_configuration *, void *, uint16_t, uint16_t);

uint32_t sli_rail_7e61d0565567ab0020244c3cf3f002a7(struct fifo_configuration *config)
{
    uint32_t status = sli_rail_f70cad743ef3526a2ef7ac090e6c385a(config);
    if (status) {
        config->rx_buffer = 0;
        *(volatile fifo_word_t *)&config->rx_size = 0;
        config->aux_buffer = 0;
    } else {
        void *rx = config->rx_buffer;
        if (!rx) {
            config->rx_size = 0;
        } else if (!config->rx_size) {
            config->rx_buffer = 0;
        } else {
            status = sli_rail_9dfb9cacac091b613ec2464298e8e604(config, rx, &config->rx_size);
            if (status) {
                config->aux_size = 0;
                config->aux_buffer = 0;
            }
        }
        if (!status) {
            void *aux = config->aux_buffer;
            if (!aux) {
                config->aux_size = 0;
            } else if (!config->aux_size) {
                config->aux_buffer = 0;
            } else {
                status = sli_rail_705827075d9b54aaab0fdf12a337d2ed(config, aux, &config->aux_size);
            }
        }
        if (!status) {
            void *tx = config->tx_buffer;
            if (tx) {
                const uint16_t size = config->tx_size;
                if (size) {
                    return sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9(config, tx, size, config->tx_initial);
                }
            }
        }
    }
    *(volatile fifo_word_t *)&config->tx_size = 0;
    config->tx_buffer = 0;
    return status;
}
