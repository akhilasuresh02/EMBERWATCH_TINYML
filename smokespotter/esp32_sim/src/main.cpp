// SmokeSpotter on ESP32 with TensorFlow Lite Micro.
// A 96x96 grayscale frame arrives over serial; the result drives LEDs and a buzzer.
#include <Arduino.h>
#include <Chirale_TensorFlowLite.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/schema/schema_generated.h"
#include "SmokeSpotter_model.h"

const int PIN_GREEN = 25, PIN_YELLOW = 26, PIN_RED = 27, PIN_BUZZER = 14;
const float THRESHOLD = 0.6f;          // use the value printed by pc/evaluate.py
const int K = 3, N = 5;                // alarm needs K of the last N frames
const int FRAME = 96 * 96, CHUNK = 2304;

const int ARENA_SIZE = 80 * 1024;      // upper bound; real usage is printed at boot
alignas(16) static uint8_t arena[ARENA_SIZE];
static tflite::MicroInterpreter* interpreter;
static TfLiteTensor *input, *output;

bool hits[N];
float history[N][3];
int slot = 0;

void halt(const char* why) {
  while (true) { Serial.println(why); delay(2000); }
}

const char* decide(const float p[3]) {
  hits[slot] = (p[1] + p[2]) >= THRESHOLD;
  memcpy(history[slot], p, sizeof(history[slot]));
  slot = (slot + 1) % N;
  int count = 0;
  float smoke = 0, fire = 0;
  for (int i = 0; i < N; i++) {
    count += hits[i];
    smoke += history[i][1];
    fire += history[i][2];
  }
  if (count < K) return "CLEAR";
  return fire > smoke ? "FIRE" : "SMOKE";
}

void act(const char* state) {
  bool fire = !strcmp(state, "FIRE"), smoke = !strcmp(state, "SMOKE");
  digitalWrite(PIN_GREEN, !fire && !smoke);
  digitalWrite(PIN_YELLOW, smoke);
  digitalWrite(PIN_RED, fire);
  static int previous = 0;
  int hz = fire ? 2000 : smoke ? 1000 : 0;
  if (hz != previous) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcWriteTone(PIN_BUZZER, hz);
#else
    ledcWriteTone(0, hz);
#endif
    previous = hz;
  }
}

bool readExact(uint8_t* dst, int n) {
  return Serial.readBytes(dst, n) == (size_t)n;
}

void setup() {
  Serial.setRxBufferSize(8192);
  Serial.begin(115200);
  Serial.setTimeout(10000);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_YELLOW, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  if (!ledcAttach(PIN_BUZZER, 2000, 10)) halt("ERROR: buzzer setup");
#else
  if (!ledcSetup(0, 2000, 10)) halt("ERROR: buzzer setup");
  ledcAttachPin(PIN_BUZZER, 0);
#endif

  const tflite::Model* model = tflite::GetModel(smokespotter_model);
  if (model->version() != TFLITE_SCHEMA_VERSION) halt("ERROR: model schema mismatch");

  // Exactly the eight operators in the INT8 graph
  static tflite::MicroMutableOpResolver<8> ops;
  ops.AddConv2D();
  ops.AddDepthwiseConv2D();
  ops.AddShape();
  ops.AddStridedSlice();
  ops.AddPack();
  ops.AddReshape();
  ops.AddFullyConnected();
  ops.AddSoftmax();

  static tflite::MicroInterpreter instance(model, ops, arena, ARENA_SIZE);
  interpreter = &instance;
  if (interpreter->AllocateTensors() != kTfLiteOk) halt("ERROR: AllocateTensors failed");
  input = interpreter->input(0);
  output = interpreter->output(0);
  if (input->type != kTfLiteInt8 || input->bytes != FRAME) halt("ERROR: unexpected input tensor");

  Serial.printf("READY model=%u bytes, arena used=%u bytes, free heap=%u bytes\n",
                (unsigned)smokespotter_model_len,
                (unsigned)interpreter->arena_used_bytes(), (unsigned)ESP.getFreeHeap());
  act("CLEAR");
}

void loop() {
  // R continues a stream, N begins one, I classifies an independent image.
  static const char header[] = "SSF";
  static int matched = 0;
  if (!Serial.available()) return;
  char c = Serial.read();
  if (matched < 3) {
    matched = (c == header[matched]) ? matched + 1 : (c == 'S' ? 1 : 0);
    return;
  }
  matched = 0;
  if (c != 'R' && c != 'I' && c != 'N' && c != 'X') return;
  if (c != 'R') {
    memset(hits, 0, sizeof(hits));
    memset(history, 0, sizeof(history));
    slot = 0;
    act("CLEAR");
  }

  if (c == 'X') { Serial.println("IDLE"); return; }
  Serial.printf("GO,%d\n", CHUNK);
  static uint8_t buf[CHUNK];
  for (int got = 0; got < FRAME; got += CHUNK) {
    if (!readExact(buf, CHUNK)) { Serial.println("ERROR: frame timeout"); return; }
    // Input quantisation: scale 1/255, zero point -128, so int8 = pixel - 128
    for (int i = 0; i < CHUNK; i++) input->data.int8[got + i] = (int8_t)((int)buf[i] - 128);
    Serial.println("K");
  }

  uint32_t start = micros();
  if (interpreter->Invoke() != kTfLiteOk) { Serial.println("ERROR: invoke failed"); return; }
  uint32_t us = micros() - start;

  float p[3];
  for (int i = 0; i < 3; i++)
    p[i] = (output->data.int8[i] - output->params.zero_point) * output->params.scale;
  const char* state = c == 'I'
      ? (p[1] + p[2] < THRESHOLD ? "CLEAR" : (p[2] > p[1] ? "FIRE" : "SMOKE"))
      : decide(p);
  act(state);
  Serial.printf("R,%.4f,%.4f,%.4f,%lu,%s\n", p[0], p[1], p[2], (unsigned long)us, state);
}
