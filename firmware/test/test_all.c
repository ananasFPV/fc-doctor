#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../main/msp.h"
#include "../main/health.h"
#include "../main/backup.h"

static int feed(msp_parser_t *p, const uint8_t *b, size_t n)
{
    int r = 0;
    for (size_t i = 0; i < n; i++) { r = msp_parse_byte(p, b[i]); if (r) return r; }
    return r;
}

static void test_msp(void)
{
    uint8_t buf[64];
    /* відомий кадр: запит MSP_API_VERSION v1 = 24 4D 3C 00 01 01 */
    size_t n = msp_encode_v1(buf, sizeof buf, MSP_API_VERSION, NULL, 0);
    const uint8_t ref[] = {0x24, 0x4D, 0x3C, 0x00, 0x01, 0x01};
    assert(n == 6 && !memcmp(buf, ref, 6));
    /* відповідь v1 від FC: API 1.46 */
    uint8_t resp[] = {'$', 'M', '>', 3, 1, 0, 1, 46, 0};
    resp[8] = 3 ^ 1 ^ 0 ^ 1 ^ 46;
    msp_parser_t p; msp_parser_init(&p);
    assert(feed(&p, resp, sizeof resp) == MSP_PARSE_OK);
    assert(p.f.cmd == 1 && p.f.len == 3 && p.f.payload[2] == 46 && p.f.direction == '>');
    /* v2: кодуємо й розбираємо назад, з корупцією CRC */
    uint8_t data[] = {1, 2, 3, 4, 5};
    n = msp_encode_v2(buf, sizeof buf, 0x1234, data, 5);
    buf[2] = '>';
    msp_parser_init(&p);
    assert(feed(&p, buf, n) == MSP_PARSE_OK && p.f.cmd == 0x1234 && p.f.len == 5);
    buf[9] ^= 0xFF;
    msp_parser_init(&p);
    assert(feed(&p, buf, n) == MSP_PARSE_BAD_CRC);
    /* CRC8 DVB-S2 контрольне значення для "123456789" = 0xBC */
    uint8_t c = 0; for (const char *s = "123456789"; *s; s++) c = crc8_dvb_s2(c, (uint8_t)*s);
    assert(c == 0xBC);
    puts("msp: ok");
}

static void test_health(void)
{
    const char *st =
        "MCU F405 Clock=168MHz, Vref=3.31V, Core temp=38degC\n"
        "Stack size: 2048, Stack address: 0x2001fff0\n"
        "Configuration: CONFIGURED, size: 3632, max available: 16384\n"
        "Devices detected: SPI:1, I2C:1\n"
        "Gyros detected: gyro 1 locked dma\n"
        "I2C Errors: 3\n"
        "CPU:4%, cycle time: 125, GYRO rate: 8000, RX rate: 500, System rate: 9\n"
        "Arming disable flags: RXLOSS CLI MSP\n";
    health_report_t r = {0};
    health_from_cli_status(st, &r);
    assert(r.verdict == SEV_FAIL);
    assert(r.n == 2);   /* RXLOSS + I2C, CLI/MSP ігноруються */
    health_report_t r2 = {0};
    health_from_cli_status("CPU:3%\nI2C Errors: 0\nArming disable flags: CLI\n", &r2);
    assert(r2.verdict == SEV_OK && r2.n == 0);
    health_from_version("# Betaflight / STM32F405 (S405) 4.5.2 Jan  2 2025 / 12:00:00 (abc) MSP API: 1.46", &r2);
    assert(!strcmp(r2.fw, "Betaflight 4.5.2"));
    for (int i = 0; i < r.n; i++) printf("  [%d] %s\n", r.issues[i].sev, r.issues[i].text);
    puts("health: ok");
}

static int sent;
static bool fake_send(const char *l, char *reply, size_t cap, void *ctx)
{
    (void)ctx; sent++;
    snprintf(reply, cap, strstr(l, "bogus") ? "###ERROR: bogus###" : "# ok");
    return true;
}

static void test_backup(void)
{
    const char *diff = "# diff all\n\n# version\n# Betaflight 4.5.2\nbatch start\n"
                       "feature -AIRMODE\nset motor_pwm_protocol = DSHOT600\nserial 1 64 115200 57600 0 115200\nsave\n";
    sent = 0;
    int n = backup_restore(diff, fake_send, NULL);
    assert(n == 3);          /* три значущі рядки */
    assert(sent == 3 + 3);   /* + batch start, batch end, save */
    n = backup_restore("set a = 1\nbogus cmd\n", fake_send, NULL);
    assert(n == -2);
    puts("backup: ok");
}

int main(void) { test_msp(); test_health(); test_backup(); puts("ALL TESTS PASSED"); return 0; }
