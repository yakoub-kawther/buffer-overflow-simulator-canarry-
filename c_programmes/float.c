#include <stdio.h>
#include <stdlib.h>
#include <float.h>
#include <math.h>

/* Usage: ./float_overflow <a> <+|-|x> <b>   ('x' or '*' = multiplication)
 * The calculation is done in double (64 bits), then stored in a float (32 bits).
 * If the double is bigger than FLT_MAX, a floating point overflow occurs. */

int main(int argc, char *argv[])
{
    if (argc != 4) {
        fprintf(stderr, "Usage: %s <a> <+|-|x> <b>\n", argv[0]);
        return 2;
    }

    double a = strtod(argv[1], NULL);
    double b = strtod(argv[3], NULL);
    char op = argv[2][0];
    if (op == '*') op = 'x';

    double d;
    float f;

    if (op == '+')      d = a + b;
    else if (op == '-') d = a - b;
    else if (op == 'x') d = a * b;
    else {
        fprintf(stderr, "Unknown operator\n");
        return 2;
    }

    printf("[INFO] topic=float float_bits=%zu float_max=%e double_bits=%zu double_max=%e | float is 32 bits, double is 64 bits\n",
           sizeof(float) * 8, FLT_MAX, sizeof(double) * 8, DBL_MAX);
    printf("[INFO] a=%e op=%c b=%e result_double=%e | calculated in double\n", a, op, b, d);
    fflush(stdout);

    if (isinf(d)) {
        printf("[OVERFLOW] kind=double value=%s max=%e | the double itself overflowed\n",
               d > 0 ? "+inf" : "-inf", DBL_MAX);
    }
    else if (d > FLT_MAX || d < -FLT_MAX) {
        f = d > 0 ? INFINITY : -INFINITY;   
        printf("[OVERFLOW] kind=float value=%e max=%e stored=%s | the value does not fit in a float\n",
               d, FLT_MAX, f > 0 ? "+inf" : "-inf");
    }
    else {
        f = (float)d;
        printf("[OK] stored=%e | the value fits in a float\n", f);
    }

    printf("[RETURN] status=ok | finished normally\n");
    return 0;
}