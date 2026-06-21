import cv2
import time
import csv
import os
import serial
from ultralytics import YOLO

SERIAL_PORT = "COM9"  # 自分のCOM番号に変える
BAUD_RATE = 9600

CONF_THRESHOLD = 0.50
TARGET_CLASS = "person"

LOG_DIR = "logs"
SCREENSHOT_DIR = "screenshots"

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

EVENT_LOG_PATH = os.path.join(LOG_DIR, "alert_events.csv")

ALERT_ON_FRAMES = 5
ALERT_OFF_FRAMES = 10
SCREENSHOT_COOLDOWN = 3.0


def is_center_inside_zone(box, zone):
    x1, y1, x2, y2 = box
    zx1, zy1, zx2, zy2 = zone

    cx = int((x1 + x2) / 2)
    cy = int((y1 + y2) / 2)

    inside = zx1 <= cx <= zx2 and zy1 <= cy <= zy2
    return inside, cx, cy


def send_command(arduino, command, last_command):
    if arduino is not None and command != last_command:
        arduino.write(command.encode())
        return command
    return last_command


print("Connecting to Arduino...")

try:
    arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"Connected to Arduino on {SERIAL_PORT}")
except Exception as e:
    arduino = None
    print("Could not connect to Arduino.")
    print(e)
    print("Detection will run without Arduino control.")

print("Loading YOLO model...")
model = YOLO("yolov8n.pt")
print("YOLO model loaded.")

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Could not open camera.")
    exit()

if not os.path.exists(EVENT_LOG_PATH):
    with open(EVENT_LOG_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp",
            "event",
            "class",
            "confidence",
            "center_x",
            "center_y",
            "screenshot"
        ])

alert_count = 0
clear_count = 0
alert_state = False
last_command = None
last_screenshot_time = 0

print("AI Safety Zone Monitor started.")
print("Press 'q' to quit.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Could not read frame.")
        break

    height, width, _ = frame.shape

    zone_x1 = int(width * 0.40)
    zone_y1 = int(height * 0.25)
    zone_x2 = int(width * 0.60)
    zone_y2 = int(height * 0.95)
    danger_zone = (zone_x1, zone_y1, zone_x2, zone_y2)

    results = model(frame, verbose=False)
    result = results[0]

    person_in_zone = False
    best_detection = None

    for box in result.boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        class_name = model.names[cls_id]

        if class_name != TARGET_CLASS:
            continue

        if conf < CONF_THRESHOLD:
            continue

        x1, y1, x2, y2 = box.xyxy[0].tolist()
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

        inside, cx, cy = is_center_inside_zone((x1, y1, x2, y2), danger_zone)

        if inside:
            person_in_zone = True
            best_detection = {
                "class_name": class_name,
                "conf": conf,
                "center_x": cx,
                "center_y": cy,
                "box": (x1, y1, x2, y2)
            }

        box_color = (0, 0, 255) if inside else (0, 255, 0)
        cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
        cv2.circle(frame, (cx, cy), 5, box_color, -1)

        cv2.putText(
            frame,
            f"{class_name} {conf:.2f}",
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            box_color,
            2
        )

    if person_in_zone:
        alert_count += 1
        clear_count = 0
    else:
        clear_count += 1
        alert_count = 0

    previous_alert_state = alert_state

    if alert_count >= ALERT_ON_FRAMES:
        alert_state = True

    if clear_count >= ALERT_OFF_FRAMES:
        alert_state = False

    if alert_state:
        last_command = send_command(arduino, "1", last_command)
    else:
        last_command = send_command(arduino, "0", last_command)

    zone_color = (0, 0, 255) if alert_state else (0, 255, 255)
    cv2.rectangle(frame, (zone_x1, zone_y1), (zone_x2, zone_y2), zone_color, 3)

    cv2.putText(
        frame,
        "DANGER ZONE",
        (zone_x1, zone_y1 - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        zone_color,
        2
    )

    if alert_state:
        status_text = "ALERT: PERSON IN DANGER ZONE"
        status_color = (0, 0, 255)
    else:
        status_text = "SAFE"
        status_color = (0, 255, 0)

    cv2.putText(
        frame,
        status_text,
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        status_color,
        2
    )

    if alert_state and not previous_alert_state and best_detection is not None:
        current_time = time.time()

        if current_time - last_screenshot_time >= SCREENSHOT_COOLDOWN:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            screenshot_name = f"alert_{timestamp}.jpg"
            screenshot_path = os.path.join(SCREENSHOT_DIR, screenshot_name)

            cv2.imwrite(screenshot_path, frame)
            last_screenshot_time = current_time

            with open(EVENT_LOG_PATH, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    time.strftime("%Y-%m-%d %H:%M:%S"),
                    "ALERT_START",
                    best_detection["class_name"],
                    f"{best_detection['conf']:.2f}",
                    best_detection["center_x"],
                    best_detection["center_y"],
                    screenshot_path
                ])

            print(f"ALERT saved: {screenshot_path}")

    cv2.imshow("AI Safety Zone Monitor", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

if arduino is not None:
    arduino.write(b"0")
    arduino.close()

cap.release()
cv2.destroyAllWindows()

print("Program finished.")
print(f"Event log saved to {EVENT_LOG_PATH}")