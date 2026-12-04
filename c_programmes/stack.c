#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

#define CAP 5
#define CANARY 0xDEADBEEF
#define ADDR(p) ((unsigned long long)(uintptr_t)(p))

struct int_stack {
    int top;
    int data[CAP];
    unsigned int canary;
};

void push(struct int_stack *s, int value)
{
    s->top++;
    s->data[s->top] = value;
}

int pop(struct int_stack *s)
{
    int value = s->data[s->top];
    s->top--;
    return value;
}

int main(int argc, char *argv[])
{
    if (argc != 3 || atoi(argv[1]) < 0 || atoi(argv[2]) < 0) {
        fprintf(stderr, "Usage: %s <pushes> <pops> (both >= 0)\n", argv[0]);
        return 2;
    }

    int pushes = atoi(argv[1]);
    int pops = atoi(argv[2]);

    struct int_stack s;
    s.top = -1;
    s.canary = CANARY;

    for (int i = 0; i < CAP; i++)
        s.data[i] = 0;

    printf("[INFO] topic=stack capacity=%d pushes=%d pops=%d | stack of %d ints, empty at top=-1\n",
           CAP, pushes, pops, CAP);
    printf("[ADDR] name=top addr=0x%lx\n", ADDR(&s.top));
    printf("[ADDR] name=data addr=0x%lx\n", ADDR(&s.data[0]));
    printf("[ADDR] name=canary addr=0x%lx value=0x%08X\n", ADDR(&s.canary), s.canary);
    fflush(stdout);

    int overflow_reported = 0;
    int underflow_reported = 0;

    // Push values
    for (int i = 0; i < pushes; i++) {
        push(&s, i + 1);

        if (!overflow_reported && s.canary != CANARY) {
            printf("[OVERFLOW] push=%d index=%d old=0x%08X new=0x%08X | push on a full stack\n",
                   i + 1, s.top, CANARY, s.canary);
            fflush(stdout);
            overflow_reported = 1;
        }
    }

    /* the memory after the pushes: data[0], data[1], ... as it really is */
    const int *memory = s.data;
    int slots = s.top + 1 > CAP + 1 ? s.top + 1 : CAP + 1;
    printf("[INFO] after_push_top=%d values=", s.top);
    for (int i = 0; i < slots; i++)
        printf("%s%d", i ? "," : "", memory[i]);
    printf("\n");
    fflush(stdout);

    // Pop values
    for (int i = 0; i < pops; i++) {
        int was_empty = (s.top < 0);
        int index = s.top;
        int value = pop(&s);

        printf("[INFO] pop=%d index=%d value=%d empty=%d\n", i + 1, index, value, was_empty);

        if (was_empty && !underflow_reported) {
            printf("[UNDERFLOW] pop=%d index=%d value=%d | pop on an empty stack, read outside\n",
                   i + 1, index, value);
            underflow_reported = 1;
        }
        fflush(stdout);
    }

    printf("[INFO] final_top=%d\n", s.top);

    if (!overflow_reported && !underflow_reported)
        printf("[OK] top=%d | no overflow, no underflow\n", s.top);

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}