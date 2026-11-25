// Wi-Fi presence sensing: CSI data logger and live classifier.
// The board joins the phone hotspot and pings it 20 times a second. Every reply carries
// channel state information (CSI): how strongly each of 64 Wi-Fi sub-frequencies
// (subcarriers) arrived. A person in the room changes these values.
// Each frame is printed as one CSV line (t_ms,rssi,label,a0..a63), tools/capture.py saves them.
// Every 10 frames the last 20 frames become 4 features (csi_features.h), and the random forest
// trained on the PC (presence_model.h) shows EMPTY, STILL or MOVING on the screen.
//
// Reused course code: board.cpp <- Lab 5 LabSupport.cpp, connectWiFi() <- KIOS IoT lab.
// Everything not taught in the course is marked NEW below.

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "board.h"
#include "secrets.h"
#include "csi_features.h"
// NEW: the random forest (lecture 14), written as C code by emlearn (presence_model_predict()).
// Where from: tools/presence_calibrate.py trains it with scikit-learn and converts it with
// emlearn.convert(..., method='inline', dtype='float'). Why: the course only runs emlearn
// from MicroPython (emlearn_trees.mpy), but CSI is only available in C (see esp_wifi.h below).
// Nearest taught code: the TensorFlow Lite sine model in the ML lab example, also a model
// trained on the PC and compiled into the firmware.
#include "presence_model.h"
// NEW: ESP-IDF Wi-Fi functions, part of the ESP32 Arduino core (no extra library).
// Where from: ESP-IDF v4.4 docs, "Wi-Fi Channel State Information".
// Why: the Arduino WiFi class taught in the KIOS lab has no CSI function. Only this lower
// layer gives the 64 subcarrier values.
#include <esp_wifi.h>
// NEW: ping, also part of the ESP32 Arduino core.
// Where from: ESP-IDF v4.4 docs, "ICMP Echo" (esp_ping_new_session).
// Why: CSI only arrives when the hotspot sends us a packet. A steady ping makes it answer
// 20 times a second, so the samples come at a regular rate.
#include <ping/ping_sock.h>
// NEW: over-the-air update, part of the ESP32 Arduino core (ArduinoOTA example BasicOTA).
// Why: a new model only changes presence_model.h, and the board sits on a charger 2 to 3 m
// from the laptop. With OTA, tools/ota.sh uploads over the hotspot instead of a USB cable.
#include <ArduinoOTA.h>

constexpr uint32_t PING_INTERVAL_MS = 50;  // 20 pings per second
constexpr uint32_t SCREEN_MS = 1000;       // redraw the screen once a second
constexpr uint32_t DEBOUNCE_MS = 50;       // ignore button changes for 50 ms after a change
constexpr int BUTTON_PIN = 0;              // BOOT button, LOW while pressed
constexpr int HOP = 10;                    // a new prediction every 10 frames
constexpr int VOTES = 9;                   // the screen shows the most common of the last 9
const char* LABELS[] = {"EMPTY", "STILL", "MOVING"};

// One CSI frame handed from the Wi-Fi driver to loop(), like the volatile packetReady flag
// in Lab 5: the callback only writes when frameReady is false, loop() only reads when it is
// true, so the two never use the buffer at the same time.
static volatile bool frameReady = false;
static int8_t frameRssi = 0;
static uint8_t frameAmp[SUBCARRIERS];
static uint8_t routerMac[6];

constexpr uint16_t DATA_PORT = 4280;
WiFiUDP udp;

// The last 20 frames, oldest first.
uint8_t windowAmp[WINDOW][SUBCARRIERS];
int8_t windowRssi[WINDOW];
float features[FEATURES];
int prediction = -1;  // -1 until the first 20 frames have arrived
// NEW: majority vote. One prediction (0.5 s) can be wrong, so the screen shows the class
// that came up most often in the last 9 predictions (4.5 s). It changes less often.
int lastPredictions[VOTES];
uint32_t predictions = 0;  // how many predictions so far
int shown = -1;            // the voted class, -1 until the first prediction
uint32_t frames = 0;
int label = 0;        // index into LABELS, changed with the BOOT button
bool wasPressed = false;
uint32_t lastButtonMs = 0;
uint32_t lastScreenMs = 0;

