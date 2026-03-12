"""
Car Controller – Tkinter GUI
============================
Giao dien dieu khien xe ESP32 qua Wi-Fi HTTP.

Layout:
  [ IP: ___________  ] [Ket noi] [●]

       [   TIEN ↑   ]
  [TRAI ←] [DUNG ■] [PHAI →]
       [   LUI  ↓   ]

  [  AUTO  ]   [ MANUAL ]

  Log: ............................
"""

import tkinter as tk
from tkinter import font as tkfont
import threading
import time
import requests

# ── Cấu hình mặc định ──────────────────────────────────────
DEFAULT_IP    = "http://192.168.4.1"
PING_INTERVAL = 3.0   # giây – kiểm tra kết nối định kỳ
HOLD_INTERVAL = 0.15  # giây – gửi lệnh liên tục khi giữ nút
# ───────────────────────────────────────────────────────────


def send_cmd(url: str, cmd: str, timeout: float = 0.6) -> bool:
    """Gửi lệnh HTTP GET, trả về True nếu thành công."""
    try:
        requests.get(f"{url}/?State={cmd}", timeout=timeout)
        return True
    except requests.exceptions.RequestException:
        return False


class CarControllerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Car Controller – ESP32")
        self.resizable(False, False)
        self.configure(bg="#1e1e2e")

        self._esp_url   = tk.StringVar(value=DEFAULT_IP)
        self._connected = False
        self._hold_job  = None   # after() job khi giữ nút
        self._ping_job  = None

        self._build_ui()
        self._start_ping()

    # ── Xây giao diện ──────────────────────────────────────

    def _build_ui(self):
        PAD = 12

        # ─── Hàng 1: IP + Kết nối + Đèn trạng thái ───
        top = tk.Frame(self, bg="#1e1e2e")
        top.pack(fill="x", padx=PAD, pady=(PAD, 4))

        tk.Label(top, text="IP ESP32:", bg="#1e1e2e",
                 fg="#cdd6f4", font=("Segoe UI", 10)).pack(side="left")

        self._ip_entry = tk.Entry(top, textvariable=self._esp_url,
                                  width=22, font=("Consolas", 11),
                                  bg="#313244", fg="#cdd6f4",
                                  insertbackground="#cdd6f4", bd=0,
                                  relief="flat")
        self._ip_entry.pack(side="left", padx=(6, 8), ipady=4)

        tk.Button(top, text="Ket noi", command=self._manual_ping,
                  bg="#89b4fa", fg="#1e1e2e", font=("Segoe UI", 9, "bold"),
                  relief="flat", padx=8, pady=4,
                  cursor="hand2").pack(side="left", padx=(0, 8))

        self._led = tk.Canvas(top, width=18, height=18,
                              bg="#1e1e2e", highlightthickness=0)
        self._led.pack(side="left")
        self._dot = self._led.create_oval(2, 2, 16, 16, fill="#45475a")

        # ─── Divider ───
        tk.Frame(self, bg="#313244", height=1).pack(fill="x",
                                                     padx=PAD, pady=4)

        # ─── Phần nút điều khiển ───
        ctrl = tk.Frame(self, bg="#1e1e2e")
        ctrl.pack(padx=PAD, pady=4)

        btn_cfg = dict(font=("Segoe UI", 13, "bold"),
                       relief="flat", bd=0, cursor="hand2",
                       width=8, height=2)

        # Màu sắc từng lệnh
        C = {
            "F": ("#a6e3a1", "#1e1e2e"),   # xanh lá
            "B": ("#89b4fa", "#1e1e2e"),   # xanh dương
            "L": ("#f9e2af", "#1e1e2e"),   # vàng
            "R": ("#cba6f7", "#1e1e2e"),   # tím
            "S": ("#f38ba8", "#1e1e2e"),   # đỏ
            "A": ("#94e2d5", "#1e1e2e"),   # cyan
            "M": ("#a6adc8", "#1e1e2e"),   # xám
        }

        def make_btn(parent, text, cmd, row, col,
                     rowspan=1, colspan=1, hold=False):
            bg, fg = C[cmd]
            b = tk.Button(parent, text=text, bg=bg, fg=fg,
                          activebackground=bg, activeforeground=fg,
                          **btn_cfg)
            b.grid(row=row, column=col, rowspan=rowspan,
                   columnspan=colspan, padx=5, pady=5,
                   sticky="nsew")
            if hold:
                b.bind("<ButtonPress-1>",   lambda e: self._hold_start(cmd))
                b.bind("<ButtonRelease-1>", lambda e: self._hold_stop())
            else:
                b.bind("<ButtonRelease-1>", lambda e: self._send(cmd))
            return b

        # Hàng 0: Tiến
        make_btn(ctrl, "▲  TIEN",   "F", 0, 1, hold=True)
        # Hàng 1: Trái | Dừng | Phải
        make_btn(ctrl, "◄  TRAI",   "L", 1, 0, hold=True)
        make_btn(ctrl, "■  DUNG",   "S", 1, 1)
        make_btn(ctrl, "PHAI  ►",   "R", 1, 2, hold=True)
        # Hàng 2: Lùi
        make_btn(ctrl, "▼  LUI",    "B", 2, 1, hold=True)

        # ─── Hàng Auto / Manual ───
        mode_frame = tk.Frame(self, bg="#1e1e2e")
        mode_frame.pack(padx=PAD, pady=(0, 4))

        bg_a, fg_a = C["A"]
        bg_m, fg_m = C["M"]

        tk.Button(mode_frame, text="⚡ AUTO", bg=bg_a, fg=fg_a,
                  activebackground=bg_a, activeforeground=fg_a,
                  font=("Segoe UI", 11, "bold"), relief="flat",
                  width=10, height=2, cursor="hand2",
                  command=lambda: self._send("A")).pack(side="left",
                                                        padx=5, pady=5)

        tk.Button(mode_frame, text="✋ MANUAL", bg=bg_m, fg=fg_m,
                  activebackground=bg_m, activeforeground=fg_m,
                  font=("Segoe UI", 11, "bold"), relief="flat",
                  width=10, height=2, cursor="hand2",
                  command=lambda: self._send("M")).pack(side="left",
                                                        padx=5, pady=5)

        # ─── Divider ───
        tk.Frame(self, bg="#313244", height=1).pack(fill="x",
                                                     padx=PAD, pady=4)

        # ─── Log ───
        log_frame = tk.Frame(self, bg="#1e1e2e")
        log_frame.pack(fill="x", padx=PAD, pady=(0, PAD))

        tk.Label(log_frame, text="Log:", bg="#1e1e2e",
                 fg="#6c7086", font=("Segoe UI", 9)).pack(anchor="w")

        self._log_var = tk.StringVar(value="San sang.")
        tk.Label(log_frame, textvariable=self._log_var,
                 bg="#181825", fg="#a6adc8",
                 font=("Consolas", 9), anchor="w",
                 relief="flat", padx=8, pady=4).pack(fill="x")

    # ── Gửi lệnh ───────────────────────────────────────────

    def _get_url(self) -> str:
        url = self._esp_url.get().strip().rstrip("/")
        if not url.startswith("http"):
            url = "http://" + url
        return url

    def _send(self, cmd: str):
        url = self._get_url()
        self._log(f"Gui: {cmd}  ->  {url}")
        threading.Thread(target=self._do_send,
                         args=(url, cmd), daemon=True).start()

    def _do_send(self, url: str, cmd: str):
        ok = send_cmd(url, cmd)
        self._set_connected(ok)
        if not ok:
            self._log(f"[LOI] Khong gui duoc lenh {cmd}")

    # ── Giữ nút (hold) ─────────────────────────────────────

    def _hold_start(self, cmd: str):
        self._hold_stop()  # hủy job cũ nếu có
        self._send(cmd)
        self._schedule_hold(cmd)

    def _schedule_hold(self, cmd: str):
        self._hold_job = self.after(int(HOLD_INTERVAL * 1000),
                                    lambda: self._repeat_hold(cmd))

    def _repeat_hold(self, cmd: str):
        self._send(cmd)
        self._schedule_hold(cmd)

    def _hold_stop(self):
        if self._hold_job:
            self.after_cancel(self._hold_job)
            self._hold_job = None

    # ── Ping ───────────────────────────────────────────────

    def _start_ping(self):
        self._ping_job = self.after(int(PING_INTERVAL * 1000),
                                    self._ping_loop)

    def _ping_loop(self):
        url = self._get_url()
        threading.Thread(target=self._do_ping,
                         args=(url,), daemon=True).start()
        self._ping_job = self.after(int(PING_INTERVAL * 1000),
                                    self._ping_loop)

    def _manual_ping(self):
        url = self._get_url()
        self._log(f"Dang ket noi: {url} ...")
        threading.Thread(target=self._do_ping,
                         args=(url,), daemon=True).start()

    def _do_ping(self, url: str):
        ok = send_cmd(url, "PING", timeout=1.5)
        self._set_connected(ok)
        self._log("Ket noi OK" if ok else "Khong ket noi duoc")

    # ── Cập nhật UI (thread-safe) ──────────────────────────

    def _set_connected(self, ok: bool):
        self._connected = ok
        color = "#a6e3a1" if ok else "#f38ba8"
        self.after(0, lambda: self._led.itemconfig(self._dot, fill=color))

    def _log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.after(0, lambda: self._log_var.set(f"[{ts}] {msg}"))


def main():
    app = CarControllerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
