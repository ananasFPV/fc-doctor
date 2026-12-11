#include "health.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

/* Прапорець Betaflight -> (пояснення для пілота, критичність) */
static const struct { const char *flag; const char *ua; severity_t sev; } FLAGS[] = {
    {"NO_GYRO",          "Гіроскоп не знайдено",            SEV_FAIL},
    {"FAILSAFE",         "Failsafe активний",               SEV_FAIL},
    {"RXLOSS",           "Немає сигналу приймача",          SEV_FAIL},
    {"RX_FAILSAFE",      "Немає сигналу приймача",          SEV_FAIL},
    {"BADRX",            "Приймач: тумблер ARM увімкнено",  SEV_WARN},
    {"NOT_DISARMED",     "Тумблер ARM увімкнено",           SEV_WARN},
    {"BOXFAILSAFE",      "Failsafe увімкнено тумблером",    SEV_WARN},
    {"RUNAWAY",          "Спрацював захист runaway",        SEV_FAIL},
    {"CRASH",            "Виявлено краш",                   SEV_WARN},
    {"THROTTLE",         "Газ не на мінімумі",              SEV_WARN},
    {"ANGLE",            "Дрон нахилений",                  SEV_WARN},
    {"LOAD",             "Перевантаження CPU",              SEV_FAIL},
    {"CALIB",            "Калібрування не завершено",       SEV_WARN},
    {"CLI",              "Відкрито CLI (норма при тесті)",  SEV_OK},
    {"MSP",              "Підключено по MSP (норма)",       SEV_OK},
    {"RPMFILTER",        "RPM-фільтр: немає телеметрії ESC",SEV_FAIL},
    {"REBOOTREQ",        "Потрібне перезавантаження",       SEV_WARN},
    {"REBOOT_REQD",      "Потрібне перезавантаження",       SEV_WARN},
    {"DSHOTBITBANG",     "Помилка DShot bitbang",           SEV_FAIL},
    {"ACC_CALIB",        "Акселерометр не відкалібровано",  SEV_FAIL},
    {"MOTOR_PROTO",      "Не задано протокол моторів",      SEV_FAIL},
    {"GPS",              "GPS: мало супутників",            SEV_WARN},
};

static void add(health_report_t *r, const char *t, severity_t s)
{
    if (r->n >= HEALTH_MAX_ISSUES) return;
    for (int i = 0; i < r->n; i++) if (!strcmp(r->issues[i].text, t)) return;
    snprintf(r->issues[r->n].text, sizeof r->issues[0].text, "%s", t);
    r->issues[r->n].sev = s;
    if (s > r->verdict) r->verdict = s;
    r->n++;
}

static const char *find_line(const char *txt, const char *key)
{
    const char *p = strstr(txt, key);
    return p ? p + strlen(key) : NULL;
}

void health_from_cli_status(const char *t, health_report_t *r)
{
    const char *p;
    r->gyro_ok = true;
    if ((p = find_line(t, "CPU:")) || (p = find_line(t, "System Load:"))) {
        /* "CPU:2%" (BF 4.3+) або "System Load: 0.12" */
        r->cpu_load = strtof(p, NULL);
        if (r->cpu_load > 75.0f) add(r, "Високе навантаження CPU", SEV_WARN);
    }
    if (strstr(t, "GYRO=NONE") || strstr(t, "gyro: NONE")) { r->gyro_ok = false; add(r, "Гіроскоп не знайдено", SEV_FAIL); }
    if ((p = find_line(t, "Arming disable flags:"))) {
        char line[256]; size_t i = 0;
        while (*p && *p != '\n' && *p != '\r' && i < sizeof line - 1) line[i++] = *p++;
        line[i] = 0;
        for (char *tok = strtok(line, " "); tok; tok = strtok(NULL, " ")) {
            bool known = false;
            for (size_t k = 0; k < sizeof FLAGS / sizeof FLAGS[0]; k++)
                if (!strcmp(tok, FLAGS[k].flag)) {
                    known = true;
                    if (FLAGS[k].sev != SEV_OK) add(r, FLAGS[k].ua, FLAGS[k].sev);
                }
            if (!known && *tok) { char b[96]; snprintf(b, sizeof b, "Прапорець %s", tok); add(r, b, SEV_WARN); }
        }
    }
    if (strstr(t, "I2C Errors:") && !strstr(t, "I2C Errors: 0"))
        add(r, "Помилки шини I2C (баро/компас)", SEV_WARN);
}

void health_from_version(const char *v, health_report_t *r)
{
    /* "# Betaflight / STM32F405 (S405) 4.5.2 Jan  2 2025 / 12:00:00 (abc) MSP API: 1.46" */
    char fw[24] = "", mcu[24] = "", tgt[24] = "", ver[16] = "";
    if (sscanf(v, "# %23s / %23s %23s %15s", fw, mcu, tgt, ver) == 4) {
        snprintf(r->fw, sizeof r->fw, "%s %s", fw, ver);
        snprintf(r->board, sizeof r->board, "%s", mcu);
    }
}
