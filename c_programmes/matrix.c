#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

#define ROWS 3
#define COLS 3
#define CANARY 0xDEADBEEF
#define ADDR(p) ((unsigned long long)(uintptr_t)(p))

/* the canary sits right after the matrix in memory */
struct guarded_matrix {
    int m[ROWS][COLS];
    unsigned int canary;
};

/* Usage: ./matrix <rows> <cols>   (fills rows x cols cells: 1, 2, 3, ...) */

int main(int argc, char *argv[])
{
    if (argc != 3 || atoi(argv[1]) < 0 || atoi(argv[2]) < 0) {
        fprintf(stderr, "Usage: %s <rows> <cols>   (both >= 0)\n", argv[0]);
        return 2;
    }

    int rows = atoi(argv[1]);
    int cols = atoi(argv[2]);

    struct guarded_matrix s;
    s.canary = CANARY;
    int *p = &s.m[0][0];               /* the matrix is one block of memory */
    for (int i = 0; i < ROWS * COLS; i++)
        p[i] = 0;

    printf("[INFO] topic=matrix rows=%d cols=%d elem_size=%zu bytes=%zu fill_rows=%d fill_cols=%d | cell m[r][c] is at offset r*%d+c\n",
           ROWS, COLS, sizeof(int), sizeof(s.m), rows, cols, COLS);
    printf("[ADDR] name=m_first addr=0x%lx\n", ADDR(&p[0]));
    printf("[ADDR] name=canary addr=0x%lx value=0x%08X\n", ADDR(&s.canary), s.canary);
    fflush(stdout);

    int overflow_reported = 0, warning_reported = 0, k = 1;

    for (int r = 0; r < rows; r++) {
        for (int c = 0; c < cols; c++) {
            int offset = r * COLS + c;
            p[offset] = k++;           /* no check: the bug */

            if (!overflow_reported && s.canary != CANARY) {
                printf("[OVERFLOW] row=%d col=%d offset=%d addr=0x%lx old=0x%08X new=0x%08X | canary changed\n",
                       r, c, offset, ADDR(&p[offset]), CANARY, s.canary);
                fflush(stdout);
                overflow_reported = 1;
            }
            else if (!warning_reported && c >= COLS && offset < ROWS * COLS) {
                printf("[WARNING] row=%d col=%d lands_row=%d lands_col=%d | m[%d][%d] does not exist, it wrote in m[%d][%d]\n",
                       r, c, offset / COLS, offset % COLS, r, c, offset / COLS, offset % COLS);
                fflush(stdout);
                warning_reported = 1;
            }
        }
    }

    if (!overflow_reported && !warning_reported)
        printf("[OK] rows=%d cols=%d | canary intact\n", rows, cols);

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}