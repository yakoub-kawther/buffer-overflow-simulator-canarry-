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

/* printf cannot print __int128, so build the text by hand */
static const char *big_text(__int128 v, char *buf, size_t size)
{
    int negative = v < 0;
    unsigned __int128 u = negative ? -(unsigned __int128)v : (unsigned __int128)v;
    char *p = buf + size - 1;
    *p = '\0';
    do { *--p = (char)('0' + (int)(u % 10)); u /= 10; } while (u != 0);
    if (negative) *--p = '-';
    return p;
}

/* the expected value: computed from the numbers exactly as they were typed */
static __int128 expected(long long a, char op, long long b)
{
    if (op == '+') return (__int128)a + b;
    if (op == '-') return (__int128)a - b;
    return (__int128)a * b;
}

void test_signed(long long typed_a, char op, long long typed_b)
{
    /* a number that is too big for an int is cut to its low 32 bits */
    int a = (int)typed_a, b = (int)typed_b;
    char text[48];
    int r = 0, overflow;

    printf("[INFO] topic=integer type=signed bits=32 min=%d max=%d | signed int, %zu bytes\n",
           INT_MIN, INT_MAX, sizeof(int));

    if (op == '+') {
        overflow = my_add_overflow(a, b, &r);
        if (overflow) r = (int)((unsigned int)a + (unsigned int)b);   /* value the computer stores */
    }
    else if (op == '-') {
        overflow = my_sub_overflow(a, b, &r);
        if (overflow) r = (int)((unsigned int)a - (unsigned int)b);
    }
    else {
        overflow = my_mul_overflow(a, b, &r);
        if (overflow) r = (int)((unsigned int)a * (unsigned int)b);
    }

    __int128 real = expected(typed_a, op, typed_b);
    if (a != typed_a || b != typed_b || real < INT_MIN || real > INT_MAX)
        overflow = 1;

    printf("[INFO] a=%lld op=%c b=%lld stored_a=%d stored_b=%d real=%s | expected value\n",
           typed_a, op, typed_b, a, b, big_text(real, text, sizeof(text)));

    if (overflow)
        printf("[OVERFLOW] stored=%d | signed overflow, the result wrapped around\n", r);
    else
        printf("[OK] result=%d | the result fits\n", r);
}

void test_unsigned(long long typed_a, char op, long long typed_b)
{
    unsigned int a = (unsigned int)typed_a, b = (unsigned int)typed_b;
    char text[48];
    unsigned int r = 0;
    int overflow;

    printf("[INFO] topic=integer type=unsigned bits=32 min=0 max=%u | unsigned int, %zu bytes\n",
           UINT_MAX, sizeof(unsigned int));

    if (op == '+') {
        overflow = my_unsigned_add(a, b, &r);
    }
    else if (op == '-') {
        overflow = my_unsigned_sub(a, b, &r);
    }
    else {
        overflow = my_unsigned_mul(a, b, &r);
        if (overflow) r = a * b;                  /* value the computer stores */
    }

    __int128 real = expected(typed_a, op, typed_b);
    if (a != typed_a || b != typed_b || real < 0 || real > UINT_MAX)
        overflow = 1;

    printf("[INFO] a=%lld op=%c b=%lld stored_a=%u stored_b=%u real=%s | expected value\n",
           typed_a, op, typed_b, a, b, big_text(real, text, sizeof(text)));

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

    long long a = strtoll(argv[2], NULL, 10);
    long long b = strtoll(argv[4], NULL, 10);

    if (strcmp(argv[1], "signed") == 0)
        test_signed(a, op, b);
    else if (strcmp(argv[1], "unsigned") == 0)
        test_unsigned(a, op, b);
    else {
        fprintf(stderr, "Unknown type (use signed or unsigned)\n");
        return 2;
    }

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}