/* MSP v1/v2 (MultiWii Serial Protocol) — кодування/розбір кадрів.
 * Протокол, яким Betaflight / INAV / Configurator говорять з польотником через USB VCP. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

enum {
    MSP_API_VERSION = 1, MSP_FC_VARIANT = 2, MSP_FC_VERSION = 3, MSP_BOARD_INFO = 4,
    MSP_REBOOT = 68, MSP_STATUS = 101, MSP_RAW_IMU = 102, MSP_MOTOR = 104, MSP_RC = 105,
    MSP_ANALOG = 110, MSP_BATTERY_STATE = 130, MSP_STATUS_EX = 150, MSP_SET_MOTOR = 214,
};

#define MSP_MAX_PAYLOAD 512

typedef struct {
    uint8_t  version;      /* 1 або 2 */
    char     direction;    /* '<' запит до FC, '>' відповідь, '!' помилка */
    uint16_t cmd;
    uint16_t len;
    uint8_t  payload[MSP_MAX_PAYLOAD];
} msp_frame_t;

typedef enum { MSP_PARSE_NEED_MORE = 0, MSP_PARSE_OK = 1, MSP_PARSE_BAD_CRC = -1 } msp_parse_result_t;

typedef struct {
    int      state;
    msp_frame_t f;
    uint16_t idx;
    uint8_t  crc;
    uint8_t  hdr[5];
    uint8_t  hdr_n;
} msp_parser_t;

uint8_t crc8_dvb_s2(uint8_t crc, uint8_t b);
size_t  msp_encode_v1(uint8_t *out, size_t cap, uint8_t cmd, const uint8_t *data, uint8_t len);
size_t  msp_encode_v2(uint8_t *out, size_t cap, uint16_t cmd, const uint8_t *data, uint16_t len);
void    msp_parser_init(msp_parser_t *p);
msp_parse_result_t msp_parse_byte(msp_parser_t *p, uint8_t b);
