#!/usr/bin/env python3
"""LoopSpot VM Manager — dark graphical UI for deb-tower VM."""

import os
import sys
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
START_SCRIPT = SCRIPT_DIR / "start-loopspot.sh"
SHUTDOWN_SCRIPT = SCRIPT_DIR / "shutdown-loopspot.sh"
VM_NAME = "deb-tower"

LOG = []
LOG_IDX = 0
VM_STATE = "unknown"
VM_IP = ""
BUSY = False
RUNNING = True

C_BG         = (18, 18, 22)
C_SURFACE    = (26, 26, 32)
C_TEXT       = (220, 220, 230)
C_TEXT_DIM   = (120, 120, 130)
C_BORDER     = (42, 42, 50)
C_GREEN      = (60, 200, 120)
C_RED        = (220, 70, 70)
C_YELLOW     = (220, 200, 40)
C_LOG_TEXT   = (180, 215, 180)

PAD = 20

LEFT_W = 270


def log(msg):
    LOG.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def vm_state():
    try:
        r = subprocess.run(
            ["VBoxManage", "showvminfo", VM_NAME, "--machinereadable"],
            capture_output=True, text=True, timeout=8)
        for line in r.stdout.splitlines():
            if line.startswith("VMState="):
                return line.split('"')[1]
    except Exception:
        pass
    return "unknown"


def vm_ip():
    try:
        r = subprocess.run(
            ["VBoxManage", "guestproperty", "get", VM_NAME,
             "/VirtualBox/GuestInfo/Net/0/V4/IP"],
            capture_output=True, text=True, timeout=4)
        if "Value:" in r.stdout:
            ip = r.stdout.split("Value: ")[1].strip()
            if ip:
                return ip
    except Exception:
        pass
    return None


def run_script(script_path, auto_yes=False):
    global BUSY
    BUSY = True
    log(f"Running: {script_path.name}")

    def target():
        global BUSY
        try:
            cmd = (["/bin/bash", "-c", f"yes | '{script_path}'"]
                   if auto_yes else ["/bin/bash", str(script_path)])
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, cwd=str(SCRIPT_DIR),
                env={**os.environ, "TERM": "xterm-256color"})
            for line in iter(proc.stdout.readline, ""):
                if (line := line.rstrip("\n\r")):
                    log(line)
            proc.stdout.close()
            proc.wait()
            log("Done." if proc.returncode == 0
                else f"Exit code {proc.returncode}.")
        except Exception as e:
            log(f"Error: {e}")
        finally:
            BUSY = False

    threading.Thread(target=target, daemon=True).start()


def poll_worker():
    global VM_STATE, VM_IP
    while RUNNING:
        if not BUSY:
            s = vm_state()
            if s != VM_STATE:
                VM_STATE = s
                VM_IP = vm_ip() or "connecting..." if s == "running" else ""
        time.sleep(3)


import dearpygui.dearpygui as dpg

dpg.create_context()
dpg.create_viewport(title="LoopSpot VM Manager",
                    width=920, height=560,
                    min_width=780, min_height=460)
dpg.setup_dearpygui()

with dpg.theme() as theme:
    with dpg.theme_component(dpg.mvAll):
        dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 5)
        dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 0)
        dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 0)
        dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 8, 5)
        dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 6, 4)
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
        dpg.add_theme_color(dpg.mvThemeCol_WindowBg, C_BG)
        dpg.add_theme_color(dpg.mvThemeCol_ChildBg, C_SURFACE)
        dpg.add_theme_color(dpg.mvThemeCol_Border, C_BORDER)
        dpg.add_theme_color(dpg.mvThemeCol_Text, C_TEXT)
        dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, C_TEXT_DIM)
        dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (32, 32, 38))
        dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg, (22, 22, 26))
        dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab, (50, 50, 58))
        dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabHovered, (70, 70, 78))
        dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabActive, (90, 90, 98))
        dpg.add_theme_color(dpg.mvThemeCol_ModalWindowDimBg, (0, 0, 0, 180))

dpg.bind_theme(theme)


def make_btn(base, hover, active, text=(245, 245, 255)):
    t = dpg.add_theme()
    with dpg.theme_component(dpg.mvButton, parent=t):
        dpg.add_theme_color(dpg.mvThemeCol_Button, base)
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, hover)
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, active)
        dpg.add_theme_color(dpg.mvThemeCol_Text, text)
        dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (90, 90, 95))
    return t

def make_btn_disabled(color=(38, 38, 42)):
    t = dpg.add_theme()
    with dpg.theme_component(dpg.mvButton, parent=t):
        dpg.add_theme_color(dpg.mvThemeCol_Button, color)
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, color)
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, color)
        dpg.add_theme_color(dpg.mvThemeCol_Text, (80, 80, 85))
        dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (80, 80, 85))
    return t

