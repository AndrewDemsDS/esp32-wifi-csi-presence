// Made by tools/presence_train.py, do not edit. The numbers are thresholds the
// decision tree learned from the recorded sessions. features[0..3] = f0..f3,
// return 0 EMPTY, 1 STILL, 2 MOVING. The same tree as rules:
// |--- f2_rssi_std <= 0.76
// |   |--- f1_sc_std <= 0.71
// |   |   |--- f1_sc_std <= 0.69
// |   |   |   |--- class: EMPTY
// |   |   |--- f1_sc_std >  0.69
// |   |   |   |--- class: EMPTY
// |   |--- f1_sc_std >  0.71
// |   |   |--- f3_jump <= 0.25
// |   |   |   |--- class: EMPTY
// |   |   |--- f3_jump >  0.25
// |   |   |   |--- class: STILL
// |--- f2_rssi_std >  0.76
// |   |--- f1_sc_std <= 0.79
// |   |   |--- class: EMPTY
// |   |--- f1_sc_std >  0.79
// |   |   |--- f2_rssi_std <= 1.20
// |   |   |   |--- class: MOVING
// |   |   |--- f2_rssi_std >  1.20
// |   |   |   |--- class: MOVING



    // !!! This file is generated using emlearn !!!

    #include <stdint.h>
    

static inline int32_t presence_model_tree_0(const float *features, int32_t features_length) {
          if (features[2] < 0.757408f) {
              if (features[1] < 0.708419f) {
                  if (features[1] < 0.685655f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[3] < 0.250411f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[1] < 0.793451f) {
                  return 0;
              } else {
                  if (features[2] < 1.197390f) {
                      return 2;
                  } else {
                      return 2;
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
    