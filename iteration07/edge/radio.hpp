#pragma once
#include <cmath>
#include "parameters.hpp"

namespace distmob {
// Inputs in wavelengths, centered on the surveyed patch. All six full-slot rates
// are in Mbps. The output still needs a scheduler to allocate airtime.
inline void rates(float x, float y, float* out) noexcept {
    float field[12] = {};
    for (int j=0; j<96; ++j) {
        float h = std::sin(wx[j]*x + wy[j]*y + bias[j]);
        for (int k=0; k<12; ++k) field[k] += h * weights[12*j+k];
    }
    for (int k=0; k<6; ++k) {
        float power = field[k]*field[k] + field[k+6]*field[k+6];
        out[k] = std::fmin(24.0f, 8.0f*std::log2(1.0f + 10.0f*power));
    }
}
}
