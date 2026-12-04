#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

#define SIZE 5
#define CANARY 0xDEADBEEF
#define ADDR(p) ((unsigned long long)(uintptr_t)(p))

/* the canary sits right after the array in memory */
struct guarded_array {
    int arr[SIZE];
    unsigned int canary;
};

/* Usage: ./array <count>   (fills count elements: arr[0]=1, arr[1]=2, ...) */

int main(int argc, char *argv[])
{
    if (argc != 2 || atoi(argv[1]) < 0) {
        fprintf(stderr, "Usage: %s <count>   (count >= 0)\n", argv[0]);
        return 2;
    }

    int count = atoi(argv[1]);

    struct guarded_array s;
    s.canary = CANARY;
    for (int i = 0; i < SIZE; i++)
        s.arr[i] = 0;

    printf("[INFO] topic=array capacity=%d elem_size=%zu bytes=%zu count=%d | filling %d elements in an array of %d\n",
           SIZE, sizeof(int), sizeof(s.arr), count, count, SIZE);
    printf("[ADDR] name=arr_first addr=0x%lx\n", ADDR(&s.arr[0]));
    printf("[ADDR] name=arr_last addr=0x%lx\n", ADDR(&s.arr[SIZE - 1]));
    printf("[ADDR] name=canary addr=0x%lx value=0x%08X\n", ADDR(&s.canary), s.canary);
    fflush(stdout);

    int reported = 0;
    for (int i = 0; i < count; i++) {
        s.arr[i] = i + 1;              /* no check: the bug */

        if (!reported && s.canary != CANARY) {
            printf("[OVERFLOW] index=%d addr=0x%lx old=0x%08X new=0x%08X | canary changed at arr[%d]\n",
                   i, ADDR(&s.arr[i]), CANARY, s.canary, i);
            fflush(stdout);
            reported = 1;
        }
    }

    if (!reported)
        printf("[OK] written=%d | canary intact\n", count);

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}