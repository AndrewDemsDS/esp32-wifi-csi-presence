// Made by tools/presence_calibrate.py from data/presence/empty/e03.csv, do not edit.
// A random forest of 10 trees, depth 3, moved to the empty-room level
// of that file. features[0..3] = f0..f3, return 0 EMPTY, 1 STILL, 2 MOVING.
// The first of the trees as rules:
// |--- f0_motion <= 0.31
// |   |--- f1_sc_std <= 1.05
// |   |   |--- f0_motion <= 0.14
// |   |   |   |--- class: STILL
// |   |   |--- f0_motion >  0.14
// |   |   |   |--- class: EMPTY
// |   |--- f1_sc_std >  1.05
// |   |   |--- f2_rssi_std <= 1.03
// |   |   |   |--- class: MOVING
// |   |   |--- f2_rssi_std >  1.03
// |   |   |   |--- class: MOVING
// |--- f0_motion >  0.31
// |   |--- f1_sc_std <= 1.36
// |   |   |--- f3_jump <= 0.51
// |   |   |   |--- class: STILL
// |   |   |--- f3_jump >  0.51
// |   |   |   |--- class: STILL
// |   |--- f1_sc_std >  1.36
// |   |   |--- f3_jump <= 0.86
// |   |   |   |--- class: MOVING
// |   |   |--- f3_jump >  0.86
// |   |   |   |--- class: STILL



    // !!! This file is generated using emlearn !!!

    #include <stdint.h>
    

static inline int32_t presence_model_tree_0(const float *features, int32_t features_length) {
          if (features[0] < 0.311851f) {
              if (features[1] < 1.047293f) {
                  if (features[0] < 0.136146f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 1.032409f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          } else {
              if (features[1] < 1.362801f) {
                  if (features[3] < 0.510280f) {
                      return 1;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[3] < 0.864309f) {
                      return 2;
                  } else {
                      return 1;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_1(const float *features, int32_t features_length) {
          if (features[0] < 0.316800f) {
              if (features[0] < 0.121585f) {
                  if (features[2] < 1.147823f) {
                      return 1;
                  } else {
                      return 2;
                  }
              } else {
                  if (features[1] < 0.910814f) {
                      return 0;
                  } else {
                      return 2;
                  }
              }
          } else {
              if (features[1] < 1.284443f) {
                  if (features[3] < 0.447985f) {
                      return 1;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 1.999671f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_2(const float *features, int32_t features_length) {
          if (features[1] < 1.123362f) {
              if (features[0] < 0.310727f) {
                  if (features[3] < 0.152549f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[1] < 0.822039f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[2] < 0.809527f) {
                  if (features[3] < 0.392270f) {
                      return 2;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 1.198486f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_3(const float *features, int32_t features_length) {
          if (features[1] < 1.125611f) {
              if (features[1] < 0.808457f) {
                  if (features[1] < 0.526838f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[0] < 0.310727f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[1] < 1.434583f) {
                  if (features[3] < 0.456414f) {
                      return 2;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[3] < 0.844984f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_4(const float *features, int32_t features_length) {
          if (features[0] < 0.322356f) {
              if (features[0] < 0.126481f) {
                  if (features[1] < 0.494768f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.569490f) {
                      return 0;
                  } else {
                      return 0;
                  }
              }
          } else {
              if (features[2] < 0.984805f) {
                  if (features[3] < 0.447368f) {
                      return 1;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 1.281907f) {
                      return 1;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_5(const float *features, int32_t features_length) {
          if (features[1] < 1.177940f) {
              if (features[3] < 0.387747f) {
                  if (features[1] < 0.783069f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 0.816636f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[2] < 0.773418f) {
                  if (features[2] < 0.536591f) {
                      return 1;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 1.028491f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_6(const float *features, int32_t features_length) {
          if (features[1] < 1.161296f) {
              if (features[0] < 0.321492f) {
                  if (features[1] < 0.783157f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 1.004064f) {
                      return 1;
                  } else {
                      return 0;
                  }
              }
          } else {
              if (features[3] < 0.611637f) {
                  if (features[0] < 0.859531f) {
                      return 2;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 1.863497f) {
                      return 1;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_7(const float *features, int32_t features_length) {
          if (features[2] < 1.051235f) {
              if (features[1] < 0.779072f) {
                  if (features[0] < 0.148970f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.590552f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[0] < 0.289477f) {
                  if (features[2] < 2.269303f) {
                      return 2;
                  } else {
                      return 2;
                  }
              } else {
                  if (features[1] < 1.253739f) {
                      return 1;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_8(const float *features, int32_t features_length) {
          if (features[1] < 1.127260f) {
              if (features[1] < 0.805925f) {
                  if (features[0] < 0.133679f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 1.087013f) {
                      return 1;
                  } else {
                      return 0;
                  }
              }
          } else {
              if (features[1] < 1.444461f) {
                  if (features[0] < 0.394176f) {
                      return 2;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 0.898934f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_9(const float *features, int32_t features_length) {
          if (features[2] < 0.980779f) {
              if (features[1] < 0.774318f) {
                  if (features[1] < 0.526838f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[3] < 0.412212f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[1] < 0.885460f) {
                  if (features[1] < 0.657830f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[1] < 1.198486f) {
                      return 1;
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
    _class = presence_model_tree_1(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_2(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_3(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_4(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_5(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_6(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_7(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_8(features, features_length); votes[_class] += 1;
    _class = presence_model_tree_9(features, features_length); votes[_class] += 1;
    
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
    _class = presence_model_tree_1(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_2(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_3(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_4(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_5(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_6(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_7(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_8(features, features_length); out[_class] += 1.0f;
    _class = presence_model_tree_9(features, features_length); out[_class] += 1.0f;
    
        // compute mean
        for (int i=0; i<out_length; i++) {
            out[i] = out[i] / 10;
        }
        return 0;
    }
    