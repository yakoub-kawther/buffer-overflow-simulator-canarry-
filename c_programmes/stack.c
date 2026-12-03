
#include <stdio.h>
#include <stdlib.h>

#define CAP 5
#define CANARY 0xDEADBEEF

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
        printf("Usage: %s <pushes> <pops> (both >= 0)\n", argv[0]);
        return 2;
    }

    int pushes = atoi(argv[1]);
    int pops = atoi(argv[2]);

    struct int_stack s;
    s.top = -1;
    s.canary = CANARY;

    for (int i = 0; i < CAP; i++)
        s.data[i] = 0;

    printf("[INFO] stack of %d ints (valid index 0..%d), empty at top=-1\n", CAP, CAP - 1);
    printf("[ADDR] data[0] = %p\n", (void *)&s.data[0]);
    printf("[ADDR] canary  = %p (value 0x%08X)\n", (void *)&s.canary, s.canary);
    printf("[INFO] %d pushes then %d pops\n", pushes, pops);

    int overflow_reported = 0;
    int underflow_reported = 0;

    // Push values
    for (int i = 0; i < pushes; i++) {
        push(&s, i + 1);

        if (!overflow_reported && s.canary != CANARY) {
            printf("[OVERFLOW] push #%d on a full stack wrote data[%d], canary changed 0x%08X -> 0x%08X\n",
                   i + 1, s.top, CANARY, s.canary);
            overflow_reported = 1;
        }
    }

    printf("[INFO] after the pushes: top=%d\n", s.top);

    // Pop values
    for (int i = 0; i < pops; i++) {
        int was_empty = (s.top < 0);
        int value = pop(&s);

        if (was_empty && !underflow_reported) {
            printf("[UNDERFLOW] pop #%d on an empty stack: read data[%d], outside the stack, got %d\n",
                   i + 1, s.top + 1, value);
            underflow_reported = 1;
        }
    }

    if (!overflow_reported && !underflow_reported)
        printf("[OK] no overflow, no underflow, final top=%d\n", s.top);

    printf("[RETURN] ok\n");
    return 0;
}
