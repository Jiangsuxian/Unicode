import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import re
import base64
import threading
import os
import qrcode
from PIL import Image, ImageTk
import time
import pyautogui
import keyboard
import yt_dlp

# 图标路径（请根据实际位置修改）
ICON_PATH = r"D:\Users\Administrator\Desktop\Unicode转换器\Unicode.ico"

# 初始化主题
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

# 统一字体
BUTTON_FONT = ("Microsoft YaHei", 14)
SWITCH_FONT = ("Microsoft YaHei", 12)
LABEL_FONT = ("Arial", 12)

# ---------- 右键菜单工具函数 ----------
def add_right_click_menu(widget):
    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="剪切", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_command(label="复制", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="粘贴", command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_separator()
    menu.add_command(label="删除", command=lambda: widget.event_generate("<<Clear>>"))
    menu.add_command(label="全选", command=lambda: widget.event_generate("<<SelectAll>>"))

    def popup(event):
        menu.post(event.x_root, event.y_root)

    widget.bind("<Button-3>", popup)

# ---------- Unicode 转换核心 ----------
def encode_to_unicode_escape(s: str) -> str:
    return ''.join(c if ord(c) < 128 else '\\u{:04x}'.format(ord(c)) for c in s)

def decode_unicode_escape(s: str) -> str:
    return re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), s)

# ---------- 主窗口功能 ----------
def convert():
    text = input_box.get("1.0", "end-1c").strip()
    if not text:
        output_box.delete("1.0", "end")
        output_box.insert("0.0", "请输入内容")
        return

    if '\\u' in text:
        try:
            result = decode_unicode_escape(text)
        except Exception as e:
            result = f"解码错误: {e}"
    else:
        try:
            result = encode_to_unicode_escape(text)
        except Exception as e:
            result = f"编码错误: {e}"

    output_box.delete("1.0", "end")
    output_box.insert("0.0", result)

def copy_output():
    result = output_box.get("1.0", "end-1c").strip()
    if result:
        root.clipboard_clear()
        root.clipboard_append(result)
        copy_btn.configure(text="✓ 已复制", fg_color="green")
        root.after(1500, lambda: copy_btn.configure(text="复制结果", fg_color=("gray75", "gray30")))

def clear_all():
    input_box.delete("1.0", "end")
    output_box.delete("1.0", "end")
    input_box.focus()

def toggle_theme():
    if theme_switch.get() == 1:
        ctk.set_appearance_mode("Dark")
    else:
        ctk.set_appearance_mode("Light")