BTN_GREEN     = make_btn((20, 90, 55), (30, 120, 70), (40, 150, 85))
BTN_RED       = make_btn((110, 30, 30), (150, 40, 40), (190, 50, 50))
BTN_DIM       = make_btn((50, 50, 55), (65, 65, 70), (80, 80, 86))
BTN_OFF       = make_btn_disabled()
BTN_GREEN_OFF = make_btn_disabled((18, 50, 35))
BTN_RED_OFF   = make_btn_disabled((55, 22, 22))


def append_log():
    global LOG_IDX
    while LOG_IDX < len(LOG):
        dpg.add_text(LOG[LOG_IDX], parent="log_area",
                     color=C_LOG_TEXT, wrap=0)
        LOG_IDX += 1
    dpg.set_y_scroll("log_area", 1.0)


def set_btn(btn, enabled, label=None, theme_off=None):
    if label:
        dpg.configure_item(btn, label=label)
    dpg.configure_item(btn, enabled=enabled)
    dpg.bind_item_theme(btn, (theme_off or BTN_OFF) if not enabled else
                        (BTN_GREEN if btn == "start_btn" else BTN_RED))


def update_ui():
    s = VM_STATE

    if s == "running":
        dpg.set_value("st", "Running")
        dpg.configure_item("st", color=C_GREEN)
        set_btn("start_btn", False, "START VM  (running)", BTN_GREEN_OFF)
        set_btn("shutdown_btn", not BUSY, "SHUTDOWN ALL", BTN_RED_OFF)
        ip = VM_IP or "connecting..."
        dpg.set_value("it", ip)
        dpg.configure_item("it",
                           color=C_GREEN if "connecting" not in ip else C_YELLOW)
        dpg.set_value("sft", "VM is running. Safe to close this app.")
        dpg.configure_item("sft", color=C_GREEN)

    elif s == "poweroff":
        dpg.set_value("st", "Powered Off")
        dpg.configure_item("st", color=C_RED)
        set_btn("start_btn", not BUSY, "START VM", BTN_GREEN_OFF)
        set_btn("shutdown_btn", False, "SHUTDOWN ALL  (off)", BTN_RED_OFF)
        dpg.set_value("it", "--")
        dpg.configure_item("it", color=C_TEXT_DIM)
        dpg.set_value("sft", "VM is powered off.")
        dpg.configure_item("sft", color=C_TEXT_DIM)

    elif s in ("saved", "aborted"):
        dpg.set_value("st", s.capitalize())
        dpg.configure_item("st", color=C_YELLOW)
        set_btn("start_btn", not BUSY, "RESUME VM", BTN_GREEN_OFF)
        set_btn("shutdown_btn", not BUSY, "SHUTDOWN ALL", BTN_RED_OFF)
        dpg.set_value("it", "--")
        dpg.configure_item("it", color=C_TEXT_DIM)
        dpg.set_value("sft", f"VM is {s}. Safe to close this app.")
        dpg.configure_item("sft", color=C_YELLOW)

    else:
        dpg.set_value("st", s)
        dpg.configure_item("st", color=C_TEXT_DIM)
        set_btn("start_btn", not BUSY)
        set_btn("shutdown_btn", not BUSY)
        dpg.set_value("it", "--")
        dpg.configure_item("it", color=C_TEXT_DIM)
        dpg.set_value("sft", "")
        dpg.configure_item("sft", color=C_TEXT_DIM)

    if BUSY:
        set_btn("start_btn", False, None, BTN_GREEN_OFF)
        set_btn("shutdown_btn", False, None, BTN_RED_OFF)

    append_log()


def do_start():
    if BUSY:
        return
    log("---")
    log("Starting VM...")
    set_btn("start_btn", False, "Starting...")
    run_script(START_SCRIPT, auto_yes=True)


def do_shutdown():
    if BUSY:
        return
    set_btn("start_btn", False)
    set_btn("shutdown_btn", False)
    w, h = dpg.get_viewport_width() // 2, dpg.get_viewport_height() // 2

    with dpg.window(tag="confirm", label="", modal=True, show=True,
                    no_title_bar=True, width=420, height=190,
                    pos=(w - 210, h - 95)):
        dpg.add_spacer(height=6)
        dpg.add_text("Shut Down", color=C_TEXT)
        dpg.add_spacer(height=8)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        dpg.add_text("Shut down deb-tower VM then power off the host?",
                     wrap=380, color=C_TEXT)
        dpg.add_spacer(height=6)
        dpg.add_text(" - VM gracefully shut down via SSH\n"
                     " - Host powers off after VM is down\n"
                     " - This app closes with the host",
                     wrap=380, color=C_TEXT_DIM)
        dpg.add_spacer(height=14)
        with dpg.group(horizontal=True):
            dpg.add_button(label="  Cancel  ", width=110,
                           callback=lambda: dpg.delete_item("confirm"))
            dpg.bind_item_theme(dpg.last_item(), BTN_DIM)
            dpg.add_spacer(width=10)
            dpg.add_button(label="  Yes, Shutdown  ", width=140,
                           callback=lambda: _confirm_shutdown())
            dpg.bind_item_theme(dpg.last_item(), BTN_RED)


