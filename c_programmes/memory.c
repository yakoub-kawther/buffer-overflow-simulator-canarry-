#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* Usage: ./memory <ram|disk|flash> <bytes>
 * ram   : two real heap blocks, too many bytes are written in the first one.
 * disk  : a virtual disk (a temporary file) of 8 blocks.
 * flash : a virtual fake flash drive: it claims 16 blocks but really has 8.
 * Your real disk and USB drives are never touched. */

#define BLOCK 8              /* bytes per block */
#define RAM_BLOCK 16         /* bytes asked from malloc */
#define REAL (8 * BLOCK)     /* real size of the virtual devices */
#define CLAIMED (16 * BLOCK) /* size the fake flash drive claims */
#define ADDR(p) ((unsigned long)(uintptr_t)(p))

static void print_bytes(const char *when, const unsigned char *bytes, size_t n)
{
    printf("[INFO] %s=", when);
    for (size_t i = 0; i < n; i++)
        printf("%02X", bytes[i]);
    printf("\n");
    fflush(stdout);
}

/* ---------------------------------------------------------------- RAM */
static void test_ram(int count)
{
    unsigned char *a = malloc(RAM_BLOCK);
    unsigned char *b = malloc(RAM_BLOCK);
    if (a == NULL || b == NULL)
        exit(1);
    memset(a, 0, RAM_BLOCK);
    memcpy(b, "SECRET-DATA-OK!", RAM_BLOCK);

    size_t distance = (size_t)(b - a);        /* where the second block really starts */
    size_t shown = distance + RAM_BLOCK;
    if ((size_t)count > shown)
        count = (int)shown;

    printf("[INFO] topic=memory device=ram block=%d size=%d second_at=%zu written=%d | two heap blocks\n",
           BLOCK, RAM_BLOCK, distance, count);
    printf("[ADDR] name=a addr=0x%lx\n", ADDR(a));
    printf("[ADDR] name=b addr=0x%lx\n", ADDR(b));
    print_bytes("before", a, shown);

    for (int i = 0; i < count; i++)
        ((volatile unsigned char *)a)[i] = 'A';   /* no check: the bug */

    print_bytes("after", a, shown);
    if (count > RAM_BLOCK)
        printf("[OVERFLOW] excess=%d | wrote past the first block\n", count - RAM_BLOCK);
    else
        printf("[OK] written=%d | inside the block\n", count);
    fflush(stdout);

    free(a);      /* if the heap bookkeeping is damaged, the program stops here */
    free(b);
}

/* ---------------------------------------------------------------- virtual drives */
static void read_drive(FILE *drive, unsigned char *out)
{
    rewind(drive);
    if (fread(out, 1, REAL, drive) != REAL)
        exit(1);
}

static void test_drive(int flash, int count)
{
    unsigned char image[REAL], memory[REAL];
    FILE *drive = tmpfile();                  /* the virtual device */
    if (drive == NULL)
        exit(1);

    /* what is already on the device */
    memset(image, 0, REAL);
    if (flash) {
        memcpy(image, "PHOTOS-OF-2026!", 16);             /* blocks 0-1 */
    } else {
        memcpy(image + 16, "BANK-ACCOUNTS!!", 16);        /* file B: blocks 2-3 */
    }
    if (fwrite(image, 1, REAL, drive) != REAL)
        exit(1);

    int start = flash ? 16 : 0;               /* where the new file is written */
    int limit = flash ? CLAIMED : REAL;       /* where the device says "full" */

    printf("[INFO] topic=memory device=%s block=%d real=%d claimed=%d start=%d written=%d | virtual device\n",
           flash ? "flash" : "disk", BLOCK, REAL, limit, start, count);
    read_drive(drive, memory);
    print_bytes("before", memory, REAL);

    int refused = 0;
    for (int i = 0; i < count; i++) {
        int address = start + i;
        if (address >= limit) {               /* the only check: the announced size */
            refused = count - i;
            break;
        }
        fseek(drive, address % REAL, SEEK_SET);  /* a fake drive wraps around */
        fputc('A', drive);
    }
    fflush(drive);

    read_drive(drive, memory);
    print_bytes("after", memory, REAL);

    int excess = flash ? start + count - REAL : count - 16;   /* file A owns 16 bytes */
    if (refused > 0)
        printf("[WARNING] refused=%d | device full\n", refused);
    if (excess > 0)
        printf("[OVERFLOW] excess=%d | wrote past the space it has\n", excess);
    else
        printf("[OK] written=%d | inside the space\n", count);
    fclose(drive);
}

int main(int argc, char *argv[])
{
    if (argc != 3 || atoi(argv[2]) < 0) {
        fprintf(stderr, "Usage: %s <ram|disk|flash> <bytes>\n", argv[0]);
        return 2;
    }
    int count = atoi(argv[2]);

    if (strcmp(argv[1], "ram") == 0)
        test_ram(count);
    else if (strcmp(argv[1], "disk") == 0)
        test_drive(0, count);
    else if (strcmp(argv[1], "flash") == 0)
        test_drive(1, count);
    else {
        fprintf(stderr, "Unknown device\n");
        return 2;
    }

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}