# ---------- 图片转码窗口 ----------
def open_image_converter():
    conv_win = ctk.CTkToplevel(root)
    conv_win.title("图片转Base64")
    conv_win.geometry("600x580")
    conv_win.minsize(550, 530)
    conv_win.transient(root)
    conv_win.grab_set()
    # 设置图标
    try:
        conv_win.iconbitmap(ICON_PATH)
    except:
        pass  # 如果图标文件不存在，忽略错误

    tabview = ctk.CTkTabview(conv_win)
    tabview.pack(fill="both", expand=True, padx=10, pady=10)

    # 标签页1: 图片 → Base64
    tab1 = tabview.add("图片 → Base64")
    tab1.grid_rowconfigure(3, weight=1)
    tab1.grid_columnconfigure(0, weight=1)

    btn_frame1 = ctk.CTkFrame(tab1, fg_color="transparent")
    btn_frame1.grid(row=0, column=0, padx=10, pady=(10,0), sticky="ew")

    select_btn = ctk.CTkButton(btn_frame1, text="选择图片", width=100, font=BUTTON_FONT)
    select_btn.pack(side="left", padx=5)

    copy_btn1 = ctk.CTkButton(btn_frame1, text="复制Base64", width=100, state="disabled", font=BUTTON_FONT)
    copy_btn1.pack(side="left", padx=5)

    save_txt_btn = ctk.CTkButton(btn_frame1, text="保存为文本", width=100, state="disabled", font=BUTTON_FONT)
    save_txt_btn.pack(side="left", padx=5)

    path_label = ctk.CTkLabel(tab1, text="未选择文件", anchor="w", font=LABEL_FONT)
    path_label.grid(row=1, column=0, padx=10, pady=0, sticky="ew")

    option_frame1 = ctk.CTkFrame(tab1, fg_color="transparent", height=0)
    option_frame1.grid(row=2, column=0, padx=10, pady=0, sticky="ew")
    option_frame1.grid_propagate(False)

    base64_textbox = ctk.CTkTextbox(tab1, wrap="word", font=("Consolas", 12))
    base64_textbox.grid(row=3, column=0, padx=10, pady=(2,2), sticky="nsew")

    file_path_var = tk.StringVar()
    processing1 = False
    full_b64 = ""

    def select_image():
        nonlocal processing1
        if processing1:
            return
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff")]
        )
        if path:
            file_path_var.set(path)
            path_label.configure(text=os.path.basename(path))
            file_size = os.path.getsize(path)
            if file_size > 10 * 1024 * 1024:
                if not messagebox.askyesno("文件较大", "文件超过10MB，处理可能需要一些时间。是否继续？"):
                    return
            processing1 = True
            select_btn.configure(state="disabled", text="处理中...")
            copy_btn1.configure(state="disabled")
            save_txt_btn.configure(state="disabled")
            base64_textbox.delete("1.0", "end")
            base64_textbox.insert("0.0", "正在转换，请稍候...")
            threading.Thread(target=convert_to_base64_thread, args=(path,), daemon=True).start()

    def convert_to_base64_thread(path):
        nonlocal full_b64
        try:
            with open(path, "rb") as img_file:
                full_b64 = base64.b64encode(img_file.read()).decode('utf-8')
            conv_win.after(0, lambda: handle_long_b64(full_b64))
        except Exception as e:
            conv_win.after(0, lambda: show_error1("转换失败", str(e)))

    THRESHOLD = 1000

    def handle_long_b64(b64_str):
        nonlocal processing1, full_b64
        for widget in option_frame1.winfo_children():
            widget.destroy()
        option_frame1.configure(height=0)

        b64_len = len(b64_str)
        if b64_len > THRESHOLD:
            preview = b64_str[:THRESHOLD] + f"\n\n... (剩余 {b64_len - THRESHOLD} 字符未显示) ..."
            base64_textbox.delete("1.0", "end")
            base64_textbox.insert("0.0", preview)

            option_frame1.configure(height=None)
            msg = f"Base64字符串较长（{b64_len} 字符），当前仅显示前{THRESHOLD}字符。\n请选择操作："
            label = ctk.CTkLabel(option_frame1, text=msg, wraplength=500, justify="left", font=LABEL_FONT)
            label.pack(side="top", pady=2)

            btn_frame = ctk.CTkFrame(option_frame1, fg_color="transparent")
            btn_frame.pack(pady=2)

            def show_full():
                base64_textbox.delete("1.0", "end")
                base64_textbox.insert("0.0", b64_str)
                for w in option_frame1.winfo_children():
                    w.destroy()
                option_frame1.configure(height=0)
                copy_btn1.configure(state="normal")
                save_txt_btn.configure(state="normal")

            def save_as_txt():
                save_path = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
                )
                if save_path:
                    try:
                        with open(save_path, "w", encoding="utf-8") as f:
                            f.write(b64_str)
                        messagebox.showinfo("成功", f"Base64已保存至:\n{save_path}")
                    except Exception as e:
                        messagebox.showerror("错误", f"保存失败: {e}")
                copy_btn1.configure(state="normal")
                save_txt_btn.configure(state="normal")

            show_btn = ctk.CTkButton(btn_frame, text="显示完整内容", command=show_full, width=120, font=BUTTON_FONT)
            show_btn.pack(side="left", padx=5)

            save_btn = ctk.CTkButton(btn_frame, text="保存为文本", command=save_as_txt, width=120, font=BUTTON_FONT)
            save_btn.pack(side="left", padx=5)

        else:
            base64_textbox.delete("1.0", "end")
            base64_textbox.insert("0.0", b64_str)
            copy_btn1.configure(state="normal")
            save_txt_btn.configure(state="normal")

        select_btn.configure(state="normal", text="选择图片")
        processing1 = False

    def show_error1(title, msg):
        nonlocal processing1
        messagebox.showerror(title, msg)
        select_btn.configure(state="normal", text="选择图片")
        copy_btn1.configure(state="disabled")
        save_txt_btn.configure(state="disabled")
        base64_textbox.delete("1.0", "end")
        processing1 = False

    def copy_base64():
        b64 = full_b64 if full_b64 else base64_textbox.get("1.0", "end-1c").strip()
        if b64 and not b64.startswith("正在转换"):
            conv_win.clipboard_clear()
            conv_win.clipboard_append(b64)
            copy_btn1.configure(text="✓ 已复制", fg_color="green")
            conv_win.after(1500, lambda: copy_btn1.configure(text="复制Base64", fg_color=("gray75", "gray30")))

    def save_as_txt_handler():
        b64 = full_b64 if full_b64 else base64_textbox.get("1.0", "end-1c").strip()
        if b64 and not b64.startswith("正在转换"):
            save_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
            )
            if save_path:
                try:
                    with open(save_path, "w", encoding="utf-8") as f:
                        f.write(b64)
                    messagebox.showinfo("成功", f"Base64已保存至:\n{save_path}")
                except Exception as e:
                    messagebox.showerror("错误", f"保存失败: {e}")

    select_btn.configure(command=select_image)
    copy_btn1.configure(command=copy_base64)
    save_txt_btn.configure(command=save_as_txt_handler)

    # 标签页2: Base64 → 图片
    tab2 = tabview.add("Base64 → 图片")
    tab2.grid_rowconfigure(2, weight=1)
    tab2.grid_columnconfigure(0, weight=1)

    btn_frame2 = ctk.CTkFrame(tab2, fg_color="transparent")
    btn_frame2.grid(row=0, column=0, padx=10, pady=(10,0), sticky="ew")

    save_btn = ctk.CTkButton(btn_frame2, text="保存为图片", width=120, font=BUTTON_FONT)
    save_btn.pack(side="left", padx=5)

    paste_btn = ctk.CTkButton(btn_frame2, text="粘贴", width=80, font=BUTTON_FONT)
    paste_btn.pack(side="left", padx=5)

    b64_input_label = ctk.CTkLabel(tab2, text="输入Base64字符串:", anchor="w", font=LABEL_FONT)
    b64_input_label.grid(row=1, column=0, padx=10, pady=(0,0), sticky="ew")

    b64_input_text = ctk.CTkTextbox(tab2, wrap="word", font=("Consolas", 12), height=150)
    b64_input_text.grid(row=2, column=0, padx=10, pady=(2,2), sticky="nsew")

    option_frame2 = ctk.CTkFrame(tab2, fg_color="transparent", height=0)
    option_frame2.grid(row=3, column=0, padx=10, pady=0, sticky="ew")
    option_frame2.grid_propagate(False)

    full_input_b64 = ""
    processing2 = False

    def paste_handler():
        nonlocal full_input_b64, processing2
        if processing2:
            return
        try:
            clipboard = conv_win.clipboard_get()
        except:
            return

        for widget in option_frame2.winfo_children():
            widget.destroy()
        option_frame2.configure(height=0)

        if len(clipboard) > THRESHOLD:
            full_input_b64 = clipboard
            b64_input_text.delete("1.0", "end")
            preview = clipboard[:THRESHOLD] + f"\n\n... (剩余 {len(clipboard) - THRESHOLD} 字符未显示) ..."
            b64_input_text.insert("0.0", preview)

            option_frame2.configure(height=None)
            msg = f"粘贴的Base64较长（{len(clipboard)} 字符），当前仅显示前{THRESHOLD}字符。\n请选择操作："
            label = ctk.CTkLabel(option_frame2, text=msg, wraplength=500, justify="left", font=LABEL_FONT)
            label.pack(side="top", pady=2)

            btn_frame = ctk.CTkFrame(option_frame2, fg_color="transparent")
            btn_frame.pack(pady=2)

            def show_full():
                nonlocal full_input_b64
                b64_input_text.delete("1.0", "end")
                b64_input_text.insert("0.0", full_input_b64)
                full_input_b64 = ""
                for w in option_frame2.winfo_children():
                    w.destroy()
                option_frame2.configure(height=0)

            def save_as_txt():
                nonlocal full_input_b64
                save_path = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
                )
                if save_path:
                    try:
                        with open(save_path, "w", encoding="utf-8") as f:
                            f.write(full_input_b64)
                        messagebox.showinfo("成功", f"Base64已保存至:\n{save_path}")
                    except Exception as e:
                        messagebox.showerror("错误", f"保存失败: {e}")
                for w in option_frame2.winfo_children():
                    w.destroy()
                option_frame2.configure(height=0)

            show_btn = ctk.CTkButton(btn_frame, text="显示完整内容", command=show_full, width=120, font=BUTTON_FONT)
            show_btn.pack(side="left", padx=5)

            save_btn2 = ctk.CTkButton(btn_frame, text="保存为文本", command=save_as_txt, width=120, font=BUTTON_FONT)
            save_btn2.pack(side="left", padx=5)
        else:
            b64_input_text.insert("insert", clipboard)
            full_input_b64 = ""

    def on_key(event):
        nonlocal full_input_b64
        full_input_b64 = ""
        for w in option_frame2.winfo_children():
            w.destroy()
        option_frame2.configure(height=0)

    b64_input_text.bind("<Key>", on_key)

    menu2 = tk.Menu(b64_input_text, tearoff=0)
    menu2.add_command(label="剪切", command=lambda: b64_input_text.event_generate("<<Cut>>"))
    menu2.add_command(label="复制", command=lambda: b64_input_text.event_generate("<<Copy>>"))
    menu2.add_command(label="粘贴", command=paste_handler)
    menu2.add_separator()
    menu2.add_command(label="删除", command=lambda: b64_input_text.event_generate("<<Clear>>"))
    menu2.add_command(label="全选", command=lambda: b64_input_text.event_generate("<<SelectAll>>"))

    def popup2(event):
        menu2.post(event.x_root, event.y_root)

    b64_input_text.bind("<Button-3>", popup2)
    b64_input_text.bind("<Control-v>", lambda e: paste_handler())
    paste_btn.configure(command=paste_handler)

    def save_image_from_base64():
        nonlocal processing2
        if processing2:
            return
        b64_str = full_input_b64 if full_input_b64 else b64_input_text.get("1.0", "end-1c").strip()
        if not b64_str:
            messagebox.showwarning("警告", "请输入Base64字符串")
            return
        if b64_str.startswith("data:image"):
            b64_str = b64_str.split(",", 1)[-1]
        save_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png"), ("JPEG图片", "*.jpg"), ("所有文件", "*.*")]
        )
        if not save_path:
            return
        processing2 = True
        save_btn.configure(state="disabled", text="保存中...")
        threading.Thread(target=save_image_thread, args=(b64_str, save_path), daemon=True).start()

    def save_image_thread(b64_str, save_path):
        try:
            img_data = base64.b64decode(b64_str)
            with open(save_path, "wb") as f:
                f.write(img_data)
            conv_win.after(0, lambda: save_success(save_path))
        except Exception as e:
            conv_win.after(0, lambda: save_error(str(e)))

    def save_success(save_path):
        nonlocal processing2
        messagebox.showinfo("成功", f"图片已保存至:\n{save_path}")
        save_btn.configure(state="normal", text="保存为图片")
        processing2 = False

    def save_error(err_msg):
        nonlocal processing2
        messagebox.showerror("错误", f"解码失败: {err_msg}")
        save_btn.configure(state="normal", text="保存为图片")
        processing2 = False

    save_btn.configure(command=save_image_from_base64)

