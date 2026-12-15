/* SPDX-License-Identifier: Apache-2.0 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "protocol_examples_common.h"
#include "wifi_link.h"

static const char *TAG = "fansense_wifi";
static EventGroupHandle_t s_events;
static unsigned s_retries;
#define CONNECTED_BIT BIT0
#define FAILED_BIT BIT1

static void connection_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        ESP_ERROR_CHECK(esp_wifi_connect());
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *event = data;
        xEventGroupClearBits(s_events, CONNECTED_BIT);
        ESP_LOGW(TAG, "Disconnected reason=%u retry=%u", event->reason, ++s_retries);
        if (s_retries <= 10) {
            ESP_ERROR_CHECK(esp_wifi_connect());
        } else {
            xEventGroupSetBits(s_events, FAILED_BIT);
        }
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *event = data;
        s_retries = 0;
        ESP_LOGI(TAG, "Connected; IPv4=" IPSTR " gateway=" IPSTR,
                 IP2STR(&event->ip_info.ip), IP2STR(&event->ip_info.gw));
        xEventGroupSetBits(s_events, CONNECTED_BIT);
    }
}

void fansense_wifi_connect(void)
{
    s_events = xEventGroupCreate();
    ESP_ERROR_CHECK(s_events ? ESP_OK : ESP_ERR_NO_MEM);
    ESP_ERROR_CHECK(esp_netif_create_default_wifi_sta() ? ESP_OK : ESP_ERR_NO_MEM);
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));

    /* IDF 5.5.6 rejects GN-only. Keep the supported BGN bitmap. Controlled
     * downlink traffic comes from the laptop rather than router CPU pings.
     */
    ESP_ERROR_CHECK(esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
    uint8_t actual_protocol = 0;
    ESP_ERROR_CHECK(esp_wifi_get_protocol(WIFI_IF_STA, &actual_protocol));
    ESP_LOGI(TAG, "Station protocol bitmap=0x%02x; request TX rate=OFDM 6Mbps", actual_protocol);
    /* This API must be called between esp_wifi_init and esp_wifi_start. */
    ESP_ERROR_CHECK(esp_wifi_config_80211_tx_rate(WIFI_IF_STA, WIFI_PHY_RATE_6M));
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW_HT20));
    wifi_config_t config = {.sta = {
        .ssid = CONFIG_EXAMPLE_WIFI_SSID,
        .password = CONFIG_EXAMPLE_WIFI_PASSWORD,
        /* Keep collection on the intended room AP when multiple radios share
         * the SSID. Scan all channels so router channel changes still work.
         */
        .bssid_set = true,
        .bssid = {0x0c, 0xef, 0x15, 0xfc, 0xd8, 0x2e},
        .scan_method = WIFI_ALL_CHANNEL_SCAN,
        .sort_method = WIFI_CONNECT_AP_BY_SIGNAL,
        .threshold.authmode = EXAMPLE_WIFI_SCAN_AUTH_MODE_THRESHOLD,
    }};
    ESP_LOGI(TAG, "Connecting only to room AP=" MACSTR, MAC2STR(config.sta.bssid));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, connection_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, connection_event, NULL));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    EventBits_t result = xEventGroupWaitBits(s_events, CONNECTED_BIT | FAILED_BIT,
                                            pdFALSE, pdFALSE, pdMS_TO_TICKS(45000));
    if (!(result & CONNECTED_BIT)) {
        ESP_LOGE(TAG, "No connection within 45s; check the configured SSID and room AP=" MACSTR,
                 MAC2STR(config.sta.bssid));
        ESP_ERROR_CHECK(ESP_ERR_TIMEOUT);
    }
}
