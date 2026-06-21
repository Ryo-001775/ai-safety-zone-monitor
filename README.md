This project is a physical AI prototype that connects computer vision and real-world device control.

It uses YOLO and openCV, Python sends a serial signal to Arduino, and an external LED starts bliting as an alert.

This project' aim is to study python and to understand basical working of YOLO.


## System Flow

```text
Webcam
↓
YOLO person detection
↓
Safety zone judgment
↓
Python sends 1 or 0 to Arduino
↓
External LED blinks as an alert


Hardware
Arduino Uno
Breadboard
External LED
220Ω or 330Ω resistor
Jumper wires
USB cable
PC webcam


Circuit
Arduino D13 → Resistor → LED long leg
LED short leg → Arduino GND


Software
Python
OpenCV
Ultralytics YOLO
pySerial
Arduino IDE

Result

When a person enters the virtual danger zone, the external LED blinks as an alert.


Future
Add risk score calculation
Connect similar system to a mobile robot