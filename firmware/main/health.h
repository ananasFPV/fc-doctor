/* Аналіз відповіді CLI-команди `status` Betaflight -> вердикт "готовий / не готовий".
 * Беремо текст із CLI, а не бітові прапорці MSP, бо назви прапорців
 * не залежать від версії прошивки (їхній порядок у MSP між версіями змінюється). */
#pragma once
#include <stdbool.h>
#include <stddef.h>

#define HEALTH_MAX_ISSUES 16

typedef enum { SEV_OK = 0, SEV_WARN = 1, SEV_FAIL = 2 } severity_t;

typedef struct {
    char       text[96];   /* повідомлення українською для екрана */
    severity_t sev;
} health_issue_t;

typedef struct {
    char           board[24];
    char           fw[40];
    float          cpu_load;
    bool           gyro_ok;
    int            n;
    health_issue_t issues[HEALTH_MAX_ISSUES];
    severity_t     verdict;
} health_report_t;

void health_from_cli_status(const char *status_text, health_report_t *r);
void health_from_version(const char *version_line, health_report_t *r);
