#include "filter_coeffs.h"

const double b_coeffs[FILTER_ORDER] = {
    0.01228905,
    0.0,
    -0.03686715,
    0.0,
    0.03686715,
    0.0,
    -0.01228905,
};

const double a_coeffs[FILTER_ORDER] = {
    1.0,
    -4.89452578,
    10.03520493,
    -11.06725941,
    6.94168392,
    -2.34963940,
    0.33453752,
};

const double zi_coeffs[FILTER_ORDER - 1] = {
    -0.01228905,
    -0.01228905,
    0.02457810,
    0.02457810,
    -0.01228905,
    -0.01228905,
};