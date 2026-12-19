// ESP32 DevKit + ADXL345. Use a stationary or hand-held sensor only.
// Polling can lose samples. This is a demonstration, not a diagnostic device.
#include <Wire.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include "secrets.h"

constexpr uint8_t ADDR = 0x53;
constexpr int N = 1024;
float signalBuffer[N];

bool writeReg(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}
int readReg(uint8_t reg) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(ADDR,(uint8_t)1) != 1) return -1;
  return Wire.read();
}
bool sample(float &out) {
  unsigned long start = millis();
  while (true) {
    int flags = readReg(0x30);
    if (flags < 0 || millis()-start > 50) return false;
    if (flags & 0x80) break;
    delayMicroseconds(100);
  }
  Wire.beginTransmission(ADDR);
  Wire.write(0x32);
  if (Wire.endTransmission(false) || Wire.requestFrom(ADDR,(uint8_t)6) != 6) return false;
  int16_t xyz[3];
  for (int i=0;i<3;i++) {
    int lo=Wire.read();
    xyz[i]=(int16_t)(lo | (Wire.read()<<8));
  }
  out=xyz[2]*0.0039f;
  return true;
}
void setup() {
  Serial.begin(115200);
  Wire.begin(21,22);
  Wire.setClock(400000);
  if (readReg(0x00)!=0xE5 || !writeReg(0x31,0x08) || !writeReg(0x2C,0x0D) || !writeReg(0x2D,0x08)) {
    Serial.println("Check ADXL345 address and wiring");
    while (true) delay(1000);
  }
  WiFi.begin(WIFI_SSID,WIFI_PASS);
}
void loop() {
  unsigned long start=millis();
  if (WiFi.status()!=WL_CONNECTED) {delay(1000);return;}
  double sum=0, m2=0, m4=0;
  for(int i=0;i<N;i++){
    if (!sample(signalBuffer[i])) {Serial.println("Sample timeout");delay(500);return;}
    sum+=signalBuffer[i];
  }
  for (float v : signalBuffer) {
    double a=v-sum/N;
    m2+=a*a;
    m4+=a*a*a*a;
  }
  char msg[170];
  snprintf(msg,sizeof(msg),"{\"machine\":\"motor-01\",\"rms\":%.7f,\"kurtosis\":%.5f}",sqrt(m2/N),m2>0?N*m4/(m2*m2):0);
  HTTPClient http;
  http.begin(FEATURE_URL);
  http.setTimeout(3000);
  http.addHeader("Content-Type","application/json");
  http.addHeader("X-Device-Key",DEVICE_KEY);
  int status=http.POST(String(msg));
  Serial.println(status);
  if (status>0) Serial.println(http.getString());
  http.end();
  unsigned long elapsed=millis()-start;
  if(elapsed<2000) delay(2000-elapsed);
}
