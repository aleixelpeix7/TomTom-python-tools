from datetime import datetime
import os
import platform
import shutil
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.request

import backup
import device_info
import map_mgr
import update_ephemeris


class OperationCancelled(Exception):
  pass


class TomTomManagerGUI:

  def __init__(self, root):
    self.root = root
    self.root.title("TomTom ONE Manager")
    self.root.geometry("780x710")
    self.root.minsize(720, 660)
    self.root.configure(bg="#121215")

    self.tomtom_path = None
    self.app_dir = backup.get_app_dir()
    self.local_maps_dir = os.path.join(self.app_dir, "maps")
    self.backups_dir = os.path.join(self.app_dir, "backups")
    os.makedirs(self.local_maps_dir, exist_ok=True)
    os.makedirs(self.backups_dir, exist_ok=True)

    self.is_busy = False
    self.cancel_event = threading.Event()

    self.setup_styles()
    self.build_ui()
    self.scan_device()

  def setup_styles(self):
    style = ttk.Style()
    style.theme_use("clam")

    bg_main = "#121215"
    bg_card = "#1e1e24"
    fg_text = "#f4f4f5"
    fg_muted = "#a1a1aa"
    accent = "#3b82f6"
    danger = "#ef4444"

    style.configure("TFrame", background=bg_main)
    style.configure("Card.TFrame", background=bg_card)

    style.configure(
        "TLabel", background=bg_main, foreground=fg_text, font=("Segoe UI", 10)
    )
    style.configure(
        "Title.TLabel",
        background=bg_main,
        foreground="#ffffff",
        font=("Segoe UI", 17, "bold"),
    )
    style.configure(
        "CardTitle.TLabel",
        background=bg_card,
        foreground="#ffffff",
        font=("Segoe UI", 11, "bold"),
    )
    style.configure(
        "Card.TLabel",
        background=bg_card,
        foreground=fg_text,
        font=("Segoe UI", 9),
    )
    style.configure(
        "Muted.TLabel",
        background=bg_card,
        foreground=fg_muted,
        font=("Segoe UI", 9),
    )

    style.configure(
        "TButton",
        background="#27272a",
        foreground="#ffffff",
        font=("Segoe UI", 9, "bold"),
        padding=(10, 6),
        borderwidth=0,
    )
    style.map("TButton", background=[("active", "#3f3f46")])

    style.configure(
        "Accent.TButton",
        background=accent,
        foreground="#ffffff",
        font=("Segoe UI", 9, "bold"),
        padding=(10, 8),
        borderwidth=0,
    )
    style.map(
        "Accent.TButton",
        background=[("active", "#2563eb"), ("disabled", "#27272a")],
    )

    style.configure(
        "Danger.TButton",
        background=danger,
        foreground="#ffffff",
        font=("Segoe UI", 9, "bold"),
        padding=(10, 6),
        borderwidth=0,
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#dc2626"), ("disabled", "#27272a")],
    )

    style.configure(
        "Storage.Horizontal.TProgressbar",
        thickness=12,
        background="#22c55e",
        troughcolor="#27272a",
        borderwidth=0,
    )
    style.configure(
        "Task.Horizontal.TProgressbar",
        thickness=14,
        background="#3b82f6",
        troughcolor="#27272a",
        borderwidth=0,
    )

  def build_ui(self):
    main = ttk.Frame(self.root, padding=20)
    main.pack(fill=tk.BOTH, expand=True)

    # HEADER
    header = ttk.Frame(main)
    header.pack(fill=tk.X, pady=(0, 14))

    ttk.Label(header, text="TomTom ONE Manager", style="Title.TLabel").pack(
        side=tk.LEFT
    )

    self.btn_browse = ttk.Button(
        header, text="📁 Browse", command=self.select_folder
    )
    self.btn_browse.pack(side=tk.RIGHT, padx=(6, 0))

    self.btn_refresh = ttk.Button(
        header, text="🔄 Refresh", command=self.scan_device
    )
    self.btn_refresh.pack(side=tk.RIGHT, padx=(6, 0))

    self.status_badge = tk.Label(
        header,
        text="● Searching...",
        bg="#27272a",
        fg="#fbbf24",
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=4,
    )
    self.status_badge.pack(side=tk.RIGHT, padx=6)
        # DEVICE INFO CARD
    info_card = ttk.Frame(main, style="Card.TFrame", padding=16)
    info_card.pack(fill=tk.X, pady=(0, 14))

    top_info = ttk.Frame(info_card, style="Card.TFrame")
    top_info.pack(fill=tk.X)

    self.lbl_device_name = ttk.Label(
        top_info, text="No TomTom Device Connected", style="CardTitle.TLabel"
    )
    self.lbl_device_name.pack(side=tk.LEFT)

    self.lbl_ephem_status = tk.Label(
        top_info,
        text="QuickGPSfix: --",
        bg="#27272a",
        fg="#e4e4e7",
        font=("Segoe UI", 8, "bold"),
        padx=8,
        pady=3,
    )
    self.lbl_ephem_status.pack(side=tk.RIGHT)

    specs_frame = ttk.Frame(info_card, style="Card.TFrame")
    specs_frame.pack(fill=tk.X, pady=(10, 12))
    specs_frame.columnconfigure((0, 1), weight=1)

    self.lbl_serial = ttk.Label(
        specs_frame, text="Serial Number: --", style="Muted.TLabel"
    )
    self.lbl_serial.grid(row=0, column=0, sticky="w", pady=2)

    self.lbl_navcore = ttk.Label(
        specs_frame, text="Navcore: --", style="Muted.TLabel"
    )
    self.lbl_navcore.grid(row=0, column=1, sticky="w", pady=2)

    self.lbl_uid = ttk.Label(
        specs_frame, text="Unique ID: --", style="Muted.TLabel"
    )
    self.lbl_uid.grid(row=1, column=0, sticky="w", pady=2)

    self.lbl_boot_gps = ttk.Label(
        specs_frame, text="Bootloader / GPS: --", style="Muted.TLabel"
    )
    self.lbl_boot_gps.grid(row=1, column=1, sticky="w", pady=2)

    self.storage_bar = ttk.Progressbar(
        info_card, style="Storage.Horizontal.TProgressbar", mode="determinate"
    )
    self.storage_bar.pack(fill=tk.X, pady=(2, 5))

    self.lbl_storage = ttk.Label(
        info_card, text="Storage: -- / -- MB", style="Muted.TLabel"
    )
    self.lbl_storage.pack(anchor="e")

    # QUICK ACTIONS ROW
    actions_frame = ttk.Frame(main)
    actions_frame.pack(fill=tk.X, pady=(0, 14))
    actions_frame.columnconfigure((0, 1), weight=1)

    self.btn_ephem = ttk.Button(
        actions_frame,
        text="🛰️ Update QuickGPSfix (Satellites)",
        style="Accent.TButton",
        command=self.start_update_ephemeris,
    )
    self.btn_ephem.grid(row=0, column=0, padx=(0, 6), sticky="ew")

    self.btn_backup = ttk.Button(
        actions_frame,
        text="💾 Rolling Full Backup (Keeps Latest 2)",
        style="Accent.TButton",
        command=self.start_backup,
    )
    self.btn_backup.grid(row=0, column=1, padx=(6, 0), sticky="ew")

    # MAP MANAGER CARD
    map_card = ttk.Frame(main, style="Card.TFrame", padding=16)
    map_card.pack(fill=tk.BOTH, expand=True, pady=(0, 14))

    map_header = ttk.Frame(map_card, style="Card.TFrame")
    map_header.pack(fill=tk.X, pady=(0, 8))
    ttk.Label(
        map_header, text="Map Manager", style="CardTitle.TLabel"
    ).pack(side=tk.LEFT)
    ttk.Label(
        map_header,
        text="Tip: Ctrl+Click on TomTom list to extract multiple maps",
        style="Muted.TLabel",
    ).pack(side=tk.RIGHT)

    lists_container = ttk.Frame(map_card, style="Card.TFrame")
    lists_container.pack(fill=tk.BOTH, expand=True)
    lists_container.columnconfigure((0, 1), weight=1)

    gps_col = ttk.Frame(lists_container, style="Card.TFrame")
    gps_col.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    ttk.Label(
        gps_col, text="Installed on TomTom:", style="Card.TLabel"
    ).pack(anchor="w", pady=(0, 4))
    self.list_gps = tk.Listbox(
        gps_col,
        height=5,
        selectmode=tk.EXTENDED,
        bg="#121215",
        fg="#f4f4f5",
        selectbackground="#3b82f6",
        borderwidth=0,
        highlightthickness=1,
        highlightbackground="#3f3f46",
        exportselection=False,
        font=("Segoe UI", 10),
    )
    self.list_gps.pack(fill=tk.BOTH, expand=True)

    pc_col = ttk.Frame(lists_container, style="Card.TFrame")
    pc_col.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    ttk.Label(
        pc_col, text="Available on PC (maps/):", style="Card.TLabel"
    ).pack(anchor="w", pady=(0, 4))
    self.list_pc = tk.Listbox(
        pc_col,
        height=5,
        selectmode=tk.SINGLE,
        bg="#121215",
        fg="#f4f4f5",
        selectbackground="#3b82f6",
        borderwidth=0,
        highlightthickness=1,
        highlightbackground="#3f3f46",
        exportselection=False,
        font=("Segoe UI", 10),
    )
    self.list_pc.pack(fill=tk.BOTH, expand=True)

    map_btns = ttk.Frame(map_card, style="Card.TFrame")
    map_btns.pack(fill=tk.X, pady=(12, 0))
    map_btns.columnconfigure((0, 1, 2), weight=1)

    self.btn_swap = ttk.Button(
        map_btns, text="⇄ Swap Selected Maps", command=self.start_swap_map
    )
    self.btn_swap.grid(row=0, column=0, padx=(0, 4), sticky="ew")

    self.btn_install = ttk.Button(
        map_btns, text="⬅ Install PC Map to GPS", command=self.start_install_map
    )
    self.btn_install.grid(row=0, column=1, padx=4, sticky="ew")

    self.btn_extract = ttk.Button(
        map_btns, text="➡ Extract GPS Map(s) to PC", command=self.start_extract_map
    )
    self.btn_extract.grid(row=0, column=2, padx=(4, 0), sticky="ew")

    # PROGRESS & CANCEL FOOTER
    footer = ttk.Frame(main, style="Card.TFrame", padding=12)
    footer.pack(fill=tk.X)

    footer_top = ttk.Frame(footer, style="Card.TFrame")
    footer_top.pack(fill=tk.X, pady=(0, 6))

    self.lbl_task_status = ttk.Label(
        footer_top, text="Ready.", style="Card.TLabel"
    )
    self.lbl_task_status.pack(side=tk.LEFT)

    self.btn_cancel = ttk.Button(
        footer_top,
        text="✖ Cancel",
        style="Danger.TButton",
        command=self.request_cancel,
        state=tk.DISABLED,
    )
    self.btn_cancel.pack(side=tk.RIGHT)

    self.task_bar = ttk.Progressbar(
        footer, style="Task.Horizontal.TProgressbar", mode="determinate"
    )
    self.task_bar.pack(fill=tk.X)

  def set_busy(self, busy, status_text="Ready.", allow_cancel=True):
    self.is_busy = busy
    self.lbl_task_status.config(text=status_text)
    state = tk.DISABLED if busy else tk.NORMAL
    for btn in (
        self.btn_ephem,
        self.btn_backup,
        self.btn_swap,
        self.btn_install,
        self.btn_extract,
        self.btn_refresh,
        self.btn_browse,
    ):
      btn.config(state=state)

    if busy:
      self.cancel_event.clear()
      self.btn_cancel.config(state=tk.NORMAL if allow_cancel else tk.DISABLED)
    else:
      self.btn_cancel.config(state=tk.DISABLED)
      self.task_bar.stop()
      self.task_bar.config(mode="determinate", value=0)

  def request_cancel(self):
    if self.is_busy and not self.cancel_event.is_set():
      self.cancel_event.set()
      self.btn_cancel.config(state=tk.DISABLED)
      self.lbl_task_status.config(
          text="Cancelling operation and cleaning up..."
      )

  def select_folder(self):
    if self.is_busy:
      return
    folder = filedialog.askdirectory(title="Select TomTom Mount Folder")
    if folder:
      if os.path.exists(os.path.join(folder, "ttgo.bif")):
        self.load_device(folder)
      else:
        messagebox.showerror(
            "Invalid Folder",
            "The selected folder does not contain 'ttgo.bif'.",
        )

  def scan_device(self):
    if self.is_busy:
      return

    found = device_info.find_tomtom()
    if found:
      self.load_device(found)
    else:
      self.tomtom_path = None
      self.status_badge.config(
          text="● Disconnected", bg="#450a0a", fg="#f87171"
      )
      self.lbl_device_name.config(text="No TomTom Device Connected")
      self.lbl_ephem_status.config(
          text="QuickGPSfix: --", bg="#27272a", fg="#e4e4e7"
      )
      self.lbl_serial.config(text="Serial Number: --")
      self.lbl_navcore.config(text="Navcore: --")
      self.lbl_uid.config(text="Unique ID: --")
      self.lbl_boot_gps.config(text="Bootloader / GPS: --")
      self.storage_bar["value"] = 0
      self.lbl_storage.config(
          text="Connect your TomTom via USB and click Refresh."
      )
      self.refresh_map_lists()

  def load_device(self, path):
    self.tomtom_path = path
    self.status_badge.config(
        text=f"● Connected ({path})", bg="#052e16", fg="#4ade80"
    )

    bif = device_info.parse_bif(path)
    name = bif.get("DeviceName", "Unknown TomTom")
    serial = bif.get("DeviceSerialNumber", "Unknown")
    uid = bif.get("DeviceUniqueID", "Unknown")
    nav_ver = bif.get("ApplicationVersionVersionNumber", "Unknown")
    nav_build = bif.get("ApplicationVersion", "Unknown")
    boot = bif.get("BootLoaderVersion", "Unknown")
    gps_fw = bif.get("GPSFirmwareVersion", "Unknown")

    self.lbl_device_name.config(text=f"{name}")
    self.lbl_serial.config(text=f"Serial Number: {serial}")
    self.lbl_uid.config(text=f"Unique ID: {uid}")
    self.lbl_navcore.config(text=f"Navcore: {nav_ver} (Build {nav_build})")
    self.lbl_boot_gps.config(text=f"Bootloader: {boot}  |  GPS: {gps_fw}")

    qgps = device_info.check_quickgpsfix(path)
    if "[VALID]" in qgps:
      self.lbl_ephem_status.config(
          text=f"QuickGPSfix: {qgps}", bg="#052e16", fg="#4ade80"
      )
    else:
      self.lbl_ephem_status.config(
          text=f"QuickGPSfix: {qgps}", bg="#450a0a", fg="#f87171"
      )

    total, used, free = shutil.disk_usage(path)
    total_mb = total // (1024 * 1024)
    used_mb = used // (1024 * 1024)
    free_mb = free // (1024 * 1024)
    pct = (used / max(1, total)) * 100

    self.storage_bar["value"] = pct
    self.lbl_storage.config(
        text=(
            f"Used: {used_mb} MB  |  Free: {free_mb} MB  |  Total: {total_mb} MB"
        )
    )
    self.refresh_map_lists()

  def refresh_map_lists(self):
    self.list_gps.delete(0, tk.END)
    self.list_pc.delete(0, tk.END)

    if self.tomtom_path and os.path.exists(self.tomtom_path):
      gps_maps = sorted([
          d
          for d in os.listdir(self.tomtom_path)
          if device_info.is_map_folder(os.path.join(self.tomtom_path, d))
      ])
      for m in gps_maps:
        self.list_gps.insert(tk.END, m)

    if os.path.exists(self.local_maps_dir):
      local_maps = sorted([
          d
          for d in os.listdir(self.local_maps_dir)
          if device_info.is_map_folder(os.path.join(self.local_maps_dir, d))
      ])
      for m in local_maps:
        self.list_pc.insert(tk.END, m)

  def check_connected(self):
    if not self.tomtom_path or not os.path.exists(
        os.path.join(self.tomtom_path, "ttgo.bif")
    ):
      messagebox.showwarning(
          "Not Connected",
          "Please connect your TomTom device first and click Refresh.",
      )
      return False
    return True
  def copy_files_gui(self, file_list, total_bytes, dest_root, label_prefix):
    os.makedirs(dest_root, exist_ok=True)
    chunk_size = 512 * 1024
    copied_bytes = 0
    total_mb = total_bytes / (1024 * 1024)
    start_time = time.time()
    last_ui_update = 0

    try:
      for src_file, rel_path, _ in file_list:
        if self.cancel_event.is_set():
          raise OperationCancelled()

        dst_file = os.path.join(dest_root, rel_path)
        os.makedirs(os.path.dirname(dst_file), exist_ok=True)

        with open(src_file, "rb") as fsrc, open(dst_file, "wb") as fdst:
          while True:
            if self.cancel_event.is_set():
              raise OperationCancelled()
            buf = fsrc.read(chunk_size)
            if not buf:
              break
            fdst.write(buf)
            copied_bytes += len(buf)

            now = time.time()
            if now - last_ui_update >= 0.08 or copied_bytes >= total_bytes:
              last_ui_update = now
              pct = min(100, int((copied_bytes / max(1, total_bytes)) * 100))
              copied_mb = copied_bytes / (1024 * 1024)
              elapsed = max(0.1, now - start_time)
              speed_mbs = copied_mb / elapsed
              status = (
                  f"{label_prefix}: {pct}%  ({copied_mb:.1f} /"
                  f" {total_mb:.1f} MB  •  {speed_mbs:.1f} MB/s)"
              )
              self.root.after(0, self._update_progress, pct, status)

        shutil.copystat(src_file, dst_file)
    except BaseException:
      if os.path.exists(dest_root):
        shutil.rmtree(dest_root, ignore_errors=True)
      raise

  def _update_progress(self, pct, text):
    if not self.cancel_event.is_set():
      self.task_bar["value"] = pct
      self.lbl_task_status.config(text=text)

  def start_update_ephemeris(self):
    if not self.check_connected() or self.is_busy:
      return

    if platform.system() != "Windows" and not shutil.which("cabextract"):
      messagebox.showerror(
          "Missing Dependency",
          "'cabextract' is required on Linux.\nInstall it via: sudo apt"
          " install cabextract",
      )
      return

    self.set_busy(
        True, "Downloading QuickGPSfix satellite data...", allow_cancel=False
    )
    self.task_bar.config(mode="indeterminate")
    self.task_bar.start(12)
    threading.Thread(target=self._worker_ephemeris, daemon=True).start()

  def _worker_ephemeris(self):
    try:
      device_id = update_ephemeris.get_device_id(self.tomtom_path)
      url = f"http://home.tomtom.com/download/Ephemeris.cab?type=ephemeris&eeProvider=globalLocate&devicecode={device_id}"
      ephem_folder = os.path.join(self.tomtom_path, "ephem")
      os.makedirs(ephem_folder, exist_ok=True)

      with tempfile.TemporaryDirectory() as tmpdir:
        cab_path = os.path.join(tmpdir, "Ephemeris.cab")
        urllib.request.urlretrieve(url, cab_path)

        for file in os.listdir(ephem_folder):
          file_path = os.path.join(ephem_folder, file)
          if os.path.isfile(file_path):
            os.remove(file_path)

        if platform.system() == "Windows":
          subprocess.run(
              ["expand.exe", cab_path, "-F:*", ephem_folder],
              check=True,
              stdout=subprocess.DEVNULL,
          )
        else:
          subprocess.run(
              ["cabextract", "-q", "-d", ephem_folder, cab_path], check=True
          )

      self.root.after(0, self._on_ephem_done, True, None)
    except Exception as e:
      self.root.after(0, self._on_ephem_done, False, str(e))

  def _on_ephem_done(self, success, error_msg):
    self.set_busy(
        False,
        "QuickGPSfix updated successfully!"
        if success
        else "Error updating QuickGPSfix.",
    )
    if success:
      self.load_device(self.tomtom_path)
      messagebox.showinfo(
          "Success",
          "QuickGPSfix satellite almanac updated!\nYou can safely eject your"
          " TomTom.",
      )
    else:
      messagebox.showerror("Update Failed", f"An error occurred:\n{error_msg}")

  def start_backup(self):
    if not self.check_connected() or self.is_busy:
      return

    self.set_busy(True, "Scanning TomTom files for backup...", allow_cancel=True)
    threading.Thread(target=self._worker_backup, daemon=True).start()

  def _worker_backup(self):
    try:
      file_list, total_bytes = backup.scan_files(self.tomtom_path)
      if self.cancel_event.is_set():
        raise OperationCancelled()

      timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
      dest_path = os.path.join(self.backups_dir, f"backup_{timestamp}")

      self.copy_files_gui(file_list, total_bytes, dest_path, "Backing up")

      existing_backups = sorted([
          os.path.join(self.backups_dir, d)
          for d in os.listdir(self.backups_dir)
          if os.path.isdir(os.path.join(self.backups_dir, d))
          and d.startswith("backup_")
      ])
      if len(existing_backups) > 2:
        for old_b in existing_backups[:-2]:
          shutil.rmtree(old_b, ignore_errors=True)

      self.root.after(0, self._on_backup_done, "ok", dest_path)
    except OperationCancelled:
      self.root.after(0, self._on_backup_done, "cancelled", None)
    except Exception as e:
      self.root.after(0, self._on_backup_done, "error", str(e))

  def _on_backup_done(self, status, info):
    if status == "ok":
      self.set_busy(False, "Backup completed successfully.")
      messagebox.showinfo(
          "Backup Complete",
          f"Full backup saved to:\n{info}\n\n(Only the latest 2 backups are"
          " kept).",
      )
    elif status == "cancelled":
      self.set_busy(False, "Backup cancelled by user. Incomplete files cleaned.")
      messagebox.showinfo(
          "Cancelled",
          "Backup cancelled. Incomplete folder was removed cleanly.",
      )
    else:
      self.set_busy(False, "Backup failed.")
      messagebox.showerror("Backup Failed", f"An error occurred:\n{info}")
  def start_swap_map(self):
    if not self.check_connected() or self.is_busy:
      return

    gps_sel = self.list_gps.curselection()
    pc_sel = self.list_pc.curselection()
    if len(gps_sel) != 1 or len(pc_sel) != 1:
      messagebox.showinfo(
          "Selection Required",
          "Please select ONE map from 'Installed on TomTom' to remove,\nand ONE"
          " map from 'Available on PC' to install.",
      )
      return

    map_out = self.list_gps.get(gps_sel[0])
    map_in = self.list_pc.get(pc_sel[0])

    src_out = os.path.join(self.tomtom_path, map_out)
    src_in = os.path.join(self.local_maps_dir, map_in)

    _, _, free_space = shutil.disk_usage(self.tomtom_path)
    _, freed_bytes = map_mgr.scan_folder(src_out)
    _, needed_bytes = map_mgr.scan_folder(src_in)

    if needed_bytes > (free_space + freed_bytes):
      messagebox.showerror(
          "Not Enough Space",
          f"Not enough space even after removing '{map_out}'.\n"
          f"Needed: {needed_bytes // (1024*1024)} MB\n"
          f"Available after removal: {(free_space + freed_bytes) // (1024*1024)} MB",
      )
      return

    transfer_favs = False
    if os.path.exists(os.path.join(src_out, "MapSettings.cfg")):
      transfer_favs = messagebox.askyesno(
          "Transfer Favorites",
          f"Do you want to transfer your Favorites & Recent Destinations\n"
          f"(MapSettings.cfg) from '{map_out}' to '{map_in}'?",
      )

    self.set_busy(
        True, f"Swapping '{map_out}' -> '{map_in}'...", allow_cancel=True
    )
    threading.Thread(
        target=self._worker_swap,
        args=(map_out, map_in, transfer_favs),
        daemon=True,
    ).start()

  def _worker_swap(self, map_out, map_in, transfer_favs):
    try:
      src_out = os.path.join(self.tomtom_path, map_out)
      src_in = os.path.join(self.local_maps_dir, map_in)
      dst_in = os.path.join(self.tomtom_path, map_in)

      with tempfile.TemporaryDirectory() as tmpdir:
        saved_favs = None
        cfg_path = os.path.join(src_out, "MapSettings.cfg")
        if transfer_favs and os.path.exists(cfg_path):
          saved_favs = os.path.join(tmpdir, "MapSettings.cfg")
          shutil.copy2(cfg_path, saved_favs)

        backup_out = os.path.join(self.local_maps_dir, map_out)
        if not os.path.exists(backup_out):
          files_out, bytes_out = map_mgr.scan_folder(src_out)
          self.copy_files_gui(
              files_out, bytes_out, backup_out, f"Backing up '{map_out}' to PC"
          )

        if self.cancel_event.is_set():
          raise OperationCancelled()

        self.root.after(0, lambda: self.btn_cancel.config(state=tk.DISABLED))
        self.root.after(
            0, self._update_progress, 0, f"Removing '{map_out}' from TomTom..."
        )
        shutil.rmtree(src_out)

        self.root.after(0, lambda: self.btn_cancel.config(state=tk.NORMAL))
        files_in, bytes_in = map_mgr.scan_folder(src_in)
        self.copy_files_gui(
            files_in, bytes_in, dst_in, f"Installing '{map_in}' to TomTom"
        )

        if saved_favs:
          shutil.copy2(saved_favs, os.path.join(dst_in, "MapSettings.cfg"))

      self.root.after(
          0,
          self._on_map_op_done,
          "ok",
          f"Successfully swapped '{map_out}' -> '{map_in}'!",
      )
    except OperationCancelled:
      self.root.after(
          0,
          self._on_map_op_done,
          "cancelled",
          "Swap cancelled. Incomplete folders were cleaned up.",
      )
    except Exception as e:
      self.root.after(0, self._on_map_op_done, "error", str(e))

  def start_install_map(self):
    if not self.check_connected() or self.is_busy:
      return

    pc_sel = self.list_pc.curselection()
    if not pc_sel:
      messagebox.showinfo(
          "Selection Required",
          "Please select a map from 'Available on PC (maps/)' to install.",
      )
      return

    map_in = self.list_pc.get(pc_sel[0])
    src = os.path.join(self.local_maps_dir, map_in)
    dst = os.path.join(self.tomtom_path, map_in)

    if os.path.exists(dst):
      if not messagebox.askyesno(
          "Overwrite Map",
          f"'{map_in}' is already on the TomTom. Overwrite it?",
      ):
        return

    _, _, free_space = shutil.disk_usage(self.tomtom_path)
    _, needed_bytes = map_mgr.scan_folder(src)
    if needed_bytes > free_space:
      messagebox.showerror(
          "Not Enough Space",
          f"Not enough free space on TomTom.\n"
          f"Needed: {needed_bytes // (1024*1024)} MB\n"
          f"Free: {free_space // (1024*1024)} MB\n\n"
          "Use 'Swap Selected Maps' instead.",
      )
      return

    existing_cfg = None
    for i in range(self.list_gps.size()):
      m = self.list_gps.get(i)
      cfg = os.path.join(self.tomtom_path, m, "MapSettings.cfg")
      if os.path.exists(cfg):
        if messagebox.askyesno(
            "Copy Favorites",
            f"Copy your Favorites (MapSettings.cfg) from '{m}' to '{map_in}'?",
        ):
          existing_cfg = cfg
        break

    self.set_busy(True, f"Installing '{map_in}'...", allow_cancel=True)
    threading.Thread(
        target=self._worker_install,
        args=(map_in, existing_cfg),
        daemon=True,
    ).start()

  def _worker_install(self, map_in, existing_cfg):
    try:
      src = os.path.join(self.local_maps_dir, map_in)
      dst = os.path.join(self.tomtom_path, map_in)
      if os.path.exists(dst):
        shutil.rmtree(dst)

      files, total_bytes = map_mgr.scan_folder(src)
      self.copy_files_gui(files, total_bytes, dst, f"Installing '{map_in}'")

      if existing_cfg:
        shutil.copy2(existing_cfg, os.path.join(dst, "MapSettings.cfg"))

      self.root.after(
          0,
          self._on_map_op_done,
          "ok",
          f"'{map_in}' installed successfully!",
      )
    except OperationCancelled:
      self.root.after(
          0,
          self._on_map_op_done,
          "cancelled",
          "Installation cancelled. Incomplete folder removed from TomTom.",
      )
    except Exception as e:
      self.root.after(0, self._on_map_op_done, "error", str(e))

  def start_extract_map(self):
    if not self.check_connected() or self.is_busy:
      return

    gps_sel = self.list_gps.curselection()
    if not gps_sel:
      messagebox.showinfo(
          "Selection Required",
          "Please select one or more maps from 'Installed on TomTom' to"
          " extract.",
      )
      return

    selected_maps = [self.list_gps.get(i) for i in gps_sel]
    maps_to_extract = []

    for m in selected_maps:
      dst = os.path.join(self.local_maps_dir, m)
      if os.path.exists(dst):
        if not messagebox.askyesno(
            "Overwrite Local Map",
            f"'{m}' already exists in your PC 'maps/' folder.\nOverwrite it?",
        ):
          continue
      maps_to_extract.append(m)

    if not maps_to_extract:
      return

    delete_after = messagebox.askyesno(
        "Delete After Extraction?",
        "Do you want to DELETE the extracted map(s) from your TomTom after"
        " copying\nto free up space? (Yes = Move, No = Copy)",
    )

    self.set_busy(
        True,
        f"Extracting {len(maps_to_extract)} map(s)...",
        allow_cancel=True,
    )
    threading.Thread(
        target=self._worker_extract,
        args=(maps_to_extract, delete_after),
        daemon=True,
    ).start()

  def _worker_extract(self, maps_to_extract, delete_after):
    try:
      for m in maps_to_extract:
        if self.cancel_event.is_set():
          raise OperationCancelled()

        src = os.path.join(self.tomtom_path, m)
        dst = os.path.join(self.local_maps_dir, m)
        if os.path.exists(dst):
          shutil.rmtree(dst)

        files, total_bytes = map_mgr.scan_folder(src)
        self.copy_files_gui(files, total_bytes, dst, f"Extracting '{m}'")

        if delete_after:
          self.root.after(
              0, self._update_progress, 100, f"Removing '{m}' from TomTom..."
          )
          shutil.rmtree(src)

      self.root.after(
          0,
          self._on_map_op_done,
          "ok",
          "Map extraction completed successfully!",
      )
    except OperationCancelled:
      self.root.after(
          0,
          self._on_map_op_done,
          "cancelled",
          "Extraction cancelled. Incomplete files cleaned up.",
      )
    except Exception as e:
      self.root.after(0, self._on_map_op_done, "error", str(e))

  def _on_map_op_done(self, status, msg):
    if status == "ok":
      self.set_busy(False, msg)
      self.load_device(self.tomtom_path)
      messagebox.showinfo("Done", msg)
    elif status == "cancelled":
      self.set_busy(False, msg)
      self.load_device(self.tomtom_path)
      messagebox.showinfo("Cancelled", msg)
    else:
      self.set_busy(False, "Map operation failed.")
      self.load_device(self.tomtom_path)
      messagebox.showerror("Error", f"An error occurred:\n{msg}")


if __name__ == "__main__":
  root = tk.Tk()
  app = TomTomManagerGUI(root)
  root.mainloop()
