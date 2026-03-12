"""
Hand Gesture Car Control – MediaPipe Tasks API + ESP32
=======================================================
Tương thích mediapipe >= 0.10.x

Cử chỉ --> Lệnh:
  ☝  Trỏ lên          --> Tiến  (F)
  ☟  Trỏ xuống        --> Lùi   (B)
  ☜  Trỏ sang trái    --> Trái  (L)
  ☞  Trỏ sang phải    --> Phải  (R)
  ✋  Mở cả bàn tay    --> Dừng  (S)
  ✊  Nắm tay          --> Dừng  (S)
  ✌  Chữ V (2 ngón)   --> Auto  (A)
  👍  Ngón cái         --> Manual(M)
"""

import os
os.environ["GLOG_minloglevel"]    = "3"   # ẩn log TensorFlow/MediaPipe
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"  # ẩn log TF Lite

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import requests
import math
import time
import threading
import urllib.request

# ── Cấu hình ──────────────────────────────────────────────
ESP32_URL     = "http://192.168.4.1"
SEND_INTERVAL = 0.15          # giây – tần suất gửi lệnh tối đa
CAMERA_INDEX  = 0             # đổi sang 1, 2... nếu dùng camera ngoài
MODEL_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "hand_landmarker.task")
MODEL_URL     = ("https://storage.googleapis.com/mediapipe-models/"
                 "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task")
# ──────────────────────────────────────────────────────────

# Kết nối xương bàn tay (21 điểm)
HAND_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17)
]

CMD_COLORS = {
    "F": (0, 200, 0),
    "B": (0, 100, 255),
    "L": (255, 200, 0),
    "R": (255, 0, 200),
    "S": (0, 0, 220),
    "A": (0, 220, 220),
    "M": (200, 200, 200)
}
CMD_LABELS = {
    "F": "TIEN",
    "B": "LUI",
    "L": "TRAI",
    "R": "PHAI",
    "S": "DUNG",
    "A": "AUTO",
    "M": "MANUAL"
}


def download_model():
    if os.path.exists(MODEL_PATH):
        return
    print("[INFO] Dang tai model hand_landmarker.task ...")
    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[INFO] Tai model xong.")
    except Exception as e:
        print(f"[ERROR] Khong tai duoc model: {e}")
        raise


def _d2(a, b) -> float:
    """Bình phương khoảng cách 2D giữa 2 landmark."""
    return (a.x - b.x) ** 2 + (a.y - b.y) ** 2


def get_fingers_up(lm: list, is_right: bool) -> list:
    """
    [thumb, index, middle, ring, pinky] – True nếu ngón duỗi ra.
    Dùng khoảng cách tip→cổ tay thay vì trục Y,
    nên nhận diện đúng kể cả khi chỉ XUỐNG / NGANG.
    """
    tips = [4, 8, 12, 16, 20]
    wrist = lm[0]
    fingers = []

    # Ngón cái: so sánh trục x theo chiều bàn tay
    if is_right:
        fingers.append(lm[4].x < lm[3].x)
    else:
        fingers.append(lm[4].x > lm[3].x)

    # 4 ngón còn lại: đầu ngón xa cổ tay hơn khớp pip → ngón duỗi
    for i in range(1, 5):
        fingers.append(_d2(lm[tips[i]], wrist) > _d2(lm[tips[i] - 2], wrist))

    return fingers


def get_index_direction(lm: list) -> str:
    """Hướng ngón trỏ: F / B / L / R."""
    dx =  lm[8].x - lm[5].x
    dy = -(lm[8].y - lm[5].y)   # đảo y vì trục y ảnh hướng xuống
    angle = math.degrees(math.atan2(dy, dx))

    if -45 <= angle <= 45:
        return "R"
    elif 45 < angle <= 135:
        return "F"
    elif -135 <= angle < -45:
        return "B"
    else:
        return "L"


def recognize_gesture(lm: list, is_right: bool) -> str:
    fingers = get_fingers_up(lm, is_right)
    count = sum(fingers)
    thumb, index, middle, ring, pinky = fingers

    if count == 5:                                          # ✋ Dừng
        return "S"
    if count == 0:                                          # ✊ Dừng
        return "S"
    if index and middle and not ring and not pinky and not thumb:   # ✌ Auto
        return "A"
    if thumb and not index and not middle and not ring and not pinky:  # 👍 Manual
        return "M"
    if index and not middle and not ring and not pinky:    # ☝ Hướng
        return get_index_direction(lm)
    return "S"


