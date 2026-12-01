// Made by tools/presence_train.py from 13 sessions, do not edit.
// A random forest of 10 trees, depth 3. features[0..3] = f0..f3, return 0 EMPTY, 1 STILL, 2 MOVING.
// The first of the trees as rules:
// |--- f0_motion <= 0.42
// |   |--- f1_sc_std <= 1.04
// |   |   |--- f0_motion <= 0.19
// |   |   |   |--- class: EMPTY
// |   |   |--- f0_motion >  0.19
// |   |   |   |--- class: EMPTY
// |   |--- f1_sc_std >  1.04
// |   |   |--- f2_rssi_std <= 0.61
// |   |   |   |--- class: MOVING
// |   |   |--- f2_rssi_std >  0.61
// |   |   |   |--- class: MOVING
// |--- f0_motion >  0.42
// |   |--- f1_sc_std <= 1.31
// |   |   |--- f2_rssi_std <= 0.11
// |   |   |   |--- class: EMPTY
// |   |   |--- f2_rssi_std >  0.11
// |   |   |   |--- class: STILL
// |   |--- f1_sc_std >  1.31
// |   |   |--- f3_jump <= 0.94
// |   |   |   |--- class: MOVING
// |   |   |--- f3_jump >  0.94
// |   |   |   |--- class: STILL



    // !!! This file is generated using emlearn !!!

    #include <stdint.h>
    

static inline int32_t presence_model_tree_0(const float *features, int32_t features_length) {
          if (features[0] < 0.419948f) {
              if (features[1] < 1.040254f) {
                  if (features[0] < 0.185814f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.614902f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          } else {
              if (features[1] < 1.312436f) {
                  if (features[2] < 0.108972f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[3] < 0.941201f) {
                      return 2;
                  } else {
                      return 1;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_1(const float *features, int32_t features_length) {
          if (features[0] < 0.407473f) {
              if (features[0] < 0.213385f) {
                  if (features[2] < 0.336650f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[1] < 1.069932f) {
                      return 0;
                  } else {
                      return 2;
                  }
              }
          } else {
              if (features[1] < 1.339498f) {
                  if (features[2] < 0.108972f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[0] < 0.845248f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_2(const float *features, int32_t features_length) {
          if (features[1] < 1.244717f) {
              if (features[0] < 0.491221f) {
                  if (features[2] < 0.689117f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[1] < 0.874818f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[2] < 0.628478f) {
                  if (features[3] < 0.467516f) {
                      return 2;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 0.796074f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_3(const float *features, int32_t features_length) {
          if (features[1] < 1.286503f) {
              if (features[1] < 0.826759f) {
                  if (features[1] < 0.730331f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[0] < 0.412612f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[0] < 0.712696f) {
                  if (features[1] < 3.845049f) {
                      return 2;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[3] < 0.946957f) {
                      return 2;
                  } else {
                      return 1;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_4(const float *features, int32_t features_length) {
          if (features[0] < 0.401100f) {
              if (features[0] < 0.185804f) {
                  if (features[1] < 0.551108f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.623497f) {
                      return 0;
                  } else {
                      return 2;
                  }
              }
          } else {
              if (features[2] < 0.720217f) {
                  if (features[3] < 0.630757f) {
                      return 1;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 1.265790f) {
                      return 0;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_5(const float *features, int32_t features_length) {
          if (features[1] < 1.265790f) {
              if (features[3] < 0.519326f) {
                  if (features[1] < 0.753573f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[1] < 0.855181f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[2] < 0.647074f) {
                  if (features[1] < 2.311833f) {
                      return 1;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.862407f) {
                      return 2;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_6(const float *features, int32_t features_length) {
          if (features[1] < 1.259866f) {
              if (features[0] < 0.500458f) {
                  if (features[1] < 0.803952f) {
                      return 0;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 0.108972f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[3] < 0.727796f) {
                  if (features[0] < 0.255248f) {
                      return 0;
                  } else {
                      return 2;
                  }
              } else {
                  if (features[2] < 0.893797f) {
                      return 1;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_7(const float *features, int32_t features_length) {
          if (features[2] < 0.720217f) {
              if (features[1] < 0.783031f) {
                  if (features[0] < 0.210444f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[3] < 0.322368f) {
                      return 0;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[0] < 0.408115f) {
                  if (features[2] < 2.109501f) {
                      return 2;
                  } else {
                      return 2;
                  }
              } else {
                  if (features[1] < 1.258124f) {
                      return 1;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_8(const float *features, int32_t features_length) {
          if (features[1] < 1.243012f) {
              if (features[1] < 0.827010f) {
                  if (features[2] < 0.504951f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[2] < 0.636384f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[1] < 1.503230f) {
                  if (features[0] < 0.542922f) {
                      return 2;
                  } else {
                      return 1;
                  }
              } else {
                  if (features[2] < 0.627475f) {
                      return 0;
                  } else {
                      return 2;
                  }
              }
          }
        }
        

static inline int32_t presence_model_tree_9(const float *features, int32_t features_length) {
          if (features[2] < 0.699106f) {
              if (features[1] < 0.783335f) {
                  if (features[1] < 0.707205f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[3] < 0.601562f) {
                      return 1;
                  } else {
                      return 1;
                  }
              }
          } else {
              if (features[1] < 0.897248f) {
                  if (features[1] < 0.839658f) {
                      return 0;
                  } else {
                      return 0;
                  }
              } else {
                  if (features[1] < 1.222441f) {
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
    