# ---------- 更多功能窗口（包含所有扩展功能）----------
def open_more_functions():
    more_win = ctk.CTkToplevel(root)
    more_win.title("更多功能")
    more_win.geometry("700x720")
    more_win.minsize(650, 650)
    more_win.transient(root)
    more_win.grab_set()
    # 设置图标
    try:
        more_win.iconbitmap(ICON_PATH)
    except:
        pass

    def on_close():
        keyboard.unhook_all_hotkeys()
        more_win.destroy()
    more_win.protocol("WM_DELETE_WINDOW", on_close)

    tabview = ctk.CTkTabview(more_win)
    tabview.pack(fill="both", expand=True, padx=10, pady=10)

    # ========== 图片转二维码 ==========
    tab_img = tabview.add("图片转二维码")
    tab_img.grid_rowconfigure(4, weight=1)
    tab_img.grid_columnconfigure(0, weight=1)

    img_path_label = ctk.CTkLabel(tab_img, text="未选择图片", anchor="w", font=LABEL_FONT)
    img_path_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="ew")

    select_img_btn = ctk.CTkButton(tab_img, text="选择图片", font=BUTTON_FONT)
    select_img_btn.grid(row=1, column=0, padx=10, pady=5, sticky="w")

    img_preview_label = ctk.CTkLabel(tab_img, text="Base64预览 (前200字符)", anchor="w", font=LABEL_FONT)
    img_preview_label.grid(row=2, column=0, padx=10, pady=(5,0), sticky="w")

    img_preview_text = ctk.CTkTextbox(tab_img, height=80, font=("Consolas", 10))
    img_preview_text.grid(row=3, column=0, padx=10, pady=5, sticky="ew")

    img_qr_label = ctk.CTkLabel(tab_img, text="", anchor="center")
    img_qr_label.grid(row=4, column=0, padx=10, pady=10)

    save_img_qr_btn = ctk.CTkButton(tab_img, text="保存二维码", state="disabled", font=BUTTON_FONT)
    save_img_qr_btn.grid(row=5, column=0, padx=10, pady=5)

    current_qr_image = None

    def select_image_for_qr():
        nonlocal current_qr_image
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif")]
        )
        if not path:
            return
        img_path_label.configure(text=os.path.basename(path))
        try:
            with open(path, "rb") as f:
                data = f.read()
            b64_str = base64.b64encode(data).decode('utf-8')
            total_len = len(b64_str)
            img_preview_label.configure(text=f"Base64预览 (前200字符，总长度{total_len})")
            img_preview_text.delete("1.0", "end")
            preview = b64_str[:200] + ("..." if total_len > 200 else "")
            img_preview_text.insert("0.0", preview)
            generate_qr(b64_str, img_qr_label, save_img_qr_btn)
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败: {e}")

    def generate_qr(data_str, qr_label, save_btn):
        nonlocal current_qr_image
        if len(data_str) > 2000:
            if not messagebox.askyesno("数据过长", f"数据长度 {len(data_str)} 字符，可能超出二维码容量。继续生成可能导致无法扫描。是否继续？"):
                return
        try:
            qr = qrcode.QRCode(version=None, box_size=5, border=2)
            qr.add_data(data_str)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            current_qr_image = img
            img_tk = ImageTk.PhotoImage(img.resize((200, 200)))
            qr_label.configure(image=img_tk, text="")
            qr_label.image = img_tk
            save_btn.configure(state="normal")
        except Exception as e:
            messagebox.showerror("二维码生成失败", str(e))

    def save_qr():
        nonlocal current_qr_image
        if current_qr_image is None:
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG图片", "*.png")])
        if save_path:
            current_qr_image.save(save_path)
            messagebox.showinfo("成功", f"二维码已保存至:\n{save_path}")

    select_img_btn.configure(command=select_image_for_qr)
    save_img_qr_btn.configure(command=save_qr)

    # ========== 网站转二维码 ==========
    tab_url = tabview.add("网站转二维码")
    tab_url.grid_rowconfigure(2, weight=1)
    tab_url.grid_columnconfigure(0, weight=1)

    url_label = ctk.CTkLabel(tab_url, text="输入网址:", anchor="w", font=LABEL_FONT)
    url_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="w")
    url_entry = ctk.CTkEntry(tab_url, width=400, font=("Consolas", 12))
    url_entry.grid(row=1, column=0, padx=10, pady=5, sticky="w")

    url_qr_label = ctk.CTkLabel(tab_url, text="", anchor="center")
    url_qr_label.grid(row=2, column=0, padx=10, pady=10)

    generate_url_btn = ctk.CTkButton(tab_url, text="生成二维码", font=BUTTON_FONT)
    generate_url_btn.grid(row=3, column=0, padx=10, pady=5, sticky="w")

    save_url_qr_btn = ctk.CTkButton(tab_url, text="保存二维码", state="disabled", font=BUTTON_FONT)
    save_url_qr_btn.grid(row=4, column=0, padx=10, pady=5)

    current_url_qr = None

    def generate_url_qr():
        nonlocal current_url_qr
        url = url_entry.get().strip()
        if not url:
            messagebox.showwarning("警告", "请输入网址")
            return
        try:
            qr = qrcode.QRCode(version=None, box_size=5, border=2)
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            current_url_qr = img
            img_tk = ImageTk.PhotoImage(img.resize((200, 200)))
            url_qr_label.configure(image=img_tk, text="")
            url_qr_label.image = img_tk
            save_url_qr_btn.configure(state="normal")
        except Exception as e:
            messagebox.showerror("二维码生成失败", str(e))

    def save_url_qr():
        nonlocal current_url_qr
        if current_url_qr is None:
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG图片", "*.png")])
        if save_path:
            current_url_qr.save(save_path)
            messagebox.showinfo("成功", f"二维码已保存至:\n{save_path}")

    generate_url_btn.configure(command=generate_url_qr)
    save_url_qr_btn.configure(command=save_url_qr)

    # ========== 消息连发（极速版，默认1e-9秒） ==========
    tab_msg = tabview.add("消息连发")
    tab_msg.grid_rowconfigure(6, weight=1)
    tab_msg.grid_columnconfigure(0, weight=1)

    tip_label = ctk.CTkLabel(tab_msg, text="请将光标放在聊天输入框内，然后按 F6 启动（延迟2秒后开始），F7 停止", wraplength=500, font=LABEL_FONT, text_color="gray")
    tip_label.grid(row=0, column=0, padx=10, pady=(10,5), sticky="w")

    msg_label = ctk.CTkLabel(tab_msg, text="消息内容 (留空则使用当前剪贴板内容):", anchor="w", font=LABEL_FONT)
    msg_label.grid(row=1, column=0, padx=10, pady=(5,0), sticky="w")
    msg_text = ctk.CTkTextbox(tab_msg, height=80, font=("Microsoft YaHei", 12))
    msg_text.grid(row=2, column=0, padx=10, pady=5, sticky="ew")

    interval_frame = ctk.CTkFrame(tab_msg, fg_color="transparent")
    interval_frame.grid(row=3, column=0, padx=10, pady=5, sticky="w")
    interval_label = ctk.CTkLabel(interval_frame, text="发送间隔 (秒，可极小如0.000000001):", font=LABEL_FONT)
    interval_label.pack(side="left", padx=5)
    interval_entry = ctk.CTkEntry(interval_frame, width=100, font=("Consolas", 12))
    interval_entry.insert(0, "0.000000001")
    interval_entry.pack(side="left", padx=5)

    hotkey_label = ctk.CTkLabel(tab_msg, text="热键: F6 启动 | F7 停止", font=SWITCH_FONT)
    hotkey_label.grid(row=4, column=0, padx=10, pady=5, sticky="w")

    status_label_msg = ctk.CTkLabel(tab_msg, text="状态: 停止", font=SWITCH_FONT)
    status_label_msg.grid(row=5, column=0, padx=10, pady=5, sticky="w")

    msg_sending = False
    msg_stop_event = threading.Event()

    def msg_send_loop():
        nonlocal msg_sending
        time.sleep(2)  # 延迟2秒以便切换窗口
        try:
            interval = float(interval_entry.get())
        except:
            interval = 0.000000001
        msg = msg_text.get("1.0", "end-1c").strip()
        # 如果指定了消息，则预先设置剪贴板（只设置一次）
        if msg:
            root.clipboard_clear()
            root.clipboard_append(msg)
            time.sleep(0.05)  # 确保剪贴板设置完成
        while msg_sending and not msg_stop_event.is_set():
            try:
                pyautogui.hotkey('ctrl', 'v')
                # 移除固定延时，仅保留用户设定的间隔
                pyautogui.press('enter')
            except Exception as e:
                more_win.after(0, lambda e=e: messagebox.showerror("错误", f"发送失败: {e}"))
                break
            time.sleep(interval)
        msg_sending = False
        more_win.after(0, lambda: status_label_msg.configure(text="状态: 停止"))

    def msg_start():
        nonlocal msg_sending, msg_stop_event
        if msg_sending:
            return
        msg_sending = True
        msg_stop_event.clear()
        status_label_msg.configure(text="状态: 启动中 (2秒后开始)...")
        threading.Thread(target=msg_send_loop, daemon=True).start()

    def msg_stop():
        nonlocal msg_sending
        msg_sending = False
        msg_stop_event.set()
        status_label_msg.configure(text="状态: 停止")

    keyboard.add_hotkey('f6', msg_start)
    keyboard.add_hotkey('f7', msg_stop)

    # ========== 连点器（极速版，默认1e-9秒） ==========
    tab_click = tabview.add("连点器")
    tab_click.grid_rowconfigure(5, weight=1)
    tab_click.grid_columnconfigure(0, weight=1)

    click_tip = ctk.CTkLabel(tab_click, text="按 Alt+F6 启动连点，Alt+F7 停止。默认左键点击。", wraplength=500, font=LABEL_FONT, text_color="gray")
    click_tip.grid(row=0, column=0, padx=10, pady=(10,5), sticky="w")

    click_interval_frame = ctk.CTkFrame(tab_click, fg_color="transparent")
    click_interval_frame.grid(row=1, column=0, padx=10, pady=5, sticky="w")
    click_interval_label = ctk.CTkLabel(click_interval_frame, text="点击间隔 (秒，可极小如0.000000001):", font=LABEL_FONT)
    click_interval_label.pack(side="left", padx=5)
    click_interval_entry = ctk.CTkEntry(click_interval_frame, width=100, font=("Consolas", 12))
    click_interval_entry.insert(0, "0.000000001")
    click_interval_entry.pack(side="left", padx=5)

    click_hotkey_label = ctk.CTkLabel(tab_click, text="热键: Alt+F6 启动 | Alt+F7 停止", font=SWITCH_FONT)
    click_hotkey_label.grid(row=2, column=0, padx=10, pady=5, sticky="w")

    status_label_click = ctk.CTkLabel(tab_click, text="状态: 停止", font=SWITCH_FONT)
    status_label_click.grid(row=3, column=0, padx=10, pady=5, sticky="w")

    clicking = False
    click_stop_event = threading.Event()

    def click_loop():
        nonlocal clicking
        time.sleep(2)
        try:
            interval = float(click_interval_entry.get())
        except:
            interval = 0.000000001
        while clicking and not click_stop_event.is_set():
            try:
                pyautogui.click()
            except Exception as e:
                more_win.after(0, lambda e=e: messagebox.showerror("错误", f"连点失败: {e}"))
                break
            time.sleep(interval)
        clicking = False
        more_win.after(0, lambda: status_label_click.configure(text="状态: 停止"))

    def click_start():
        nonlocal clicking, click_stop_event
        if clicking:
            return
        clicking = True
        click_stop_event.clear()
        status_label_click.configure(text="状态: 启动中 (2秒后开始)...")
        threading.Thread(target=click_loop, daemon=True).start()

    def click_stop():
        nonlocal clicking
        clicking = False
        click_stop_event.set()
        status_label_click.configure(text="状态: 停止")

    keyboard.add_hotkey('alt+f6', click_start)
    keyboard.add_hotkey('alt+f7', click_stop)

    # ========== 无水印视频下载（多浏览器支持 + 手动导出提示） ==========
    tab_video = tabview.add("无水印视频下载")
    tab_video.grid_rowconfigure(5, weight=1)
    tab_video.grid_columnconfigure(0, weight=1)

    video_tip = ctk.CTkLabel(tab_video, text="输入视频网址，点击下载即可保存原视频（无水印）", wraplength=500, font=LABEL_FONT, text_color="gray")
    video_tip.grid(row=0, column=0, padx=10, pady=(10,5), sticky="w")

    url_label_video = ctk.CTkLabel(tab_video, text="视频网址:", anchor="w", font=LABEL_FONT)
    url_label_video.grid(row=1, column=0, padx=10, pady=(5,0), sticky="w")
    url_entry_video = ctk.CTkEntry(tab_video, width=450, font=("Consolas", 12))
    url_entry_video.grid(row=2, column=0, padx=10, pady=5, sticky="w")

    # 浏览器选择选项
    browser_frame = ctk.CTkFrame(tab_video, fg_color="transparent")
    browser_frame.grid(row=3, column=0, padx=10, pady=5, sticky="w")
    browser_label = ctk.CTkLabel(browser_frame, text="选择浏览器:", font=LABEL_FONT)
    browser_label.pack(side="left", padx=5)
    browser_var = tk.StringVar(value="edge")
    browser_menu = ctk.CTkOptionMenu(browser_frame, values=["edge", "chrome", "firefox", "手动导出cookies"], variable=browser_var, font=SWITCH_FONT)
    browser_menu.pack(side="left", padx=5)

    download_btn = ctk.CTkButton(tab_video, text="选择保存位置并下载", font=BUTTON_FONT)
    download_btn.grid(row=4, column=0, padx=10, pady=10, sticky="w")

    video_status = ctk.CTkLabel(tab_video, text="状态: 就绪", font=SWITCH_FONT)
    video_status.grid(row=5, column=0, padx=10, pady=5, sticky="w")

    def start_video_download():
        url = url_entry_video.get().strip()
        if not url:
            messagebox.showwarning("警告", "请输入视频网址")
            return
        
        # 自动提取文本中的第一个http链接
        url_match = re.search(r'https?://[^\s]+', url)
        if url_match:
            url = url_match.group(0)
            url_entry_video.delete(0, tk.END)
            url_entry_video.insert(0, url)
        
        save_path = filedialog.askdirectory(title="选择保存视频的文件夹")
        if not save_path:
            return
        download_btn.configure(state="disabled", text="下载中...")
        video_status.configure(text="状态: 正在获取视频信息...")
        threading.Thread(target=download_video, args=(url, save_path, browser_var.get()), daemon=True).start()

    def download_video(url, save_path, browser):
        try:
            # 根据选择的浏览器设置cookies选项
            if browser == "手动导出cookies":
                # 提示用户手动导出cookies
                more_win.after(0, lambda: messagebox.showinfo("提示", 
                    "请先使用浏览器扩展导出cookies为cookies.txt文件，\n"
                    "并将文件放在程序同目录下。\n"
                    "导出工具：Get cookies.txt (Chrome/Edge/Firefox)"))
                # 尝试使用cookiefile
                if os.path.exists("cookies.txt"):
                    ydl_opts = {
                        'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                        'quiet': True,
                        'no_warnings': True,
                        'cookiefile': 'cookies.txt',
                    }
                else:
                    more_win.after(0, lambda: download_error("未找到cookies.txt文件，请先导出"))
                    return
            else:
                ydl_opts = {
                    'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                    'quiet': True,
                    'no_warnings': True,
                    'cookiesfrombrowser': (browser,),
                }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
            more_win.after(0, lambda f=filename: download_success(f"下载完成：{os.path.basename(f)}"))
        except Exception as e:
            more_win.after(0, lambda err=str(e): download_error(err))

    def download_success(msg):
        download_btn.configure(state="normal", text="选择保存位置并下载")
        video_status.configure(text="状态: 下载成功")
        messagebox.showinfo("成功", msg)

    def download_error(err):
        download_btn.configure(state="normal", text="选择保存位置并下载")
        video_status.configure(text="状态: 下载失败")
        messagebox.showerror("错误", f"下载失败: {err}\n\n提示：可尝试更换浏览器或手动导出cookies。")

    download_btn.configure(command=start_video_download)

