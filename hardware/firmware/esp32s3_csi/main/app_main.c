/*
 * SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
 *
 * SPDX-License-Identifier: Apache-2.0
 */
/* Get recv router csi

   This example code is in the Public Domain (or CC0 licensed, at your option.)

   Unless required by applicable law or agreed to in writing, this
   software is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
   CONDITIONS OF ANY KIND, either express or implied.
*/
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "freertos/queue.h"

#include "nvs_flash.h"
#include "esp_system.h"

#include "esp_mac.h"
#include "rom/ets_sys.h"
#include "esp_log.h"
#include "esp_wifi.h"
#include "esp_netif.h"
#include "esp_now.h"

#include "lwip/inet.h"
#include "lwip/netdb.h"
#include "lwip/sockets.h"
#include "ping/ping_sock.h"

#include "protocol_examples_common.h"
#include "wifi_link.h"
#include "driver/uart.h"
#include "driver/uart_vfs.h"

#define CONFIG_SEND_FREQUENCY      100
#if CONFIG_IDF_TARGET_ESP32C5 || CONFIG_IDF_TARGET_ESP32C61
#define CSI_FORCE_LLTF                      0
#endif
#define CONFIG_FORCE_GAIN                   0

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C5 || CONFIG_IDF_TARGET_ESP32C6 || CONFIG_IDF_TARGET_ESP32C61
#define CONFIG_GAIN_CONTROL                 1
#endif

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(6, 0, 0)
#define ESP_IF_WIFI_STA ESP_MAC_WIFI_STA
#endif

static const char *TAG = "csi_recv_router";

#define CSI_MAX_VALUES 128
typedef struct {
    wifi_pkt_rx_ctrl_t rx;
    uint8_t mac[6];
    uint16_t len;
    bool first_word_invalid;
    unsigned id;
    int8_t values[CSI_MAX_VALUES];
} queued_csi_t;
static QueueHandle_t s_csi_queue;
static unsigned s_queue_dropped;
static unsigned s_ping_replies;
static unsigned s_ping_timeouts;
static unsigned s_udp_received;

static unsigned append_csi_integer(char *destination, int value)
{
    unsigned used = 0;
    if (value < 0) {
        destination[used++] = '-';
        value = -value;
    }
    char reversed[6];
    unsigned digits = 0;
    do {
        reversed[digits++] = '0' + value % 10;
        value /= 10;
    } while (value);
    while (digits) {
        destination[used++] = reversed[--digits];
    }
    return used;
}

static void csi_output_task(void *arg)
{
    (void)arg;
    static queued_csi_t sample;
    static char line[4096];
    puts("type,id,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,secondary_channel,local_timestamp,ant,sig_len,rx_format,len,first_word,data");
    for (;;) {
        if (xQueueReceive(s_csi_queue, &sample, portMAX_DELAY) != pdTRUE) {
            continue;
        }
        const wifi_pkt_rx_ctrl_t *rx = &sample.rx;
        int used = snprintf(line, sizeof(line),
            "CSI_DATA,%u," MACSTR ",%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,\"[",
            sample.id, MAC2STR(sample.mac), rx->rssi, rx->rate, rx->sig_mode,
            rx->mcs, rx->cwb, rx->smoothing, rx->not_sounding, rx->aggregation,
            rx->stbc, rx->fec_coding, rx->sgi, rx->noise_floor, rx->ampdu_cnt,
            rx->channel, rx->secondary_channel, rx->timestamp, rx->ant,
            rx->sig_len, rx->sig_mode, sample.len, sample.first_word_invalid);
        bool overflow = used < 0 || used >= sizeof(line);
        for (unsigned i = 0; i < sample.len && !overflow; ++i) {
            if (used + 8 >= sizeof(line)) {
                overflow = true;
            } else {
                if (i) {
                    line[used++] = ',';
                }
                used += append_csi_integer(line + used, (int)sample.values[i]);
            }
        }
        if (overflow || used + 4 >= sizeof(line)) {
            __atomic_fetch_add(&s_queue_dropped, 1, __ATOMIC_RELAXED);
            continue;
        }
        memcpy(line + used, "]\"\n", 3);
        /* One stdio write outside the Wi-Fi callback prevents interleaved rows. */
        flockfile(stdout);
        fwrite(line, 1, used + 3, stdout);
        funlockfile(stdout);
        vTaskDelay(1);  /* Service idle/watchdog tasks even during sustained bursts. */
    }
}

