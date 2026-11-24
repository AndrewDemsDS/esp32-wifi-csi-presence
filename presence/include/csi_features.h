// The 4 features of one window of CSI frames.
// tools/presence_features.py does the same in numpy, so the model trained on the PC sees the
// same numbers as the board. No Arduino code here, so it also compiles on the PC with g++.
//
// One window = 20 frames, oldest first, each with 64 amplitudes and one RSSI.
// m[t] = mean of the 64 amplitudes of frame t. Standard deviations divide by N, like np.std.
//   out[0] motion   = std of m[t] over the 20 frames
//   out[1] sc_std   = mean over the 64 subcarriers of the std of that subcarrier
//   out[2] rssi_std = std of the RSSI over the 20 frames
//   out[3] jump     = mean of |m[t] - m[t-1]| over the 19 neighbouring pairs
#pragma once
#include <math.h>
#include <stdint.h>

constexpr int WINDOW = 20;       // frames per window
constexpr int SUBCARRIERS = 64;  // amplitudes per frame
constexpr int FEATURES = 4;      // features per window

// Standard deviation of n values, dividing by n.
static float popStd(const float x[], int n) {
  float mean = 0;
  for (int i = 0; i < n; ++i) mean += x[i];
  mean /= n;
  float var = 0;
  for (int i = 0; i < n; ++i) var += (x[i] - mean) * (x[i] - mean);
  return sqrtf(var / n);
}

static void computeFeatures(const uint8_t amp[WINDOW][SUBCARRIERS], const int8_t rssi[WINDOW],
                            float out[FEATURES]) {
  float m[WINDOW];       // mean amplitude of each frame
  float column[WINDOW];  // one subcarrier, or the RSSI, over the 20 frames

  for (int t = 0; t < WINDOW; ++t) {
    float sum = 0;
    for (int i = 0; i < SUBCARRIERS; ++i) sum += amp[t][i];
    m[t] = sum / SUBCARRIERS;
  }
  out[0] = popStd(m, WINDOW);

  float stdSum = 0;
  for (int i = 0; i < SUBCARRIERS; ++i) {
    for (int t = 0; t < WINDOW; ++t) column[t] = amp[t][i];
    stdSum += popStd(column, WINDOW);
  }
  out[1] = stdSum / SUBCARRIERS;

  for (int t = 0; t < WINDOW; ++t) column[t] = rssi[t];
  out[2] = popStd(column, WINDOW);

  float jumpSum = 0;
  for (int t = 1; t < WINDOW; ++t) jumpSum += fabsf(m[t] - m[t - 1]);
  out[3] = jumpSum / (WINDOW - 1);
}
