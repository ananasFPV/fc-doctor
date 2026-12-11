/* FC Doctor — головний модуль (ESP-IDF 5.x, ESP32-S3).
 * КАРКАС: архітектура задач і потік роботи. Протокольні модулі (msp.c, health.c,
 * backup.c) вже покриті тестами на ПК: див. test/test_all.c.
 *
 * Потік кнопки TEST:
 *   1. USB host бачить пристрій. VID:PID 0483:5740 (STM32 VCP) -> CDC-ACM;
 *      0483:DF11 -> плата вже у DFU.
 *   2. MSP: API_VERSION, FC_VARIANT, FC_VERSION, BOARD_INFO -> ідентифікація.
 *   3. CLI '#', 'version', 'status' -> health_from_cli_status() -> вердикт.
 *   4. MSP_RAW_IMU 2 с: шум гіро в спокої (вібро/битий гіроскоп), MSP_RC: живий приймач.
 *   5. Опційно: тест моторів MSP_SET_MOTOR 5 % по черзі (лише без пропелерів, підтвердження OK).
 *   6. 'diff all' -> /sd/backups/<uid>/<дата>.txt (автобекап при кожному підключенні).
 *   7. Екран: зелений «ГОТОВИЙ» / жовтий / червоний + список проблем українською.
 */
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_log.h"
#include "usb/usb_host.h"
#include "usb/cdc_acm_host.h"
#include "msp.h"
#include "health.h"
#include "backup.h"

static const char *TAG = "fcdoc";

#define VID_STM 0x0483
#define PID_VCP 0x5740
#define PID_DFU 0xDF11

typedef enum { EV_BTN_TEST, EV_BTN_OK, EV_BTN_LEFT, EV_BTN_RIGHT, EV_USB_ATTACH, EV_USB_DETACH } ev_t;
static QueueHandle_t q_ev;

static void usb_lib_task(void *arg)
{
    while (1) {
        uint32_t flags;
        usb_host_lib_handle_events(portMAX_DELAY, &flags);
    }
}

static bool rx_cb(const uint8_t *data, size_t len, void *arg)
{
    msp_parser_t *p = arg;
    for (size_t i = 0; i < len; i++)
        if (msp_parse_byte(p, data[i]) == MSP_PARSE_OK) {
            /* TODO: передати кадр у чергу відповідей */
        }
    return true;
}

static void run_health_check(cdc_acm_dev_hdl_t dev)
{
    uint8_t tx[16];
    size_t n = msp_encode_v1(tx, sizeof tx, MSP_FC_VARIANT, NULL, 0);
    cdc_acm_host_data_tx_blocking(dev, tx, n, 200);
    /* TODO: дочекатися відповіді, потім CLI 'status' і розбір */
    health_report_t rep = {0};
    /* health_from_cli_status(cli_text, &rep); ui_show_report(&rep); */
    (void)rep;
}

void app_main(void)
{
    q_ev = xQueueCreate(16, sizeof(ev_t));
    const usb_host_config_t host_cfg = { .intr_flags = ESP_INTR_FLAG_LEVEL1 };
    ESP_ERROR_CHECK(usb_host_install(&host_cfg));
    xTaskCreate(usb_lib_task, "usb_lib", 4096, NULL, 10, NULL);
    ESP_ERROR_CHECK(cdc_acm_host_install(NULL));
    /* TODO: ui_init() (ST7789 через esp_lcd + LVGL), buttons_init(), sd_init(), power_init() (INA219, TPS2553) */
    ESP_LOGI(TAG, "FC Doctor ready");

    static msp_parser_t parser;
    while (1) {
        cdc_acm_dev_hdl_t dev = NULL;
        const cdc_acm_host_device_config_t cfg = {
            .connection_timeout_ms = 1000, .out_buffer_size = 512, .in_buffer_size = 512,
            .event_cb = NULL, .data_cb = rx_cb, .user_arg = &parser,
        };
        if (cdc_acm_host_open(VID_STM, PID_VCP, 0, &cfg, &dev) == ESP_OK) {
            msp_parser_init(&parser);
            run_health_check(dev);
            /* чекати відключення / кнопки */
        }
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
