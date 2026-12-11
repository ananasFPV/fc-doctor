#include "backup.h"
#include <string.h>
#include <ctype.h>

bool backup_line_is_command(const char *l)
{
    while (*l == ' ' || *l == '\t') l++;
    if (!*l || *l == '#' || *l == '\r' || *l == '\n') return false;
    if (!strncmp(l, "save", 4) || !strncmp(l, "batch", 5) || !strncmp(l, "defaults", 8)) return false;
    return true;
}

int backup_restore(const char *t, cli_send_fn send, void *ctx)
{
    char line[256], reply[256];
    int applied = 0, ln = 0;
    if (!send("batch start", reply, sizeof reply, ctx)) return -1;
    while (*t) {
        size_t i = 0;
        while (*t && *t != '\n' && i < sizeof line - 1) { if (*t != '\r') line[i++] = *t; t++; }
        if (*t == '\n') t++;
        line[i] = 0; ln++;
        if (!backup_line_is_command(line)) continue;
        if (!send(line, reply, sizeof reply, ctx) || strstr(reply, "###ERROR") || strstr(reply, "Invalid"))
            return -ln;
        applied++;
    }
    if (!send("batch end", reply, sizeof reply, ctx)) return -ln;
    send("save", reply, sizeof reply, ctx);    /* FC перезавантажиться */
    return applied;
}
