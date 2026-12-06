/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* MQTT client: an ordinary esp-mqtt workload for retail/ours A/B runs (round 5).
 *
 * Joins CONFIG_APP_WIFI_SSID and connects to mosquitto on the rig host
 * (mqtt://CONFIG_APP_HOST_IP:CONFIG_APP_MQTT_PORT) with a persistent session
 * (client id c3ab-board, clean session off), then
 *   - subscribes to c3ab/down/0, c3ab/down/1 and c3ab/down/2 at QoS 0, 1 and 2 (on every
 *     connect, so a broker that lost its state gets them back);
 *   - echoes every downstream message unchanged to c3ab/echo/Q at the same QoS;
 *   - publishes one upstream message per QoS level every CONFIG_APP_MQTT_PERIOD_MS to
 *     c3ab/up/Q. QoS 1/2 messages made while disconnected go to the outbox (enqueue, store),
 *     QoS 0 ones are counted as skipped.
 * Message format, both directions: "seq=N q=Q t=MS|" padding, then "|crc=XXXXXXXX", the CRC-32
 * of everything before "|crc=". The board counts downstream messages per QoS: received,
 * duplicates (a sequence seen before), bad CRC, and the highest sequence.
 * Serial: "APP mqtt connected/disconnected/subscribed", and "APP mqtt stats ..." every 2 s.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app_common.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "mqtt_client.h"

#define SEQ_BITS 16384

static esp_mqtt_client_handle_t s_client;
static volatile bool s_connected;
static volatile unsigned s_connects, s_disconnects, s_subscribed;
static volatile unsigned s_up[3], s_up_queued[3], s_up_fail[3], s_up_skip0, s_published_acks;
static volatile unsigned s_rx[3], s_dup[3], s_bad[3], s_echo[3], s_echo_fail[3], s_fragments;
static volatile uint32_t s_max_seq[3];
static uint8_t s_seen[3][SEQ_BITS / 8];

static int format_message(char *out, size_t size, uint32_t seq, int qos, int length)
{
    int n = snprintf(out, size, "seq=%" PRIu32 " q=%d t=%lld|", seq, qos, esp_timer_get_time() / 1000);
    while (n < length - 13 && n < (int)size - 14) {
        out[n] = 'a' + (char)((seq + n) % 26);
        n++;
    }
    uint32_t crc = app_crc32(out, n);
    n += snprintf(out + n, size - n, "|crc=%08" PRIx32, crc);
    return n;
}

static bool check_message(const char *data, int length, uint32_t *seq)
{
    if (length < 14 || memcmp(data + length - 13, "|crc=", 5) != 0) {
        return false;
    }
    char hex[9];
    memcpy(hex, data + length - 8, 8);
    hex[8] = 0;
    if ((uint32_t)strtoul(hex, NULL, 16) != app_crc32(data, length - 13)) {
        return false;
    }
    return sscanf(data, "seq=%" SCNu32, seq) == 1;
}

static void on_mqtt(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    esp_mqtt_event_handle_t event = data;
    switch ((esp_mqtt_event_id_t)id) {
    case MQTT_EVENT_CONNECTED:
        s_connected = true;
        s_connects++;
        printf("APP mqtt connected n=%u session_present=%d uptime_ms=%lld\n", s_connects,
               event->session_present, esp_timer_get_time() / 1000);
        for (int q = 0; q < 3; q++) {
            char topic[16];
            snprintf(topic, sizeof topic, "c3ab/down/%d", q);
            esp_mqtt_client_subscribe(s_client, topic, q);
        }
        break;
    case MQTT_EVENT_DISCONNECTED:
        if (s_connected) {
            s_disconnects++;
            printf("APP mqtt disconnected n=%u uptime_ms=%lld outbox=%d\n", s_disconnects,
                   esp_timer_get_time() / 1000, (int)esp_mqtt_client_get_outbox_size(s_client));
        }
        s_connected = false;
        break;
    case MQTT_EVENT_SUBSCRIBED:
        s_subscribed++;
        if (s_subscribed % 3 == 0) {
            printf("APP mqtt subscribed n=%u uptime_ms=%lld\n", s_subscribed / 3, esp_timer_get_time() / 1000);
        }
        break;
    case MQTT_EVENT_PUBLISHED:
        s_published_acks++;
        break;
    case MQTT_EVENT_DATA: {
        if (event->data_len != event->total_data_len || event->topic_len != 11 ||
            memcmp(event->topic, "c3ab/down/", 10) != 0) {
            s_fragments++;
            break;
        }
        int q = event->topic[10] - '0';
        if (q < 0 || q > 2) {
            break;
        }
        uint32_t seq;
        if (!check_message(event->data, event->data_len, &seq)) {
            s_bad[q]++;
            break;
        }
        s_rx[q]++;
        if (seq < SEQ_BITS) {
            if (s_seen[q][seq / 8] & (1u << (seq % 8))) {
                s_dup[q]++;
            }
            s_seen[q][seq / 8] |= 1u << (seq % 8);
        }
        if (seq > s_max_seq[q]) {
            s_max_seq[q] = seq;
        }
        char topic[16];
        snprintf(topic, sizeof topic, "c3ab/echo/%d", q);
        int msg = q == 0 ? esp_mqtt_client_publish(s_client, topic, event->data, event->data_len, 0, 0)
                         : esp_mqtt_client_enqueue(s_client, topic, event->data, event->data_len, q, 0, true);
        msg < 0 ? s_echo_fail[q]++ : s_echo[q]++;
        break;
    }
    case MQTT_EVENT_ERROR:
        printf("APP mqtt error type=%d\n", event->error_handle ? (int)event->error_handle->error_type : -1);
        break;
    default:
        break;
    }
}

static void publisher(void *arg)
{
    static char message[512];
    uint32_t seq[3] = {0};
    TickType_t wake = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(CONFIG_APP_MQTT_PERIOD_MS));
        for (int q = 0; q < 3; q++) {
            char topic[16];
            snprintf(topic, sizeof topic, "c3ab/up/%d", q);
            if (q == 0 && !s_connected) {
                s_up_skip0++;
                continue;
            }
            int length = format_message(message, sizeof message, ++seq[q], q, CONFIG_APP_MQTT_PAYLOAD);
            int msg;
            if (s_connected) {
                msg = esp_mqtt_client_publish(s_client, topic, message, length, q, 0);
            } else {
                msg = esp_mqtt_client_enqueue(s_client, topic, message, length, q, 0, true);
                s_up_queued[q] += msg >= 0;
            }
            msg < 0 ? s_up_fail[q]++ : s_up[q]++;
        }
    }
}

