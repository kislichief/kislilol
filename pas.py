import base64
import io
import os
import threading
from socket import *
from tkinter import Canvas, filedialog

from customtkinter import *
from PIL import Image, ImageTk


class MainWindow(CTk):
    def __init__(self):
        super().__init__()
        self.geometry("800x500")
        self.title("НазароГрама")

        self.is_show_menu = False
        self.frame_width = 0
        self.menu_show_speed = 20
        self.username = None
        self.avatar_path = None
        self.sock = None
        self.avatars = {}

        self.frame = CTkFrame(self, width=200, height=self.winfo_height())
        self.frame.pack_propagate(False)
        self.frame.configure(width=0)
        self.frame.place(x=0, y=0)

        self.label = CTkLabel(self.frame, text="Ваше Ім`я")
        self.label.pack(pady=10)
        self.entry = CTkEntry(self.frame)
        self.entry.pack()

        self.update_name_btn = CTkButton(
            self.frame, text="Оновити нік🍔", command=self.update_username
        )
        self.update_name_btn.pack(pady=5)

        self.avatar_button = CTkButton(
            self.frame, text="Обрати аватар🧑", command=self.choose_avatar
        )
        self.avatar_button.pack(pady=10)

        self.label_theme = CTkOptionMenu(
            self.frame, values=["Темна", "Світла"], command=self.change_theme
        )
        self.label_theme.pack(side="bottom", pady=20)

        self.btn = CTkButton(self, text="👅", command=self.toggle_show_menu, width=30)
        self.btn.place(x=0, y=0)

        self.chat_field = CTkScrollableFrame(self, width=400, height=200)
        self.chat_field.place(x=0, y=30)

        self.message_input = CTkEntry(self, placeholder_text="Введіть повідомлення:", height=40)
        self.send_button = CTkButton(self, text="✈️", width=50, height=40, command=self.send_message)

        self.message_input.place(x=0, y=self.winfo_height() - 40)
        self.send_button.place(x=self.winfo_width() - 50, y=self.winfo_height() - 40)

        self.connect_to_server()
        self.adaptive_ui()

    def update_username(self):
        new_name = self.entry.get().strip()
        if new_name and new_name != self.username:
            old = self.username or "Користувач"
            self.username = new_name
            data = f"RENAME@{old}@{new_name}\n"
            try:
                self.sock.sendall(data.encode())
            except:
                pass
            self.add_message(f"Ви змінили нік на {new_name}", system=True)

    def choose_avatar(self):
        path = filedialog.askopenfilename(filetypes=[("Зображення", "*.png;*.jpg;*.jpeg;*.gif")])
        if path:
            self.avatar_path = path
            self.send_avatar()

    def send_avatar(self):
        if not self.username:
            self.username = self.entry.get().strip() or "Користувач"

        if self.avatar_path:
            with open(self.avatar_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode()
            filename = self.avatar_path.split("/")[-1]
            data = f"AVATAR@{self.username}@{filename}@{encoded}\n"
            try:
                self.sock.sendall(data.encode())
            except:
                self.add_message("❌ Не вдалося надіслати аватар", system=True)

    def get_avatar_image(self, data, size=(30, 30)):
        try:
            img = Image.open(io.BytesIO(data)).resize(size, Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(img)
        except:
            return None

    def connect_to_server(self):
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect(("localhost", 12345))
            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"❌ Не вдалося підключитися: {e}", system=True)

    def recv_message(self):
        buffer = ""
        while True:
            try:
                chunk = self.sock.recv(8192)
                if not chunk:
                    break
                buffer += chunk.decode(errors="ignore")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    self.handle_line(line.strip())
            except:
                break
        if self.sock:
            self.sock.close()

    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 3)
        msg_type = parts[0]

        if msg_type == "TEXT" and len(parts) >= 3:
            author = parts[1]
            message = parts[2]
            if author == "SYSTEM":
                self.add_message(message, system=True)
            else:
                self.add_message(message, username=author, self_message=(author == self.username))
        elif msg_type == "AVATAR" and len(parts) >= 4:
            author = parts[1]
            filename = parts[2]
            encoded = parts[3]
            try:
                data = base64.b64decode(encoded)
                self.avatars[author] = data
                self.add_message(f"{author} оновив аватар ({filename})", system=True)
            except:
                pass
        elif msg_type == "RENAME" and len(parts) >= 3:
            old = parts[1]
            new = parts[2]
            self.add_message(f"{old} змінив нік на {new}", system=True)
            if old in self.avatars:
                self.avatars[new] = self.avatars.pop(old)
        else:
            self.add_message(line, system=True)

    def send_message(self):
        text = self.message_input.get()
        if not text.strip():
            return
        if not self.username:
            self.username = self.entry.get().strip() or "Користувач"
        data = f"TEXT@{self.username}@{text}\n"
        try:
            self.sock.sendall(data.encode())
        except:
            pass
        self.add_message(text, username=self.username, self_message=True)
        self.message_input.delete(0, "end")

    def smooth_scroll_to_end(self, steps=10, delay=20):
        canvas = self.chat_field._parent_canvas
        start = canvas.yview()[0]
        end = 1.0
        diff = (end - start) / steps

        def step(i=0):
            if i < steps:
                canvas.yview_moveto(start + diff * (i + 1))
                self.after(delay, lambda: step(i + 1))

        step()

    def add_message(self, message, username=None, self_message=False, system=False):
        frame = CTkFrame(self.chat_field, fg_color="transparent")
        if self_message:
            frame.pack(anchor="e", pady=2, padx=5)
        elif system:
            frame.pack(anchor="center", pady=2, padx=5)
        else:
            frame.pack(anchor="w", pady=2, padx=5)

        if system:
            lbl_sys = CTkLabel(frame, text=message, font=("Arial", 11, "italic"), text_color="gray")
            lbl_sys.pack(anchor="center", pady=2)
            self.smooth_scroll_to_end()
            return

        if username and username in self.avatars:
            avatar_img = self.get_avatar_image(self.avatars[username])
            if avatar_img:
                lbl_img = CTkLabel(frame, image=avatar_img, text="")
                lbl_img.image = avatar_img
                lbl_img.pack(side="left" if not self_message else "right", padx=5)
        elif username == self.username and self.avatar_path:
            try:
                with open(self.avatar_path, "rb") as f:
                    data = f.read()
                avatar_img = self.get_avatar_image(data)
                if avatar_img:
                    lbl_img = CTkLabel(frame, image=avatar_img, text="")
                    lbl_img.image = avatar_img
                    lbl_img.pack(side="right", padx=5)
            except:
                pass

        current_mode = get_appearance_mode()
        if self_message:
            bg_color = "#e2ff07" if current_mode == "dark" else "#ff0000"
            text_color = "white"
        else:
            bg_color = "#2f4b7c" if current_mode == "dark" else "#ade8f4"
            text_color = "white" if current_mode == "dark" else "black"

        text_frame = CTkFrame(frame, fg_color=bg_color, corner_radius=10)
        text_frame.pack(side="right" if self_message else "left", padx=5, pady=(0, 5))

        if username:
            lbl_name = CTkLabel(
                text_frame, text=username, font=("Arial", 12, "bold"), text_color=text_color
            )
            lbl_name.pack(anchor="w", padx=5, pady=(2, 0))

        lbl_text = CTkLabel(
            text_frame,
            text=message,
            anchor="w",
            justify="left",
            wraplength=300,
            text_color=text_color,
        )
        lbl_text.pack(anchor="w", padx=5, pady=(0, 2))

        self.smooth_scroll_to_end()

    def toggle_show_menu(self):
        if self.is_show_menu:
            self.is_show_menu = False
            self.close_menu()
        else:
            self.is_show_menu = True
            self.show_menu()

    def show_menu(self):
        if self.frame_width <= 200:
            self.frame_width += self.menu_show_speed
            self.frame.configure(width=self.frame_width, height=self.winfo_height())
            if self.frame_width >= 30:
                self.btn.configure(width=self.frame_width, text="👅")
        if self.is_show_menu:
            self.after(20, self.show_menu)

    def close_menu(self):
        if self.frame_width >= 0:
            self.frame_width -= self.menu_show_speed
            self.frame.configure(width=self.frame_width)
            if self.frame_width >= 30:
                self.btn.configure(width=self.frame_width, text="👅")
        if not self.is_show_menu:
            self.after(20, self.close_menu)

    def change_theme(self, value):
        if value == "Темна":
            set_appearance_mode("dark")
        else:
            set_appearance_mode("light")

    def adaptive_ui(self):
        menu_width = self.frame.winfo_width()
        win_w = self.winfo_width()
        win_h = self.winfo_height()

        self.chat_field.configure(width=win_w - menu_width - 20, height=win_h - 40 - 50)
        self.chat_field.place(x=menu_width, y=30)

        self.message_input.configure(width=win_w - menu_width - self.send_button.winfo_width())
        self.message_input.place(x=menu_width, y=win_h - 40)

        self.send_button.place(
            x=win_w - self.send_button.winfo_width(), y=win_h - self.send_button.winfo_height()
        )

        self.after(20, self.adaptive_ui)


