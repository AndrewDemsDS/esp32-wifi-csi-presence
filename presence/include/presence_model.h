// Made by tools/presence_calibrate.py from data/presence/empty/e03.csv, do not edit.
// A depth-4 decision tree moved to the empty-room level of that file.
// features[0..3] = f0..f3, return 0 EMPTY, 1 STILL, 2 MOVING. The same tree as rules:
// |--- f1_sc_std <= 1.13
// |   |--- f1_sc_std <= 0.81
// |   |   |--- f1_sc_std <= 0.51
// |   |   |   |--- f1_sc_std <= 0.49
// |   |   |   |   |--- class: STILL
// |   |   |   |--- f1_sc_std >  0.49
// |   |   |   |   |--- class: STILL
// |   |   |--- f1_sc_std >  0.51
// |   |   |   |--- f1_sc_std <= 0.77
// |   |   |   |   |--- class: EMPTY
// |   |   |   |--- f1_sc_std >  0.77
// |   |   |   |   |--- class: EMPTY
// |   |--- f1_sc_std >  0.81
// |   |   |--- f2_rssi_std <= 1.08
// |   |   |   |--- f1_sc_std <= 0.94
// |   |   |   |   |--- class: STILL
// |   |   |   |--- f1_sc_std >  0.94
// |   |   |   |   |--- class: STILL
// |   |   |--- f2_rssi_std >  1.08
// |   |   |   |--- f1_sc_std <= 0.94
// |   |   |   |   |--- class: EMPTY
// |   |   |   |--- f1_sc_std >  0.94
// |   |   |   |   |--- class: STILL
// |--- f1_sc_std >  1.13
// |   |--- f2_rssi_std <= 0.81
// |   |   |--- f0_motion <= 0.39
// |   |   |   |--- f2_rssi_std <= 0.54
// |   |   |   |   |--- class: STILL
// |   |   |   |--- f2_rssi_std >  0.54
// |   |   |   |   |--- class: MOVING
// |   |   |--- f0_motion >  0.39
// |   |   |   |--- f1_sc_std <= 1.76
// |   |   |   |   |--- class: STILL
// |   |   |   |--- f1_sc_std >  1.76
// |   |   |   |   |--- class: EMPTY
// |   |--- f2_rssi_std >  0.81
// |   |   |--- f1_sc_std <= 1.20
// |   |   |   |--- f0_motion <= 0.43
// |   |   |   |   |--- class: MOVING
// |   |   |   |--- f0_motion >  0.43
// |   |   |   |   |--- class: STILL
// |   |   |--- f1_sc_std >  1.20
// |   |   |   |--- f2_rssi_std <= 1.75
// |   |   |   |   |--- class: MOVING
// |   |   |   |--- f2_rssi_std >  1.75
// |   |   |   |   |--- class: MOVING



    // !!! This file is generated using emlearn !!!

    #include <stdint.h>
    

static inline int32_t presence_model_tree_0(const float *features, int32_t features_length) {
          if (features[1] < 1.125611f) {
              if (features[1] < 0.810746f) {
                  if (features[1] < 0.513167f) {
                      if (features[1] < 0.494768f) {
                          return 1;
                      } else {
                          return 1;
                      }
                  } else {
                      if (features[1] < 0.773602f) {
                          return 0;
                      } else {
                          return 0;
                      }
                  }
              } else {
                  if (features[2] < 1.083243f) {
                      if (features[1] < 0.941546f) {
                          return 1;
                      } else {
                          return 1;
                      }
                  } else {
                      if (features[1] < 0.935787f) {
                          return 0;
                      } else {
                          return 1;
                      }
                  }
              }
          } else {
              if (features[2] < 0.809259f) {
                  if (features[0] < 0.393283f) {
                      if (features[2] < 0.535338f) {
                          return 1;
                      } else {
                          return 2;
                      }
                  } else {
                      if (features[1] < 1.757313f) {
                          return 1;
                      } else {
                          return 0;
                      }
                  }
              } else {
                  if (features[1] < 1.199645f) {
                      if (features[0] < 0.429605f) {
                          return 2;
                      } else {
                          return 1;
                      }
                  } else {
                      if (features[2] < 1.754746f) {
                          return 2;
                      } else {
                          return 2;
                      }
                  }
              }
          }
        }
        

int32_t presence_model_predict(const float *features, int32_t features_length) {

        int32_t votes[3] = {0,};
        int32_t _class = -1;

        _class = presence_model_tree_0(features, features_length); votes[_class] += 1;
    
        int32_t most_voted_class = -1;
        int32_t most_voted_votes = 0;
        for (int32_t i=0; i<3; i++) {

            if (votes[i] > most_voted_votes) {
                most_voted_class = i;
                most_voted_votes = votes[i];
            }
        }
        return most_voted_class;
    }
    

int presence_model_predict_proba(const float *features, int32_t features_length, float *out, int out_length) {

        int32_t _class = -1;

        for (int i=0; i<out_length; i++) {
            out[i] = 0.0f;
        }

        _class = presence_model_tree_0(features, features_length); out[_class] += 1.0f;
    
        // compute mean
        for (int i=0; i<out_length; i++) {
            out[i] = out[i] / 1;
        }
        return 0;
    }
    