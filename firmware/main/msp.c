#include "msp.h"
#include <string.h>

enum { S_IDLE, S_M, S_DIR, S_V1_LEN, S_V1_CMD, S_V1_DATA, S_V1_CRC,
       S_V2_HDR, S_V2_DATA, S_V2_CRC };

uint8_t crc8_dvb_s2(uint8_t crc, uint8_t b)
{
    crc ^= b;
    for (int i = 0; i < 8; i++) crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0xD5) : (uint8_t)(crc << 1);
    return crc;
}

size_t msp_encode_v1(uint8_t *o, size_t cap, uint8_t cmd, const uint8_t *d, uint8_t len)
{
    if (cap < (size_t)len + 6) return 0;
    o[0] = '$'; o[1] = 'M'; o[2] = '<'; o[3] = len; o[4] = cmd;
    uint8_t x = len ^ cmd;
    for (uint8_t i = 0; i < len; i++) { o[5 + i] = d[i]; x ^= d[i]; }
    o[5 + len] = x;
    return (size_t)len + 6;
}

size_t msp_encode_v2(uint8_t *o, size_t cap, uint16_t cmd, const uint8_t *d, uint16_t len)
{
    if (cap < (size_t)len + 9) return 0;
    o[0] = '$'; o[1] = 'X'; o[2] = '<';
    o[3] = 0;                         /* flags */
    o[4] = cmd & 0xFF; o[5] = cmd >> 8;
    o[6] = len & 0xFF; o[7] = len >> 8;
    uint8_t c = 0;
    for (int i = 3; i < 8; i++) c = crc8_dvb_s2(c, o[i]);
    for (uint16_t i = 0; i < len; i++) { o[8 + i] = d[i]; c = crc8_dvb_s2(c, d[i]); }
    o[8 + len] = c;
    return (size_t)len + 9;
}

void msp_parser_init(msp_parser_t *p) { memset(p, 0, sizeof(*p)); }

msp_parse_result_t msp_parse_byte(msp_parser_t *p, uint8_t b)
{
    switch (p->state) {
    case S_IDLE: if (b == '$') p->state = S_M; break;
    case S_M:
        if (b == 'M') { p->f.version = 1; p->state = S_DIR; }
        else if (b == 'X') { p->f.version = 2; p->state = S_DIR; }
        else p->state = S_IDLE;
        break;
    case S_DIR:
        if (b != '<' && b != '>' && b != '!') { p->state = S_IDLE; break; }
        p->f.direction = (char)b;
        p->state = (p->f.version == 1) ? S_V1_LEN : S_V2_HDR;
        p->hdr_n = 0; p->crc = 0; p->idx = 0;
        break;
    case S_V1_LEN: p->f.len = b; p->crc = b; p->state = S_V1_CMD; break;
    case S_V1_CMD:
        p->f.cmd = b; p->crc ^= b;
        p->state = p->f.len ? S_V1_DATA : S_V1_CRC;
        break;
    case S_V1_DATA:
        p->f.payload[p->idx++] = b; p->crc ^= b;
        if (p->idx >= p->f.len) p->state = S_V1_CRC;
        break;
    case S_V1_CRC:
        p->state = S_IDLE;
        return (b == p->crc) ? MSP_PARSE_OK : MSP_PARSE_BAD_CRC;
    case S_V2_HDR:
        p->hdr[p->hdr_n++] = b; p->crc = crc8_dvb_s2(p->crc, b);
        if (p->hdr_n == 5) {
            p->f.cmd = (uint16_t)(p->hdr[1] | (p->hdr[2] << 8));
            p->f.len = (uint16_t)(p->hdr[3] | (p->hdr[4] << 8));
            if (p->f.len > MSP_MAX_PAYLOAD) { p->state = S_IDLE; return MSP_PARSE_BAD_CRC; }
            p->state = p->f.len ? S_V2_DATA : S_V2_CRC;
        }
        break;
    case S_V2_DATA:
        p->f.payload[p->idx++] = b; p->crc = crc8_dvb_s2(p->crc, b);
        if (p->idx >= p->f.len) p->state = S_V2_CRC;
        break;
    case S_V2_CRC:
        p->state = S_IDLE;
        return (b == p->crc) ? MSP_PARSE_OK : MSP_PARSE_BAD_CRC;
    }
    return MSP_PARSE_NEED_MORE;
}