# ---------- 追踪功能窗口 ----------
class ClipboardTracker:
    def __init__(self, parent):
        self.window = ctk.CTkToplevel(parent)
        self.window.title("追踪 - 自动转换Unicode")
        self.window.geometry("400x200")
        self.window.transient(parent)
        self.window.grab_set()
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        # 设置图标
        try:
            self.window.iconbitmap(ICON_PATH)
        except:
            pass

        self.tracking = False
        self.after_id = None
        self.last_text = ""

        label = ctk.CTkLabel(self.window, text="开启后，复制的文字会自动转换为 \\uXXXX 格式并存入剪贴板", wraplength=350, font=LABEL_FONT)
        label.pack(pady=20)

        self.status_label = ctk.CTkLabel(self.window, text="状态: 停止", font=SWITCH_FONT)
        self.status_label.pack(pady=5)

        self.start_btn = ctk.CTkButton(self.window, text="开始追踪", command=self.start_tracking, width=100, font=BUTTON_FONT)
        self.start_btn.pack(pady=5)

        self.stop_btn = ctk.CTkButton(self.window, text="停止追踪", command=self.stop_tracking, width=100, state="disabled", font=BUTTON_FONT)
        self.stop_btn.pack(pady=5)

    def start_tracking(self):
        self.tracking = True
        self.status_label.configure(text="状态: 追踪中...")
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.poll_clipboard()

    def stop_tracking(self):
        if self.after_id:
            self.window.after_cancel(self.after_id)
            self.after_id = None
        self.tracking = False
        self.status_label.configure(text="状态: 停止")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    def poll_clipboard(self):
        if not self.tracking:
            return
        try:
            current = self.window.clipboard_get()
        except:
            current = ""
        if current and current != self.last_text:
            if '\\u' not in current:
                converted = encode_to_unicode_escape(current)
                if converted != current:
                    self.window.clipboard_clear()
                    self.window.clipboard_append(converted)
                    self.last_text = converted
                else:
                    self.last_text = current
            else:
                self.last_text = current
        self.after_id = self.window.after(500, self.poll_clipboard)

    def on_close(self):
        self.stop_tracking()
        self.window.destroy()

