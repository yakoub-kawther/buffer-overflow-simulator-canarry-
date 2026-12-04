#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <stdint.h>

#define N 3
#define DATA_SIZE 8
#define ADDR(p) ((unsigned long long)(uintptr_t)(p))

struct node {
    char data[DATA_SIZE];
    struct node *next;
    struct node *prev;
};

/* print one node as it really is in memory */
static void print_node(int number, const struct node *n)
{
    const unsigned char *bytes = (const unsigned char *)n;

    printf("[ADDR] name=node%d addr=0x%lx next=0x%lx prev=0x%lx bytes=",
           number, ADDR(n), ADDR(n->next), ADDR(n->prev));
    for (size_t i = 0; i < sizeof(*n); i++)
        printf("%02X", bytes[i]);
    printf("\n");
}

int main(int argc, char *argv[])
{
    if (argc != 3 || atoi(argv[1]) < 1 || atoi(argv[1]) > N) {
        fprintf(stderr, "Usage: %s <node 1..%d> <text>\n", argv[0], N);
        return 2;
    }

    int target = atoi(argv[1]) - 1;
    char *text = argv[2];

    printf("[INFO] topic=list nodes=%d node_size=%zu data_size=%d next_at=%zu prev_at=%zu | list of %d nodes\n",
           N, sizeof(struct node), DATA_SIZE,
           offsetof(struct node, next), offsetof(struct node, prev), N);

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

    printf("[INFO] target=%d written=%zu capacity=%d | writing in the data of node %d\n",
           target + 1, strlen(text) + 1, DATA_SIZE, target + 1);
    fflush(stdout);

    // Vulnerability: no length check
    strcpy(nodes[target]->data, text);

    // Print the nodes after the copy
    for (int i = 0; i < N; i++)
        print_node(i + 1, nodes[i]);

    // Check pointer corruption
    int damaged = 0;

    for (int i = 0; i < N; i++) {
        if (nodes[i]->next != exp_next[i]) {
            printf("[OVERFLOW] node=%d field=next expected=0x%lx found=0x%lx | next pointer corrupted\n",
                   i + 1, ADDR(exp_next[i]), ADDR(nodes[i]->next));
            damaged = 1;
        }

        if (nodes[i]->prev != exp_prev[i]) {
            printf("[OVERFLOW] node=%d field=prev expected=0x%lx found=0x%lx | prev pointer corrupted\n",
                   i + 1, ADDR(exp_prev[i]), ADDR(nodes[i]->prev));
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
        printf("[LOST] way=end node=%d | the next of the last node is not NULL, a walk would never stop\n", N);

    if (forward < N)
        printf("[LOST] way=forward reach=%d total=%d | going forward from node1\n", forward, N);

    if (backward < N)
        printf("[LOST] way=backward reach=%d total=%d | going backward from the last node\n", backward, N);

    if (!damaged)
        printf("[OK] nodes=%d | all pointers intact\n", N);

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}