// NEW: called by the Wi-Fi driver for every received packet that has CSI.
// Where from: ESP-IDF docs, esp_wifi_set_csi_rx_cb(). Why: this is the only way to get CSI.
// It runs in the Wi-Fi task, not in loop(), so like an ISR it only copies data and returns.
static void onCsi(void* ctx, wifi_csi_info_t* info) {
  if (frameReady || info->len < SUBCARRIERS * 2) return;
  if (memcmp(info->mac, routerMac, 6) != 0) return;  // only packets from our hotspot
  // Each subcarrier is 2 signed bytes: imaginary part, then real part (ESP-IDF docs).
  // Amplitude = sqrt(re^2 + im^2), at most 181, so it fits in a uint8_t.
  for (int i = 0; i < SUBCARRIERS; ++i) {
    const float im = info->buf[2 * i];
    const float re = info->buf[2 * i + 1];
    frameAmp[i] = sqrtf(re * re + im * im);
  }
  frameRssi = info->rx_ctrl.rssi;
  frameReady = true;
}

// Wi-Fi connect from the KIOS IoT lab (initWiFi).
static void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  // NEW: Arduino WiFi call, not used in the labs. Why: with power saving on, the radio
  // sleeps between beacons and misses ping replies, so CSI frames would be lost.
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.printf("# WiFi: connecting to \"%s\"...\n", WIFI_SSID);
  // NEW: the KIOS lab retries in loop() with millis(). Here nothing works without Wi-Fi,
  // so setup() waits until it is connected.
  while (WiFi.status() != WL_CONNECTED) {
    screen("CSI PRESENCE", "Connecting to WiFi", WIFI_SSID, "", "", "");
    delay(500);
  }
  // NEW: Arduino WiFi.BSSID() gives the MAC address of the hotspot. onCsi() keeps only the
  // frames sent by that address, so other Wi-Fi devices nearby do not get into the data.
  memcpy(routerMac, WiFi.BSSID(), 6);
  Serial.println("# WiFi: connected");
}

// NEW: turn CSI on. Where from: ESP-IDF docs, wifi_csi_config_t and esp_wifi_set_csi().
// Only the 64 legacy (L-LTF) subcarriers are kept, and the channel filter is off so that
// neighbouring subcarriers stay independent.
static void startCsi() {
  wifi_csi_config_t cfg = {};
  cfg.lltf_en = true;
  cfg.channel_filter_en = false;
  esp_wifi_set_csi_config(&cfg);
  esp_wifi_set_csi_rx_cb(onCsi, nullptr);
  esp_wifi_set_csi(true);
}

// NEW: ping the hotspot forever. Where from: ESP-IDF docs, esp_ping_new_session().
// No callbacks are set: we only need the replies, which the driver hands to onCsi().
static void startPing() {
  esp_ping_config_t cfg = ESP_PING_DEFAULT_CONFIG();
  const IPAddress gw = WiFi.gatewayIP();
  IP_ADDR4(&cfg.target_addr, gw[0], gw[1], gw[2], gw[3]);
  cfg.count = ESP_PING_COUNT_INFINITE;
  cfg.interval_ms = PING_INTERVAL_MS;
  esp_ping_callbacks_t callbacks = {};
  esp_ping_handle_t ping;
  esp_ping_new_session(&cfg, &callbacks, &ping);
  esp_ping_start(ping);
}

void showScreen() {
  String model = "WAIT";
  if (shown >= 0) model = LABELS[shown];
  screen("CSI PRESENCE", String("label ") + LABELS[label], String("model ") + model,
         String("frames ") + frames, String("RSSI ") + windowRssi[WINDOW - 1],
         String("motion ") + String(features[0], 2));
}

void setup() {
  beginBoard();
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  connectWiFi();
  startCsi();
  startPing();
  // NEW: listen for OTA uploads (ArduinoOTA BasicOTA example). Same password as the hotspot.
  ArduinoOTA.setHostname("csi-presence");
  ArduinoOTA.setPassword(WIFI_PASSWORD);
  ArduinoOTA.onStart([]() { screen("CSI PRESENCE", "OTA update...", "", "", "", ""); });
  ArduinoOTA.begin();
  // CSV header. Lines starting with # are comments, capture.py skips them.
  Serial.print("t_ms,rssi,label");
  for (int i = 0; i < SUBCARRIERS; ++i) Serial.printf(",a%d", i);
  Serial.println();
}

