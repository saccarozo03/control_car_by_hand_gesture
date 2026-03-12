# Car Controller – ESP32 Wi-Fi Robot Car

Hệ thống điều khiển xe robot qua Wi-Fi gồm:
- **`gui.py`** – Giao diện nút bấm (Tkinter)
- **`hand_control.py`** – Điều khiển bằng cử chỉ tay (MediaPipe + Camera)
- **`control_car/control_car.ino`** – Firmware nạp vào ESP32

```
[PC: gui.py / hand_control.py] <-- Wi-Fi HTTP --> [ESP32] --> [L298N] --> [DC Motor]
         192.168.x.x                               192.168.4.1
```

---

## Phần cứng

| Linh kiện    | Vai trò                         |
|--------------|---------------------------------|
| ESP32 DevKit | Vi điều khiển, Web Server Wi-Fi |
| L298N        | Module điều khiển động cơ       |
| 2x DC Motor  | Bánh trái / phải                |

### Sơ đồ nối dây ESP32 – L298N

| Chức năng      | #define | GPIO  | Chân board |
|----------------|---------|-------|------------|
| Motor phải EN  | ENA     | GPIO14 | D14       |
| Motor trái EN  | ENB     | GPIO12 | D12       |
| Motor phải IN1 | IN_1    | GPIO15 | D15       |
| Motor phải IN2 | IN_2    | GPIO13 | D13       |
| Motor trái IN3 | IN_3    | GPIO2  | D2        |
| Motor trái IN4 | IN_4    | GPIO4  | D4        |

> **Luu y:** GPIO0 la nut BOOT tren ESP32, khong dung lam OUTPUT.

---

## Cai dat

### Buoc 1 – Cai Arduino IDE & board ESP32

1. Tai [Arduino IDE 2.x](https://www.arduino.cc/en/software)
2. Mo **File → Preferences → Additional boards manager URLs**, them:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
3. Vao **Tools → Board → Boards Manager**, tim `esp32`, cai **esp32 by Espressif Systems**

### Buoc 2 – Nap firmware vao ESP32

1. Mo Arduino IDE, mo file `control_car/control_car.ino`
2. **Tools → Board** → chon `ESP32 Dev Module`
3. **Tools → Port** → chon dung cong COM/USB
4. Nhan **Upload** (`Ctrl+U`)

### Buoc 3 – Cai Python & thu vien

#### Linux (Ubuntu/Debian)

```bash
# Cai tkinter (chi can 1 lan)
sudo apt-get install -y python3-tk

# Tao moi truong ao va cai thu vien
cd car_controller
python3 -m venv .venv
.venv/bin/pip install opencv-python mediapipe requests
```

#### Windows

```bat
REM Mo Command Prompt trong thu muc car_controller

python -m venv .venv
.venv\Scripts\pip install opencv-python mediapipe requests
```

> **Luu y Windows:** Python 3.9+ duoc khuyen nghi. Tai tai https://www.python.org/downloads/
> Khi cai chon "Add Python to PATH".
> Tkinter da co san trong Python Windows, khong can cai them.

---

## Chay ung dung

### Ket noi truoc

1. ESP32 khoi dong, phat Wi-Fi: **SSID:** `Loi giay ve sinh` | **Mat khau:** `12345678`
2. Ket noi PC vao Wi-Fi `Loi giay ve sinh`

### Giao dien nut bam (gui.py)

#### Linux
```bash
cd car_controller
.venv/bin/python gui.py
```

#### Windows
```bat
cd car_controller
.venv\Scripts\python gui.py
```

**Huong dan su dung:**
- Nhap IP ESP32 (mac dinh: `http://192.168.4.1`), nhan **Ket noi**
- Den trang thai: xanh la = ket noi OK, do = mat ket noi
- **TIEN / LUI / TRAI / PHAI**: giu nut de xe chay lien tuc
- **DUNG**: dung xe ngay lap tuc
- **AUTO**: ESP32 tu chay theo lo trinh lap san
- **MANUAL**: chuyen ve che do dieu khien tay

### Dieu khien cu chi tay (hand_control.py)

#### Linux
```bash
cd car_controller
.venv/bin/python hand_control.py
```

#### Windows
```bat
cd car_controller
.venv\Scripts\python hand_control.py
```

**Bang cu chi:**

| Cu chi                  | Lenh        |
|-------------------------|-------------|
| Ngon tro chi len        | Tien (F)    |
| Ngon tro chi xuong      | Lui (B)     |
| Ngon tro chi trai       | Re trai (L) |
| Ngon tro chi phai       | Re phai (R) |
| Mo ca ban tay           | Dung (S)    |
| Nam tay                 | Dung (S)    |
| Chu V (tro + giua)      | Auto (A)    |
| Ngon cai (thumbs up)    | Manual (M)  |

> Lan dau chay se tu dong tai model `hand_landmarker.task` (~6 MB).
> Nhan `Q` de thoat.

---

## Bang lenh HTTP

| Lenh | Chuc nang     | URL vi du                            |
|------|---------------|--------------------------------------|
| F    | Tien thang    | http://192.168.4.1/?State=F          |
| B    | Lui           | http://192.168.4.1/?State=B          |
| L    | Re trai       | http://192.168.4.1/?State=L          |
| R    | Re phai       | http://192.168.4.1/?State=R          |
| S    | Dung          | http://192.168.4.1/?State=S          |
| M    | Manual mode   | http://192.168.4.1/?State=M          |
| A    | Auto mode     | http://192.168.4.1/?State=A          |
| PING | Kiem tra      | http://192.168.4.1/?State=PING       |

---

## Xu ly su co

| Van de                          | Giai phap                                              |
|---------------------------------|--------------------------------------------------------|
| Den trang thai do (mat ket noi) | Kiem tra PC da ket noi Wi-Fi `Loi giay ve sinh` chua   |
| Xe khong phan hoi lenh          | Ping thu: `ping 192.168.4.1`                           |
| `python: command not found`     | Cai Python 3.9+ va chon "Add to PATH"                  |
| `No module named tkinter`       | Linux: `sudo apt-get install -y python3-tk`            |
| Camera khong mo duoc            | Kiem tra quyen truy cap camera, thu doi index (0→1)    |
| Upload Arduino that bai         | Kiem tra chon dung board va port COM                   |
| `ledcSetup` not declared        | Dung ESP32 Arduino core 3.x – file .ino da duoc sua    |

---

## Cau truc thu muc

```
car_controller/
├── gui.py                  # Giao dien Tkinter nut bam
├── hand_control.py         # Dieu khien cu chi tay (MediaPipe)
├── control_car/
│   └── control_car.ino     # Firmware ESP32
├── hand_landmarker.task    # Model MediaPipe (tu tai khi chay lan dau)
├── requirements.txt        # Danh sach thu vien Python
└── .venv/                  # Moi truong ao Python (sau khi cai dat)
```