#if CONFIG_IDF_TARGET_ESP32S3
/* Count radio frames without logging or copying their payload in the callback.
 * CSI counters include all AP CSI; radio counters below select AP->STA unicast
 * data frames. These are diagnostic populations, not one-to-one ping matches.
 */
typedef struct {
    uint32_t ap_to_sta;
    uint32_t cck;
    uint32_t ofdm;
    uint32_t ht;
    uint32_t csi_ap;
    uint32_t csi_other;
    uint32_t csi_selected;
} radio_diagnostics_t;

static radio_diagnostics_t s_radio_diagnostics;
static portMUX_TYPE s_radio_lock = portMUX_INITIALIZER_UNLOCKED;
static uint8_t s_diagnostic_ap[6];
static uint8_t s_diagnostic_sta[6];

static void wifi_radio_rx_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    if (!buf || type != WIFI_PKT_DATA) {
        return;
    }
    const wifi_promiscuous_pkt_t *packet = buf;
    if (packet->rx_ctrl.rx_state != 0 || packet->rx_ctrl.sig_len < 24) {
        return;
    }
    /* IEEE 802.11 address 1 is receiver; address 2 is transmitter. */
    if (memcmp(packet->payload + 4, s_diagnostic_sta, 6) ||
        memcmp(packet->payload + 10, s_diagnostic_ap, 6)) {
        return;
    }
    portENTER_CRITICAL(&s_radio_lock);
    ++s_radio_diagnostics.ap_to_sta;
    if (packet->rx_ctrl.sig_mode != 0) {
        ++s_radio_diagnostics.ht;
    } else if (packet->rx_ctrl.rate <= WIFI_PHY_RATE_11M_S) {
        ++s_radio_diagnostics.cck;
    } else {
        ++s_radio_diagnostics.ofdm;
    }
    portEXIT_CRITICAL(&s_radio_lock);
}

static void wifi_radio_diagnostics_task(void *arg)
{
    (void)arg;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        portENTER_CRITICAL(&s_radio_lock);
        radio_diagnostics_t counts = s_radio_diagnostics;
        memset(&s_radio_diagnostics, 0, sizeof(s_radio_diagnostics));
        portEXIT_CRITICAL(&s_radio_lock);
        ESP_LOGI(TAG, "CSI_RX_DIAG window_ms=5000 ap_to_sta=%u cck=%u ofdm=%u ht=%u csi_ap=%u csi_other=%u csi_selected=%u queue_dropped=%u ping_replies=%u ping_timeouts=%u",
                 (unsigned)counts.ap_to_sta, (unsigned)counts.cck,
                 (unsigned)counts.ofdm, (unsigned)counts.ht,
                 (unsigned)counts.csi_ap, (unsigned)counts.csi_other,
                 (unsigned)counts.csi_selected,
                 __atomic_load_n(&s_queue_dropped, __ATOMIC_RELAXED),
                 __atomic_exchange_n(&s_ping_replies, 0, __ATOMIC_RELAXED),
                 __atomic_exchange_n(&s_ping_timeouts, 0, __ATOMIC_RELAXED));
        esp_netif_ip_info_t address;
        if (esp_netif_get_ip_info(esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"), &address) == ESP_OK) {
            ESP_LOGI(TAG, "CSI_LINK ip=" IPSTR " udp_port=5555 udp_received=%u",
                     IP2STR(&address.ip), __atomic_exchange_n(&s_udp_received, 0, __ATOMIC_RELAXED));
        }
    }
}
#endif