# ---------- 主窗口构建 ----------
root = ctk.CTk()
root.title("Unicode 转换器")
root.geometry("700x600")
root.minsize(600, 500)
# 设置主窗口图标
try:
    root.iconbitmap(ICON_PATH)
except:
    pass

root.grid_rowconfigure(0, weight=0)
root.grid_rowconfigure(1, weight=1)
root.grid_rowconfigure(2, weight=0)
root.grid_rowconfigure(3, weight=1)
root.grid_columnconfigure(0, weight=1)

title_label = ctk.CTkLabel(root, text="Unicode 转换器（自动识别方向）", font=("Arial", 20, "bold"))
title_label.grid(row=0, column=0, pady=(15,5))

input_frame = ctk.CTkFrame(root)
input_frame.grid(row=1, column=0, padx=20, pady=(5,10), sticky="nsew")
input_frame.grid_rowconfigure(1, weight=1)
input_frame.grid_columnconfigure(0, weight=1)

input_label = ctk.CTkLabel(input_frame, text="输入（支持中文 或 \\u格式）", anchor="w", font=LABEL_FONT)
input_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="ew")

input_box = ctk.CTkTextbox(input_frame, wrap="word", font=("Microsoft YaHei", 16))
input_box.grid(row=1, column=0, padx=10, pady=(5,10), sticky="nsew")
add_right_click_menu(input_box)

