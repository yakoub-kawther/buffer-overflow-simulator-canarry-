
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>

#define N 3
#define DATA_SIZE 8

struct node {
    char data[DATA_SIZE];
    struct node *next;
    struct node *prev;
};

int main(int argc, char *argv[])
{
    if (argc != 3 || atoi(argv[1]) < 1 || atoi(argv[1]) > N) {
        printf("Usage: %s <node 1..%d> <text>\n", argv[0], N);
        return 2;
    }

    int target = atoi(argv[1]) - 1;
    char *text = argv[2];

    printf("[INFO] list of %d nodes, node size=%zu bytes: data=%d bytes, next at +%zu, prev at +%zu\n",
           N, sizeof(struct node), DATA_SIZE,
           offsetof(struct node, next), offsetof(struct node, prev));

    struct node *nodes[N];
    struct node *exp_next[N], *exp_prev[N];

    // Create nodes
    for (int i = 0; i < N; i++) {
        nodes[i] = malloc(sizeof(struct node));
        snprintf(nodes[i]->data, DATA_SIZE, "node%d", i + 1);
    }

    // Connect nodes and save original pointers
    for (int i = 0; i < N; i++) {
        nodes[i]->next = (i < N - 1) ? nodes[i + 1] : NULL;
        nodes[i]->prev = (i > 0) ? nodes[i - 1] : NULL;

        exp_next[i] = nodes[i]->next;
        exp_prev[i] = nodes[i]->prev;
    }

    // Print addresses
    for (int i = 0; i < N; i++) {
        printf("[ADDR] node%d = %p  next at %p  prev at %p\n",
               i + 1, (void *)nodes[i],
               (void *)&nodes[i]->next, (void *)&nodes[i]->prev);
    }

    printf("[INFO] writing %zu bytes in the data of node %d (capacity %d)\n",
           strlen(text) + 1, target + 1, DATA_SIZE);

    // Vulnerability: no length check
    strcpy(nodes[target]->data, text);

    // Check pointer corruption
    int damaged = 0;

    for (int i = 0; i < N; i++) {
        if (nodes[i]->next != exp_next[i]) {
            printf("[OVERFLOW] node%d next pointer corrupted: expected %p, found %p\n",
                   i + 1, (void *)exp_next[i], (void *)nodes[i]->next);
            damaged = 1;
        }

        if (nodes[i]->prev != exp_prev[i]) {
            printf("[OVERFLOW] node%d prev pointer corrupted: expected %p, found %p\n",
                   i + 1, (void *)exp_prev[i], (void *)nodes[i]->prev);
            damaged = 1;
        }
    }

    // Check forward and backward links
    int forward = N;
    int backward = N;

    for (int i = 0; i < N - 1; i++) {
        if (nodes[i]->next != exp_next[i]) {
            forward = i + 1;
            break;
        }
    }

    for (int i = N - 1; i > 0; i--) {
        if (nodes[i]->prev != exp_prev[i]) {
            backward = N - i;
            break;
        }
    }

    if (nodes[N - 1]->next != NULL)
        printf("[LOST] the end of the list is broken: next of node%d is not NULL, a walk would never stop\n", N);

    if (forward < N)
        printf("[LOST] going forward from node1 we reach only %d of %d nodes (node%d and after are lost)\n",
               forward, N, forward + 1);

    if (backward < N)
        printf("[LOST] going backward from node%d we reach only %d of %d nodes\n",
               N, backward, N);

    if (!damaged)
        printf("[OK] all pointers intact, all %d nodes reachable\n", N);

    printf("[RETURN] ok\n");
    return 0;
}