def _http_send(cmd: str):
    """Gửi lệnh HTTP trong thread riêng – không block main loop."""
    try:
        requests.get(f"{ESP32_URL}/?State={cmd}", timeout=0.4)
    except requests.exceptions.RequestException:
        pass


def send_command(cmd: str, last_cmd: str, last_time: float):
    now = time.time()
    if cmd != last_cmd or (now - last_time) >= SEND_INTERVAL:
        threading.Thread(target=_http_send, args=(cmd,), daemon=True).start()
        return cmd, now
    return last_cmd, last_time


def draw_hand(frame, landmarks):
    h, w = frame.shape[:2]
    pts = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]

    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, pts[a], pts[b], (80, 220, 80), 2)
    for pt in pts:
        cv2.circle(frame, pt, 5, (0, 255, 100), -1)


def draw_ui(frame, cmd: str, connected: bool):
    h, w = frame.shape[:2]
    color = CMD_COLORS.get(cmd, (255, 255, 255))
    label = CMD_LABELS.get(cmd, cmd)

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 110), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.45, frame, 0.55, 0, frame)

    cv2.putText(frame, label, (20, 78),
                cv2.FONT_HERSHEY_DUPLEX, 2.4, color, 3, cv2.LINE_AA)

    dot_color = (0, 220, 0) if connected else (0, 0, 220)
    cv2.circle(frame, (w - 30, 30), 12, dot_color, -1)
    cv2.putText(frame, "OK" if connected else "NO CONN", (w - 110, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, dot_color, 2)

    tips = [
        "F:len  B:xuong  L:trai  R:phai  S:mo/nam  A:chu-V  M:ngon-cai",
        "Nhan Q de thoat"
    ]
    for i, t in enumerate(tips):
        cv2.putText(frame, t, (10, h - 40 + i * 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (160, 160, 160), 1)


def create_detector() -> mp_vision.HandLandmarker:
    """Thử dùng GPU trước, fallback về CPU nếu không hỗ trợ."""
    HAND_OPTIONS = dict(
        running_mode=mp_vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.75,
        min_hand_presence_confidence=0.75,
        min_tracking_confidence=0.75,
    )
    for delegate, label in [
        (mp_python.BaseOptions.Delegate.GPU, "GPU"),
        (mp_python.BaseOptions.Delegate.CPU, "CPU"),
    ]:
        try:
            opts = mp_vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(
                    model_asset_path=MODEL_PATH,
                    delegate=delegate,
                ),
                **HAND_OPTIONS,
            )
            detector = mp_vision.HandLandmarker.create_from_options(opts)
            print(f"[INFO] MediaPipe chay tren: {label}")
            return detector
        except Exception as e:
            print(f"[INFO] {label} khong kha dung ({e}), thu tiep...")
    raise RuntimeError("Khong khoi tao duoc HandLandmarker")


def main():
    download_model()
    detector = create_detector()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"[ERROR] Khong mo duoc camera (index={CAMERA_INDEX})")
        return

    # Buffer = 1: chỉ giữ frame mới nhất, tránh đọc frame cũ gây lag
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    cam_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    cam_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[INFO] Camera resolution: {cam_w}x{cam_h}")

    WIN_NAME = "Hand Car Control - ESP32"
    cv2.namedWindow(WIN_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WIN_NAME, cam_w, cam_h)

    last_cmd  = ""
    last_time = 0.0
    start_ms  = int(time.time() * 1000)

    print(f"[INFO] Hand Control khoi dong | ESP32: {ESP32_URL}")
    print("[INFO] Nhan Q de thoat.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Khong doc duoc frame.")
            break

        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        timestamp_ms = int(time.time() * 1000) - start_ms
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result   = detector.detect_for_video(mp_image, timestamp_ms)

        cmd = "S"

        if result.hand_landmarks and result.handedness:
            lm         = result.hand_landmarks[0]
            handedness = result.handedness[0][0].category_name   # "Left" / "Right"
            is_right   = (handedness == "Right")

            draw_hand(frame, lm)
            cmd = recognize_gesture(lm, is_right)

        last_cmd, last_time = send_command(cmd, last_cmd, last_time)

        draw_ui(frame, cmd, connected=True)
        cv2.imshow(WIN_NAME, frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    try:
        requests.get(f"{ESP32_URL}/?State=S", timeout=1)
    except Exception:
        pass

    cap.release()
    cv2.destroyAllWindows()
    detector.close()
    print("[INFO] Da thoat.")


if __name__ == "__main__":
    main()