class OceanMainWindow(MainWindow):
    def __init__(self):
        super().__init__()

        self.title("KISLI")
        set_appearance_mode("dark")
        self.configure(fg_color="#003f5c")

        self.btn.configure(fg_color="#00b4d8", hover_color="#0077b6", text_color="white")
        self.send_button.configure(fg_color="#00b4d8", hover_color="#0077b6", text_color="white")
        self.message_input.configure(border_color="#00b4d8", fg_color="#2f4b7c", text_color="white")

        self.set_background_image("ocean_background.jpg")
        self.after(
            1000,
            lambda: self.add_message("KISLI", system=True),
        )

    def set_background_image(self, image_path):
        if os.path.exists(image_path):
            try:
                img = Image.open(image_path)
                img = img.resize((self.winfo_width(), self.winfo_height()))
                self.bg_image = ImageTk.PhotoImage(img)

                self.canvas_bg = Canvas(
                    self, width=self.winfo_width(), height=self.winfo_height(), highlightthickness=0
                )
                self.canvas_bg.place(x=0, y=0)
                self.canvas_bg.create_image(0, 0, anchor="nw", image=self.bg_image)
                self.canvas_bg.lower()
            except Exception as e:
                print(f"Не вдалося завантажити фон: {e}")


# --- Запуск ---
if __name__ == "__main__":
    win = OceanMainWindow()
    win.mainloop()
