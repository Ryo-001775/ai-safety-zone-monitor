#include <Arduino.h>

const int ledPin = 13;

bool alertMode = false;
bool ledState = false;

unsigned long previousMillis = 0;
const unsigned long blinkInterval = 150;

void setup() {
  Serial.begin(9600);

  pinMode(ledPin, OUTPUT);
  digitalWrite(ledPin, LOW);
}

void loop() {
  if (Serial.available() > 0) {
    char command = Serial.read();

    if (command == '1') {
      alertMode = true;
    }

    if (command == '0') {
      alertMode = false;
      ledState = false;x
      digitalWrite(ledPin, LOW);
    }
  }

  if (alertMode) {
    unsigned long currentMillis = millis();

    if (currentMillis - previousMillis >= blinkInterval) {
      previousMillis = currentMillis;

      ledState = !ledState;
      digitalWrite(ledPin, ledState);
    }
  }
}