def _confirm_shutdown():
    dpg.delete_item("confirm")
    log("---")
    log("Shutting down VM & host...")
    set_btn("start_btn", False, None, BTN_GREEN_OFF)
    set_btn("shutdown_btn", False, "Shutting down...")
    run_script(SHUTDOWN_SCRIPT, auto_yes=True)


# Build UI
with dpg.window(tag="main", label="Main", no_close=True,
                no_title_bar=True, no_move=True, no_resize=True,
                width=920, height=560, pos=(0, 0)):

    with dpg.child_window(tag="left", width=LEFT_W, height=-18,
                          border=False, pos=(0, 0)):
        with dpg.group(horizontal=True):
            dpg.add_dummy(width=PAD, height=1)
            with dpg.group():
                dpg.add_dummy(width=1, height=16)
            dpg.add_text("deb-tower", color=C_TEXT)
            dpg.add_text("VirtualBox VM", color=C_TEXT_DIM)
            dpg.add_spacer(height=8)
            dpg.add_separator()
            dpg.add_spacer(height=12)

            dpg.add_text("STATUS", color=C_TEXT_DIM)
            dpg.add_spacer(height=2)
            dpg.add_text("Checking...", tag="st", color=C_TEXT_DIM)
            dpg.add_spacer(height=10)

            dpg.add_text("NETWORK", color=C_TEXT_DIM)
            dpg.add_spacer(height=2)
            with dpg.group(horizontal=True):
                dpg.add_text("IP: ", color=C_TEXT_DIM)
                dpg.add_text("--", tag="it", color=C_TEXT_DIM)
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=12)

            bw = LEFT_W - PAD * 2
            dpg.add_button(tag="start_btn", label="START VM",
                           width=bw, height=46, callback=do_start)
            dpg.bind_item_theme("start_btn", BTN_GREEN)
            dpg.add_spacer(height=10)
            dpg.add_button(tag="shutdown_btn", label="SHUTDOWN ALL",
                           width=bw, height=46, callback=do_shutdown)
            dpg.bind_item_theme("shutdown_btn", BTN_RED)

    with dpg.child_window(tag="right", width=-1, height=-18,
                          border=False, pos=(LEFT_W, 0)):
        with dpg.group(horizontal=True):
            dpg.add_dummy(width=PAD, height=1)
            with dpg.group():
                dpg.add_spacer(height=14)
                with dpg.group(horizontal=True):
                    dpg.add_text("CONSOLE OUTPUT", color=C_TEXT_DIM)
                    dpg.add_spacer(width=20)
                    dpg.add_button(tag="clear_btn", label="Clear",
                                   width=60, height=22,
                                   callback=lambda: [LOG.clear(), setattr(sys.modules[__name__], 'LOG_IDX', 0),
                                               dpg.delete_item("log_area", children_only=True)])
                    dpg.bind_item_theme("clear_btn", BTN_DIM)
                dpg.add_spacer(height=6)
                dpg.add_child_window(tag="log_area",
                                     width=-PAD, height=-70,
                                     border=True, no_scrollbar=False,
                                     horizontal_scrollbar=True)

# Init
log("LoopSpot VM Manager ready")
log(f"Scripts: {START_SCRIPT.name}, {SHUTDOWN_SCRIPT.name}")
append_log()
set_btn("shutdown_btn", False, "SHUTDOWN ALL  (off)", BTN_RED_OFF)

threading.Thread(target=poll_worker, daemon=True).start()

dpg.show_viewport()
dpg.set_primary_window("main", True)
dpg.maximize_viewport()
dpg.render_dearpygui_frame()

# Safe text anchored in main window
dpg.add_text("", tag="sft", parent="main",
             pos=(22, dpg.get_viewport_height() - 52),
             color=C_TEXT_DIM)


def resize(sender, data, user):
    w, h = dpg.get_viewport_width(), dpg.get_viewport_height()
    dpg.configure_item("main", width=w, height=h)
    dpg.configure_item("left", width=LEFT_W, height=h - 18)
    dpg.configure_item("right", width=w - LEFT_W - 1, height=h - 18)
    log_h = int((h - 100) * 0.72)
    dpg.configure_item("log_area",
                       width=w - LEFT_W - 30,
                       height=log_h)
    dpg.configure_item("sft", pos=(22, h - 52))
    if dpg.does_item_exist("confirm"):
        dpg.configure_item("confirm", pos=(w // 2 - 210, h // 2 - 95))


dpg.set_viewport_resize_callback(resize)
resize(None, None, None)

while dpg.is_dearpygui_running():
    update_ui()
    dpg.render_dearpygui_frame()
    time.sleep(0.25)

dpg.destroy_context()
