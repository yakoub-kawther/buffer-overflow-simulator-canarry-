#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#ifdef _WIN32
#include <signal.h>
/* On Windows abort() opens an error dialog and the program never ends.
 * This handler ends the program at once, with no dialog. */
static void on_abort(int sig)
{
    (void)sig;
    _exit(3);
}
#endif

#define SIZE 12
#define CANARY 0xDEADBEEF
#define ADDR(p) ((unsigned long)(uintptr_t)(p))

/* the canary sits right after the buffer in memory */
struct guarded_buf {
    char c[SIZE];
    unsigned int canary;
};

/* noinline: the function keeps its own return address */
__attribute__((noinline)) void copy_and_check(char *input)
{
    struct guarded_buf s;
    s.canary = CANARY;
    size_t needed = strlen(input) + 1;

    printf("[INFO] topic=string capacity=%d needed=%zu | %zu bytes for a %d bytes buffer\n",
           SIZE, needed, needed, SIZE);
    printf("[ADDR] name=c addr=0x%lx size=%d\n", ADDR(s.c), SIZE);
    printf("[ADDR] name=canary addr=0x%lx value=0x%08X\n", ADDR(&s.canary), s.canary);
    printf("[ADDR] name=ret value=0x%lx size=%zu\n",
           ADDR(__builtin_return_address(0)), sizeof(void *));
    fflush(stdout);

    strcpy(s.c, input);                /* no check: the bug */

    if (s.canary != CANARY) {
        printf("[OVERFLOW] old=0x%08X new=0x%08X written=%zu capacity=%d excess=%zu | canary changed\n",
               CANARY, s.canary, needed, SIZE, needed - SIZE);
        fflush(stdout);
        abort();                       /* canary changed: stop, never return */
    }
    else
        printf("[OK] written=%zu | canary intact\n", needed);
    fflush(stdout);
}

int main(int argc, char *argv[])
{
#ifdef _WIN32
    signal(SIGABRT, on_abort);
#endif

    if (argc != 2) {
        fprintf(stderr, "Usage: %s <text>\n", argv[0]);
        return 2;
    }

    copy_and_check(argv[1]);

    printf("[RETURN] status=ok | function returned normally\n");
    return 0;
}