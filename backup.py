from datetime import datetime
import os
import platform
import shutil
import string
import sys
import threading
import time

IGNORED_NAMES = {"System Volume Information", "$RECYCLE.BIN"}
SPINNER = ["|", "/", "-", "\\"]

def get_app_dir():
  if getattr(sys, "frozen", False):
    return os.path.dirname(sys.executable)
  return os.path.dirname(os.path.abspath(__file__))

def is_ignored(name):
  return name in IGNORED_NAMES or name.startswith(".Trash")


def find_tomtom():
  if len(sys.argv) > 1 and os.path.exists(os.path.join(sys.argv[1], "ttgo.bif")):
    return sys.argv[1]

  if platform.system() == "Windows":
    for letter in string.ascii_uppercase[3:]:
      path = f"{letter}:\\"
      if os.path.exists(os.path.join(path, "ttgo.bif")):
        return path
  else:
    user = os.environ.get("USER", "")
    bases = [f"/media/{user}", f"/run/media/{user}", "/media", "/mnt"]
    for base in bases:
      if os.path.isdir(base):
        for folder in os.listdir(base):
          path = os.path.join(base, folder)
          if os.path.exists(os.path.join(path, "ttgo.bif")):
            return path
  return None


def scan_files(src_root):
  file_list = []
  total_bytes = 0
  for dirpath, dirnames, filenames in os.walk(src_root):
    dirnames[:] = [d for d in dirnames if not is_ignored(d)]
    for fname in filenames:
      if is_ignored(fname):
        continue
      full_path = os.path.join(dirpath, fname)
      rel_path = os.path.relpath(full_path, src_root)
      size = os.path.getsize(full_path)
      file_list.append((full_path, rel_path, size))
      total_bytes += size
  return file_list, total_bytes


class ProgressTracker:

  def __init__(self, total_bytes, bar_length=40):
    self.total_bytes = total_bytes
    self.copied_bytes = 0
    self.bar_length = bar_length
    self._stop_event = threading.Event()
    self._thread = threading.Thread(target=self._animate, daemon=True)

  def start(self):
    self._thread.start()

  def stop(self, completed=True):
    self._stop_event.set()
    self._thread.join()
    if completed:
      self._draw("*", self.total_bytes)
      print()

  def add_bytes(self, count):
    self.copied_bytes += count

  def _draw(self, spin_char, current_bytes):
    if self.total_bytes == 0:
      percent = 100
    else:
      percent = min(100, int((current_bytes / self.total_bytes) * 100))

    filled = int(self.bar_length * current_bytes // max(1, self.total_bytes))
    bar = "#" * filled + "-" * (self.bar_length - filled)
    copied_mb = current_bytes / (1024 * 1024)
    total_mb = self.total_bytes / (1024 * 1024)

    sys.stdout.write(
        f"\r{spin_char} [{bar}] {percent:3d}% ({copied_mb:.1f}/{total_mb:.1f} MB)"
    )
    sys.stdout.flush()

  def _animate(self):
    step = 0
    while not self._stop_event.is_set():
      spin_char = SPINNER[step % len(SPINNER)]
      self._draw(spin_char, self.copied_bytes)
      step += 1
      time.sleep(0.1)  # Refreshes 10 times per second smoothly


def copy_with_progress(file_list, total_bytes, dest_root):
  os.makedirs(dest_root, exist_ok=True)
  chunk_size = 512 * 1024  # 512 KB chunks for good USB throughput
  tracker = ProgressTracker(total_bytes)
  tracker.start()

  try:
    for src_file, rel_path, _ in file_list:
      dst_file = os.path.join(dest_root, rel_path)
      os.makedirs(os.path.dirname(dst_file), exist_ok=True)

      with open(src_file, "rb") as fsrc, open(dst_file, "wb") as fdst:
        while True:
          buf = fsrc.read(chunk_size)
          if not buf:
            break
          fdst.write(buf)
          tracker.add_bytes(len(buf))

      shutil.copystat(src_file, dst_file)
  except BaseException:
    tracker.stop(completed=False)
    raise

  tracker.stop(completed=True)


def main():
  script_dir = get_app_dir()
  backups_dir = os.path.join(script_dir, "backups")
  os.makedirs(backups_dir, exist_ok=True)

  print("Searching for TomTom device...")
  tomtom_path = find_tomtom()

  if not tomtom_path:
    print("ERROR: No TomTom device found (missing ttgo.bif).")
    sys.exit(1)

  print(f"TomTom found at: {tomtom_path}")
  print("Calculating backup size...")

  file_list, total_bytes = scan_files(tomtom_path)
  timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
  backup_folder_name = f"backup_{timestamp}"
  dest_path = os.path.join(backups_dir, backup_folder_name)

  print(f"Creating full backup in '{dest_path}' (Press Ctrl+C to cancel):")

  try:
    copy_with_progress(file_list, total_bytes, dest_path)
  except KeyboardInterrupt:
    print("\n\nBackup cancelled by user! Cleaning up incomplete files...")
    if os.path.exists(dest_path):
      shutil.rmtree(dest_path, ignore_errors=True)
    print("Cleanup complete. Previous backups were untouched.")
    sys.exit(0)

  print("Backup completed successfully.")

  existing_backups = sorted([
      os.path.join(backups_dir, d)
      for d in os.listdir(backups_dir)
      if os.path.isdir(os.path.join(backups_dir, d))
      and d.startswith("backup_")
  ])

  if len(existing_backups) > 2:
    old_backups = existing_backups[:-2]
    for old_b in old_backups:
      print(f"Removing old backup: {os.path.basename(old_b)}...")
      shutil.rmtree(old_b)

  print(
      "DONE! Only the latest 2 backups are kept. You can safely eject your"
      " TomTom."
  )


if __name__ == "__main__":
  try:
    main()
  except SystemExit:
    pass
  except Exception as e:
    print(f"\nUNEXPECTED ERROR: {e}")
  input("\nPress Enter to exit...")