static void wifi_csi_rx_cb(void *ctx, wifi_csi_info_t *info)
{
    if (!info || !info->buf) {
        ESP_LOGW(TAG, "<%s> wifi_csi_cb", esp_err_to_name(ESP_ERR_INVALID_ARG));
        return;
    }

    const bool matches_ap = memcmp(info->mac, ctx, 6) == 0;
#if CONFIG_IDF_TARGET_ESP32S3
    portENTER_CRITICAL(&s_radio_lock);
    if (matches_ap) {
        ++s_radio_diagnostics.csi_ap;
    } else {
        ++s_radio_diagnostics.csi_other;
    }
    portEXIT_CRITICAL(&s_radio_lock);
#endif
    if (!matches_ap) {
        return;
    }
#if CONFIG_IDF_TARGET_ESP32S3
    /* Select this router->receiver link, excluding traffic to other clients.
     * A source-only filter allowed background AP traffic to overrun serial.
     */
    if (memcmp(info->dmac, s_diagnostic_sta, 6)) {
        return;
    }
    portENTER_CRITICAL(&s_radio_lock);
    ++s_radio_diagnostics.csi_selected;
    portEXIT_CRITICAL(&s_radio_lock);
#endif

    const wifi_pkt_rx_ctrl_t *rx_ctrl = &info->rx_ctrl;
    static int s_count = 0;
    if (info->len > CSI_MAX_VALUES) {
        __atomic_fetch_add(&s_queue_dropped, 1, __ATOMIC_RELAXED);
        return;
    }
    queued_csi_t sample = {.rx = *rx_ctrl, .len = info->len,
                           .first_word_invalid = info->first_word_invalid,
                           .id = s_count};
    memcpy(sample.mac, info->mac, sizeof(sample.mac));
    memcpy(sample.values, info->buf, info->len);
    if (xQueueSend(s_csi_queue, &sample, 0) != pdTRUE) {
        __atomic_fetch_add(&s_queue_dropped, 1, __ATOMIC_RELAXED);
    }
    s_count++;
}

static void wifi_csi_init()
{
    s_csi_queue = xQueueCreate(128, sizeof(queued_csi_t));
    ESP_ERROR_CHECK(s_csi_queue ? ESP_OK : ESP_ERR_NO_MEM);
    /* Floating-point work otherwise lazily pins an unpinned task to whichever
     * core first runs it. Keep formatting on core 1, away from Wi-Fi/core 0.
     */
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(csi_output_task, "csi_serial", 8192,
                               NULL, 4, NULL, 1) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    /**
     * @brief In order to ensure the compatibility of routers, only LLTF sub-carriers are selected.
     */
#if CONFIG_IDF_TARGET_ESP32C5 || CONFIG_IDF_TARGET_ESP32C61
    wifi_csi_config_t csi_config = {
        .enable                   = true,
        .acquire_csi_legacy       = true,
        .acquire_csi_force_lltf   = CSI_FORCE_LLTF,
        .acquire_csi_ht20         = true,
        .acquire_csi_ht40         = true,
        .acquire_csi_vht          = false,
        .acquire_csi_su           = false,
        .acquire_csi_mu           = false,
        .acquire_csi_dcm          = false,
        .acquire_csi_beamformed   = false,
        .acquire_csi_he_stbc_mode = 2,
        .val_scale_cfg            = 0,
        .dump_ack_en              = false,
        .reserved                 = false
    };
#elif CONFIG_IDF_TARGET_ESP32C6
    wifi_csi_config_t csi_config = {
        .enable                 = true,
        .acquire_csi_legacy     = true,
        .acquire_csi_ht20       = true,
        .acquire_csi_ht40       = true,
        .acquire_csi_su         = false,
        .acquire_csi_mu         = false,
        .acquire_csi_dcm        = false,
        .acquire_csi_beamformed = false,
        .acquire_csi_he_stbc    = 2,
        .val_scale_cfg          = false,
        .dump_ack_en            = false,
        .reserved               = false
    };
#else
    wifi_csi_config_t csi_config = {
        .lltf_en           = true,
        .htltf_en          = false,
        .stbc_htltf2_en    = false,
        .ltf_merge_en      = false,
        .channel_filter_en = true,
        .manu_scale        = true,
        .shift             = true,
    };
#endif
    static wifi_ap_record_t s_ap_info = {0};
    ESP_ERROR_CHECK(esp_wifi_sta_get_ap_info(&s_ap_info));
    ESP_LOGI(TAG, "CSI source filter: AP=" MACSTR " channel=%u",
             MAC2STR(s_ap_info.bssid), (unsigned)s_ap_info.primary);
#if CONFIG_IDF_TARGET_ESP32S3
    memcpy(s_diagnostic_ap, s_ap_info.bssid, sizeof(s_diagnostic_ap));
    ESP_ERROR_CHECK(esp_wifi_get_mac(WIFI_IF_STA, s_diagnostic_sta));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_rx_cb(wifi_radio_rx_cb));
    ESP_ERROR_CHECK(xTaskCreate(wifi_radio_diagnostics_task, "csi_radio_diag",
                               3072, NULL, 3, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
#endif
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&csi_config));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(wifi_csi_rx_cb, s_ap_info.bssid));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