// Retry the Wi-Fi connection when it is lost, as in the KIOS lab maintainWiFi(): every
// 10 s disconnect and begin again. The ping keeps running and starts working again after.
constexpr uint32_t WIFI_RETRY_INTERVAL_MS = 10000;
uint32_t lastWiFiAttemptMs = 0;
void maintainWiFi(uint32_t now) {
  if (WiFi.status() == WL_CONNECTED) return;
  if ((uint32_t)(now - lastWiFiAttemptMs) >= WIFI_RETRY_INTERVAL_MS) {
    lastWiFiAttemptMs = now;
    Serial.println("# WiFi: retrying...");
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
}

void loop() {
  const uint32_t now = millis();
  maintainWiFi(now);
  ArduinoOTA.handle();  // NEW: takes an OTA upload when tools/ota.sh sends one

  // BOOT button steps the label. A change is only accepted 50 ms after the last one, the
  // millis() lockout from the Lab 3 shake counter, so one bouncy press counts once.
  const bool pressed = digitalRead(BUTTON_PIN) == LOW;
  if (pressed != wasPressed && (uint32_t)(now - lastButtonMs) >= DEBOUNCE_MS) {
    wasPressed = pressed;
    lastButtonMs = now;
    if (pressed) {
      label = (label + 1) % 3;
      showScreen();  // show the new label at once
    }
  }

  if (frameReady) {
    // Move the window one frame along and put the new frame at the end.
    for (int t = 0; t < WINDOW - 1; ++t) {
      for (int i = 0; i < SUBCARRIERS; ++i) windowAmp[t][i] = windowAmp[t + 1][i];
      windowRssi[t] = windowRssi[t + 1];
    }
    for (int i = 0; i < SUBCARRIERS; ++i) windowAmp[WINDOW - 1][i] = frameAmp[i];
    windowRssi[WINDOW - 1] = frameRssi;
    frameReady = false;  // the callback may fill frameAmp again
    frames++;

    Serial.printf("%lu,%d,%d", (unsigned long)now, windowRssi[WINDOW - 1], label);
    for (int i = 0; i < SUBCARRIERS; ++i) Serial.printf(",%u", windowAmp[WINDOW - 1][i]);
    Serial.println();

    // NEW: also send the line to the laptop over Wi-Fi (UDP), so no USB cable is needed.
    // Not HTTP POST as in the KIOS lab: it waits for a reply and frames get lost meanwhile.
    if (WiFi.status() == WL_CONNECTED) {
      udp.beginPacket(WiFi.gatewayIP(), DATA_PORT);
      udp.printf("%lu,%d,%d", (unsigned long)now, windowRssi[WINDOW - 1], label);
      for (int i = 0; i < SUBCARRIERS; ++i) udp.printf(",%u", windowAmp[WINDOW - 1][i]);
      udp.endPacket();
    }

    // Windows start at frame 0, 10, 20, ..., the same windows the PC cuts from a session.
    if (frames >= WINDOW && frames % HOP == 0) {
      computeFeatures(windowAmp, windowRssi, features);
      prediction = presence_model_predict(features, FEATURES);
      // Comment line (capture.py skips it), to compare the board's features with the PC.
      Serial.printf("# P,%lu,%.6f,%.6f,%.6f,%.6f,%d\n", (unsigned long)now, features[0],
                    features[1], features[2], features[3], prediction);

      // Majority vote: store the new prediction over the oldest one, then count each class.
      lastPredictions[predictions % VOTES] = prediction;
      predictions++;
      int counts[3] = {0, 0, 0};
      for (int i = 0; i < VOTES && i < (int)predictions; ++i) counts[lastPredictions[i]]++;
      shown = prediction;  // on a tie the newest prediction wins
      for (int c = 0; c < 3; ++c) {
        if (counts[c] > counts[shown]) shown = c;
      }
    }
  }

  if ((uint32_t)(now - lastScreenMs) >= SCREEN_MS) {
    lastScreenMs = now;
    showScreen();
  }
  delay(1);
}
