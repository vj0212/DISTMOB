#include "radio.hpp"
extern "C" void predict(const float* points, int count, float* output) {
    for(int i=0;i<count;++i) distmob::rates(points[2*i],points[2*i+1],output+6*i);
}
