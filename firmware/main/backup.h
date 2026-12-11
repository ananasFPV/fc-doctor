/* Бекап і відновлення конфігурації через CLI `diff all`.
 * Файл зберігається на microSD як /backups/<UID плати>/<дата>.txt і
 * відновлюється построковим надсиланням у CLI з перевіркою відповіді. */
#pragma once
#include <stddef.h>
#include <stdbool.h>

typedef bool (*cli_send_fn)(const char *line, char *reply, size_t reply_cap, void *ctx);

/* Повертає кількість застосованих рядків або -номер рядка з помилкою. */
int backup_restore(const char *diff_text, cli_send_fn send, void *ctx);
/* Чи є рядок значущою командою (не коментар, не порожній, не `save`/`batch`). */
bool backup_line_is_command(const char *line);
