#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>



/* Signed addition overflow */
int my_add_overflow(int a, int b, int *r)
{
    if (b > 0 && a > INT_MAX - b) return 1;  // a= 90 , b=20 , max = 100 , 100 - 20 < 90 -> overflow 
    if (b < 0 && a < INT_MIN - b) return 1;  // a = -90 , b=-20 , min -100 , -100 + -20 = -120 < 90 -> overflow

    *r = a + b;
    return 0;
}

/* Signed subtraction overflow */
int my_sub_overflow(int a, int b, int *r)
{
    if (b < 0 && a > INT_MAX + b) return 1;
    if (b > 0 && a < INT_MIN + b) return 1;

    *r = a - b;
    return 0;
}

/* Signed multiplication overflow */
int my_mul_overflow(int a, int b, int *r)
{
    if (a == 0 || b == 0) {
        *r = 0;
        return 0;
    }

    if (a == -1 && b == INT_MIN) return 1;
    if (b == -1 && a == INT_MIN) return 1;

    if (a > 0) {
        if (b > 0 && a > INT_MAX / b) return 1;
        if (b < 0 && b < INT_MIN / a) return 1;
    }
    else {
        if (b > 0 && a < INT_MIN / b) return 1;
        if (b < 0 && a < INT_MAX / b) return 1;
    }

    *r = a * b;
    return 0;
}

/* Unsigned addition overflow */
int my_unsigned_add(unsigned int a, unsigned int b, unsigned int *r)
{
    *r = a + b;
    return *r < a; // if r smaller than b , there is a warp , so its an overflow 
}

/* Unsigned subtraction overflow */
int my_unsigned_sub(unsigned int a, unsigned int b, unsigned int *r)
{
    *r = a - b;
    return a < b;   // underflow 
}

/* Unsigned multiplication overflow */
int my_unsigned_mul(unsigned int a, unsigned int b, unsigned int *r)
{
    if (b != 0 && a > UINT_MAX / b)
        return 1;

    *r = a * b;
    return 0;
}

void test_signed(int a, char op, int b)
{
    int r = 0, overflow;
    long long real;

    printf("[INFO] topic=integer type=signed bits=32 min=%d max=%d | signed int, %zu bytes\n",
           INT_MIN, INT_MAX, sizeof(int));

    if (op == '+') {
        overflow = my_add_overflow(a, b, &r);
        real = (long long)a + b;
        if (overflow) r = (int)((unsigned int)a + (unsigned int)b);   /* value the computer stores */
    }
    else if (op == '-') {
        overflow = my_sub_overflow(a, b, &r);
        real = (long long)a - b;
        if (overflow) r = (int)((unsigned int)a - (unsigned int)b);
    }
    else {
        overflow = my_mul_overflow(a, b, &r);
        real = (long long)a * b;
        if (overflow) r = (int)((unsigned int)a * (unsigned int)b);
    }

    printf("[INFO] a=%d op=%c b=%d real=%lld | %d %c %d\n", a, op, b, real, a, op, b);

    if (overflow)
        printf("[OVERFLOW] stored=%d | signed overflow, the result wrapped around\n", r);
    else
        printf("[OK] result=%d | the result fits\n", r);
}

void test_unsigned(unsigned int a, char op, unsigned int b)
{
    unsigned int r = 0;
    int overflow;
    char real[32];

    printf("[INFO] topic=integer type=unsigned bits=32 min=0 max=%u | unsigned int, %zu bytes\n",
           UINT_MAX, sizeof(unsigned int));

    if (op == '+') {
        overflow = my_unsigned_add(a, b, &r);
        snprintf(real, sizeof(real), "%llu", (unsigned long long)a + b);
    }
    else if (op == '-') {
        overflow = my_unsigned_sub(a, b, &r);
        snprintf(real, sizeof(real), "%lld", (long long)a - (long long)b);
    }
    else {
        overflow = my_unsigned_mul(a, b, &r);
        snprintf(real, sizeof(real), "%llu", (unsigned long long)a * b);
        if (overflow) r = a * b;                  /* value the computer stores */
    }

    printf("[INFO] a=%u op=%c b=%u real=%s | %u %c %u\n", a, op, b, real, a, op, b);

    if (overflow)
        printf("[OVERFLOW] stored=%u | unsigned wraparound\n", r);
    else
        printf("[OK] result=%u | the result fits\n", r);
}

int main(int argc, char *argv[])
{
    if (argc != 5) {
        fprintf(stderr, "Usage: %s <signed|unsigned> <a> <+|-|x> <b>\n", argv[0]);
        return 2;
    }

    char op = argv[3][0];

    if (op == '*')
        op = 'x';

    if (op != '+' && op != '-' && op != 'x') {
        fprintf(stderr, "Unknown operator\n");
        return 2;
    }

    if (strcmp(argv[1], "signed") == 0) {
        test_signed(atoi(argv[2]), op, atoi(argv[4]));
    }
    else if (strcmp(argv[1], "unsigned") == 0) {
        if (argv[2][0] == '-' || argv[4][0] == '-') {
            fprintf(stderr, "Unsigned numbers cannot be negative\n");
            return 2;
        }

        test_unsigned(
            (unsigned int)strtoul(argv[2], NULL, 10),
            op,
            (unsigned int)strtoul(argv[4], NULL, 10)
        );
    }
    else {
        fprintf(stderr, "Unknown type (use signed or unsigned)\n");
        return 2;
    }

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}