static void stats_task(void *arg)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        printf("APP mqtt stats uptime_ms=%lld connected=%d connects=%u disconnects=%u up=%u/%u/%u queued=%u/%u/%u "
               "up_fail=%u/%u/%u skip0=%u acks=%u rx=%u/%u/%u dup=%u/%u/%u bad=%u/%u/%u max_seq=%" PRIu32 "/%" PRIu32
               "/%" PRIu32 " echo=%u/%u/%u echo_fail=%u/%u/%u frag=%u outbox=%d heap=%lu min_heap=%lu\n",
               esp_timer_get_time() / 1000, s_connected, s_connects, s_disconnects, s_up[0], s_up[1], s_up[2],
               s_up_queued[0], s_up_queued[1], s_up_queued[2], s_up_fail[0], s_up_fail[1], s_up_fail[2], s_up_skip0,
               s_published_acks, s_rx[0], s_rx[1], s_rx[2], s_dup[0], s_dup[1], s_dup[2], s_bad[0], s_bad[1], s_bad[2],
               s_max_seq[0], s_max_seq[1], s_max_seq[2], s_echo[0], s_echo[1], s_echo[2], s_echo_fail[0],
               s_echo_fail[1], s_echo_fail[2], s_fragments, (int)esp_mqtt_client_get_outbox_size(s_client),
               (unsigned long)esp_get_free_heap_size(), (unsigned long)esp_get_minimum_free_heap_size());
    }
}

void app_main(void)
{
    printf("APP boot mqtt-client crc_check=%08" PRIx32 "\n", app_crc32("123456789", 9));
    app_wifi_init(false);
    app_wifi_start();
    app_status_start(5000, NULL);
    app_wifi_wait_ip(-1);
    char uri[64];
    snprintf(uri, sizeof uri, "mqtt://%s:%d", CONFIG_APP_HOST_IP, CONFIG_APP_MQTT_PORT);
    esp_mqtt_client_config_t config = {
        .broker.address.uri = uri,
        .credentials.client_id = "c3ab-board",
        .session.disable_clean_session = true,
        .session.keepalive = 15,
        .network.reconnect_timeout_ms = 1000,
        .network.timeout_ms = 5000,
        .buffer.size = 1024,
    };
    s_client = esp_mqtt_client_init(&config);
    esp_mqtt_client_register_event(s_client, ESP_EVENT_ANY_ID, on_mqtt, NULL);
    printf("APP mqtt start uri=%s\n", uri);
    esp_mqtt_client_start(s_client);
    xTaskCreate(stats_task, "app_mqtt_stats", 4096, NULL, 3, NULL);
    while (s_subscribed < 3) {
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    xTaskCreate(publisher, "app_mqtt_pub", 4096, NULL, 4, NULL);
}
