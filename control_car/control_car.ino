// ============================================================
//  Sơ đồ nối dây ESP32 DevKit <--> L298N
// ============================================================
//  Chức năng        | #define | GPIO | Chân trên board ESP32
// ------------------|---------|------|----------------------
//  Motor phải EN    | ENA     | 14   | D14
//  Motor trái  EN   | ENB     | 12   | D12
//  Motor phải IN1   | IN_1    | 15   | D15
//  Motor phải IN2   | IN_2    | 13   | D13
//  Motor trái  IN3  | IN_3    | 2    | D2
//  Motor trái  IN4  | IN_4    | 4    | D4
// ============================================================
//  Lưu ý: GPIO0 là nút BOOT – KHÔNG dùng làm OUTPUT
// ============================================================

#define ENA  14  // D14 – PWM tốc độ motor phải (kênh LEDC 0)
#define ENB  12  // D12 – PWM tốc độ motor trái  (kênh LEDC 1)
#define IN_1 15  // D15 – Chiều motor phải (IN1 L298N)
#define IN_2 13  // D13 – Chiều motor phải (IN2 L298N)
#define IN_3  2  // D2  – Chiều motor trái  (IN3 L298N)
#define IN_4  4  // D4  – Chiều motor trái  (IN4 L298N)

#define PWM_FREQ      1000
#define PWM_RESOLUTION 10  // 10-bit: 0–1023

#include <WiFi.h>
#include <WebServer.h>

String command; // String to store app command state.
int speedCar = 800; // 400 - 1023.
int speed_Coeff = 3;

const char* ssid = "Loi giay ve sinh";
const char* pass = "12345678"; // Đã thêm dấu chấm phẩy

WebServer server(80);

// Biến trạng thái cho chế độ Auto
bool isAutoRunning = false;
unsigned long previousMillis = 0;
int autoStep = 0;
const long interval = 3000; // Thời gian cho mỗi bước (3 giây)

void setup() {
  // Cấu hình LEDC PWM cho ESP32 (core 3.x API)
  ledcAttach(ENA, PWM_FREQ, PWM_RESOLUTION);
  ledcAttach(ENB, PWM_FREQ, PWM_RESOLUTION);

  pinMode(IN_1, OUTPUT);
  pinMode(IN_2, OUTPUT);
  pinMode(IN_3, OUTPUT);
  pinMode(IN_4, OUTPUT);

  Serial.begin(115200);

  // Connecting WiFi
  WiFi.mode(WIFI_AP);
  WiFi.softAP(ssid, pass);
  IPAddress myIP = WiFi.softAPIP();
  Serial.print("AP IP address: ");
  Serial.println(myIP);

  // Starting WEB-server
  server.on("/", HTTP_handleRoot);
  server.onNotFound(HTTP_handleRoot);
  server.begin();
}

void goAhead() {
  digitalWrite(IN_1, LOW);
  digitalWrite(IN_2, HIGH);
  ledcWrite(ENA, speedCar);
  digitalWrite(IN_3, LOW);
  digitalWrite(IN_4, HIGH);
  ledcWrite(ENB, speedCar);
}

void goBack() {
  digitalWrite(IN_1, HIGH);
  digitalWrite(IN_2, LOW);
  ledcWrite(ENA, speedCar);
  digitalWrite(IN_3, HIGH);
  digitalWrite(IN_4, LOW);
  ledcWrite(ENB, speedCar);
}

void goRight() {
  digitalWrite(IN_1, LOW);
  digitalWrite(IN_2, HIGH);
  ledcWrite(ENA, speedCar / 2); // Giảm tốc độ bên phải để rẽ phải
  digitalWrite(IN_3, HIGH);
  digitalWrite(IN_4, LOW);
  ledcWrite(ENB, speedCar);
}

void goLeft() {
  digitalWrite(IN_1, HIGH);
  digitalWrite(IN_2, LOW);
  ledcWrite(ENA, speedCar);
  digitalWrite(IN_3, LOW);
  digitalWrite(IN_4, HIGH);
  ledcWrite(ENB, speedCar / 2); // Giảm tốc độ bên trái để rẽ trái
}

void stopRobot() {
  digitalWrite(IN_1, LOW);
  digitalWrite(IN_2, LOW);
  ledcWrite(ENA, 0);
  digitalWrite(IN_3, LOW);
  digitalWrite(IN_4, LOW);
  ledcWrite(ENB, 0);
}

void loop() {
  server.handleClient();
  unsigned long currentMillis = millis();

  if (server.hasArg("State")) {
    command = server.arg("State");
    Serial.println("Command received: " + command);
    
    if (command == "A" && !isAutoRunning) { // Bắt đầu chế độ Auto nếu chưa chạy
      isAutoRunning = true;
      autoStep = 0;
      previousMillis = currentMillis;
    }
    else if (command == "M") { // Chuyển về chế độ Manual
      isAutoRunning = false;
      stopRobot();
    }
    else if (command == "F") goAhead();
    else if (command == "B") goBack();
    else if (command == "L") goLeft();
    else if (command == "R") goRight();
    else if (command == "S") stopRobot();
  }

  // Chạy chế độ Auto không chặn
  if (isAutoRunning) {
    if (currentMillis - previousMillis >= interval) {
      previousMillis = currentMillis;
      switch (autoStep) {
        case 0:
          goAhead();
          break;
        case 1:
          goRight();
          break;
        case 2:
          goAhead();
          break;
        case 3:
          goRight();
          break;
        case 4:
          stopRobot();
          isAutoRunning = false; // Kết thúc Auto sau khi dừng
          break;
      }
      autoStep++;
    }
  }
}

void HTTP_handleRoot() {
  if (server.hasArg("State")) {
    Serial.println(server.arg("State"));
  }
  server.send(200, "text/html", "<html><body><h1>ESP32 Car Control</h1></body></html>");
  delay(1);
}