static void __attribute__((unused)) ping_replied(esp_ping_handle_t handle, void *args)
{
    __atomic_fetch_add(&s_ping_replies, 1, __ATOMIC_RELAXED);
}

static void __attribute__((unused)) ping_timed_out(esp_ping_handle_t handle, void *args)
{
    __atomic_fetch_add(&s_ping_timeouts, 1, __ATOMIC_RELAXED);
}

static esp_err_t __attribute__((unused)) wifi_ping_router_start()
{
    static esp_ping_handle_t ping_handle = NULL;

    esp_ping_config_t ping_config = ESP_PING_DEFAULT_CONFIG();
    ping_config.count             = 0;
    ping_config.interval_ms       = 1000 / CONFIG_SEND_FREQUENCY;
    ping_config.task_stack_size   = 3072;
    ping_config.data_size         = 512;

    esp_netif_ip_info_t local_ip;
    esp_netif_get_ip_info(esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"), &local_ip);
    ESP_LOGI(TAG, "got ip:" IPSTR ", gw: " IPSTR, IP2STR(&local_ip.ip), IP2STR(&local_ip.gw));
    ping_config.target_addr.u_addr.ip4.addr = ip4_addr_get_u32(&local_ip.gw);
    ping_config.target_addr.type = ESP_IPADDR_TYPE_V4;

    esp_ping_callbacks_t cbs = { 0 };
    cbs.on_ping_success = ping_replied;
    cbs.on_ping_timeout = ping_timed_out;
    ESP_ERROR_CHECK(esp_ping_new_session(&ping_config, &cbs, &ping_handle));
    ESP_ERROR_CHECK(esp_ping_start(ping_handle));
    ESP_LOGI(TAG, "Controlled traffic target=%u pings/s", CONFIG_SEND_FREQUENCY);

    return ESP_OK;
}

static void wifi_udp_receiver_task(void *arg)
{
    (void)arg;
    int fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    ESP_ERROR_CHECK(fd >= 0 ? ESP_OK : ESP_FAIL);
    struct sockaddr_in address = {.sin_family = AF_INET, .sin_port = htons(5555),
                                  .sin_addr.s_addr = htonl(INADDR_ANY)};
    ESP_ERROR_CHECK(bind(fd, (struct sockaddr *)&address, sizeof(address)) == 0 ? ESP_OK : ESP_FAIL);
    ESP_LOGI(TAG, "UDP receiver ready on port 5555; router ping traffic disabled");
    uint8_t payload[512];
    for (;;) {
        int length = recv(fd, payload, sizeof(payload), 0);
        if (length >= 8 && memcmp(payload, "FANSENSE", 8) == 0) {
            __atomic_fetch_add(&s_udp_received, 1, __ATOMIC_RELAXED);
        }
    }
}

void app_main()
{
    ESP_LOGI(TAG, "RESET_REASON=%d; native integer CSI, directed UDP capture", esp_reset_reason());
    /* Buffered UART writes avoid busy-waiting on hundreds of CSI bytes while
     * bursts of Wi-Fi measurements arrive. COM/UART is the capture interface.
     */
    if (!uart_is_driver_installed(CONFIG_ESP_CONSOLE_UART_NUM)) {
        ESP_ERROR_CHECK(uart_driver_install(CONFIG_ESP_CONSOLE_UART_NUM,
                                           2048, 16384, 0, NULL, 0));
    }
    uart_vfs_dev_use_driver(CONFIG_ESP_CONSOLE_UART_NUM);
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    /**
     * @brief This helper function configures Wi-Fi, as selected in menuconfig.
     *        Read "Establishing Wi-Fi Connection" section in esp-idf/examples/protocols/README.md
     *        for more information about this function.
     */
    fansense_wifi_connect();
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));

    wifi_csi_init();
    /* Directed UDP frames provide CSI without processing unrelated radio traffic. */
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(false));
    ESP_ERROR_CHECK(xTaskCreate(wifi_udp_receiver_task, "csi_udp", 4096,
                               NULL, 4, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}