btn_frame = ctk.CTkFrame(root, fg_color="transparent")
btn_frame.grid(row=2, column=0, pady=10)

theme_switch = ctk.CTkSwitch(btn_frame, text="深色模式", command=toggle_theme,
                              onvalue=1, offvalue=0, font=SWITCH_FONT)
theme_switch.pack(side="left", padx=(0, 10))

convert_btn = ctk.CTkButton(btn_frame, text="转换", command=convert, width=100, height=40, font=BUTTON_FONT)
convert_btn.pack(side="left", padx=5)

clear_btn = ctk.CTkButton(btn_frame, text="清空", command=clear_all, width=100, height=40, font=BUTTON_FONT, fg_color="gray")
clear_btn.pack(side="left", padx=5)

image_btn = ctk.CTkButton(btn_frame, text="图片转码", command=open_image_converter, width=100, height=40, font=BUTTON_FONT, fg_color="purple")
image_btn.pack(side="left", padx=5)

more_btn = ctk.CTkButton(btn_frame, text="更多功能", command=open_more_functions, width=100, height=40, font=BUTTON_FONT, fg_color="orange")
more_btn.pack(side="left", padx=5)

track_btn = ctk.CTkButton(btn_frame, text="追踪", command=lambda: ClipboardTracker(root), width=100, height=40, font=BUTTON_FONT, fg_color="green")
track_btn.pack(side="left", padx=5)

output_frame = ctk.CTkFrame(root)
output_frame.grid(row=3, column=0, padx=20, pady=(5,15), sticky="nsew")
output_frame.grid_rowconfigure(0, weight=0)
output_frame.grid_rowconfigure(1, weight=1)
output_frame.grid_rowconfigure(2, weight=0)
output_frame.grid_columnconfigure(0, weight=1)

output_label = ctk.CTkLabel(output_frame, text="输出结果", anchor="w", font=LABEL_FONT)
output_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="ew")

output_box = ctk.CTkTextbox(output_frame, wrap="word", font=("Times New Roman", 16))
output_box.grid(row=1, column=0, padx=10, pady=(5,5), sticky="nsew")
add_right_click_menu(output_box)

copy_btn = ctk.CTkButton(output_frame, text="复制结果", command=copy_output, width=100, height=30, font=BUTTON_FONT)
copy_btn.grid(row=2, column=0, pady=(0,10))

root.mainloop()