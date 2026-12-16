import os
import platform
import shutil
import string
import sys
import tempfile
import threading
import time

SPINNER = ["|", "/", "-", "\\"]


def get_app_dir():
  if getattr(sys, "frozen", False):
    return os.path.dirname(sys.executable)
  return os.path.dirname(os.path.abspath(__file__))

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


def is_map_folder(folder_path):
  if not os.path.isdir(folder_path):
    return False
  for file in os.listdir(folder_path):
    if file.endswith(".pna") or file == "cline.dat":
      return True
  return False


def scan_folder(src_root):
  file_list = []
  total_bytes = 0
  for dirpath, _, filenames in os.walk(src_root):
    for fname in filenames:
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
      time.sleep(0.1)


def copy_folder_with_progress(src_root, dest_root):
  if os.path.exists(dest_root):
    shutil.rmtree(dest_root)

  file_list, total_bytes = scan_folder(src_root)
  os.makedirs(dest_root, exist_ok=True)
  chunk_size = 512 * 1024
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
    if os.path.exists(dest_root):
      shutil.rmtree(dest_root, ignore_errors=True)
    raise

  tracker.stop(completed=True)
def pick_from_list(items, prompt_text, allow_all=False):
  for i, item in enumerate(items, 1):
    print(f"  {i}. {item}")
  if allow_all and len(items) > 1:
    print(f"  {len(items) + 1}. ALL maps")

  choice = input(f"\n{prompt_text} (0 to cancel): ").strip()
  if not choice.isdigit() or int(choice) == 0:
    return None
  idx = int(choice)
  if 1 <= idx <= len(items):
    return [items[idx - 1]]
  if allow_all and len(items) > 1 and idx == len(items) + 1:
    return items
  return None


def swap_maps(tomtom_path, local_maps_dir, gps_maps, local_maps):
  if not gps_maps:
    print("\nNo maps on TomTom to swap. Use option 2 (Install) instead.")
    return
  if not local_maps:
    print("\nNo maps in PC 'maps' folder to swap with.")
    return

  print("\nStep 1: Which map on your TomTom do you want to REMOVE?")
  to_remove = pick_from_list(gps_maps, "Select GPS map to remove")
  if not to_remove:
    return
  map_out = to_remove[0]

  print("\nStep 2: Which map from your PC do you want to INSTALL?")
  to_install = pick_from_list(local_maps, "Select PC map to install")
  if not to_install:
    return
  map_in = to_install[0]

  src_in = os.path.join(local_maps_dir, map_in)
  dst_in = os.path.join(tomtom_path, map_in)
  src_out = os.path.join(tomtom_path, map_out)

  _, _, free_space = shutil.disk_usage(tomtom_path)
  _, freed_bytes = scan_folder(src_out)
  _, needed_bytes = scan_folder(src_in)

  if needed_bytes > (free_space + freed_bytes):
    print(
        f"\nERROR: Not enough space even after removing '{map_out}'."
        f" (Need {needed_bytes // (1024*1024)} MB, will have"
        f" {(free_space + freed_bytes) // (1024*1024)} MB)."
    )
    return

  with tempfile.TemporaryDirectory() as tmpdir:
    saved_favs = None
    cfg_path = os.path.join(src_out, "MapSettings.cfg")
    if os.path.exists(cfg_path):
      saved_favs = os.path.join(tmpdir, "MapSettings.cfg")
      shutil.copy2(cfg_path, saved_favs)

    backup_out = os.path.join(local_maps_dir, map_out)
    if not os.path.exists(backup_out):
      print(
          f"\nSaving '{map_out}' to PC 'maps' folder first (Press Ctrl+C to"
          " cancel):"
      )
      copy_folder_with_progress(src_out, backup_out)

    print(f"\nRemoving '{map_out}' from TomTom...")
    shutil.rmtree(src_out)

    print(f"Copying '{map_in}' to TomTom (Press Ctrl+C to cancel):")
    copy_folder_with_progress(src_in, dst_in)

    if saved_favs:
      if (
          input(
              f"\nTransfer your Favorites (MapSettings.cfg) to '{map_in}'?"
              " [Y/n]: "
          )
          .strip()
          .lower()
          != "n"
      ):
        shutil.copy2(saved_favs, os.path.join(dst_in, "MapSettings.cfg"))
        print("Favorites transferred.")

  print(f"\nDONE! Swapped '{map_out}' -> '{map_in}'.")


def install_map(tomtom_path, local_maps_dir, gps_maps, local_maps):
  if not local_maps:
    print(f"\nNo maps found in '{local_maps_dir}'.")
    return

  print("\nSelect a map from PC to install on TomTom:")
  selected = pick_from_list(local_maps, "Select map number")
  if not selected:
    return
  map_in = selected[0]

  src = os.path.join(local_maps_dir, map_in)
  dst = os.path.join(tomtom_path, map_in)

  _, _, free_space = shutil.disk_usage(tomtom_path)
  _, needed_bytes = scan_folder(src)
  if needed_bytes > free_space:
    print(
        f"\nERROR: Not enough free space ({needed_bytes // (1024*1024)} MB"
        f" needed, {free_space // (1024*1024)} MB free). Use Option 1 (Swap)"
        " instead."
    )
    return

  print(f"\nCopying '{map_in}' to TomTom (Press Ctrl+C to cancel):")
  copy_folder_with_progress(src, dst)

  for m in gps_maps:
    cfg = os.path.join(tomtom_path, m, "MapSettings.cfg")
    if os.path.exists(cfg):
      if (
          input(f"\nCopy your Favorites from '{m}' to '{map_in}'? [Y/n]: ")
          .strip()
          .lower()
          != "n"
      ):
        shutil.copy2(cfg, os.path.join(dst, "MapSettings.cfg"))
        print("Favorites copied.")
      break

  print(f"\nDONE! '{map_in}' installed.")


def extract_maps(tomtom_path, local_maps_dir, gps_maps):
  if not gps_maps:
    print("\nNo maps on TomTom to extract.")
    return

  print("\nSelect map(s) to extract from TomTom to PC:")
  to_extract = pick_from_list(gps_maps, "Select map number", allow_all=True)
  if not to_extract:
    return

  delete_after = (
      input(
          "Delete from TomTom after copying to free up space? (Move vs Copy)"
          " [y/N]: "
      )
      .strip()
      .lower()
      == "y"
  )

  for m in to_extract:
    src = os.path.join(tomtom_path, m)
    dst = os.path.join(local_maps_dir, m)

    if os.path.exists(dst):
      if (
          input(f"\n'{m}' already exists on PC. Overwrite? [y/N]: ")
          .strip()
          .lower()
          != "y"
      ):
        print(f"Skipped '{m}'.")
        continue

    print(f"\nExtracting '{m}' to PC (Press Ctrl+C to cancel):")
    copy_folder_with_progress(src, dst)

    if delete_after:
      print(f"Removing '{m}' from TomTom...")
      shutil.rmtree(src)

  print("\nDONE! Extraction complete.")


def main():
  script_dir = get_app_dir()
  local_maps_dir = os.path.join(script_dir, "maps")
  os.makedirs(local_maps_dir, exist_ok=True)

  tomtom_path = find_tomtom()
  if not tomtom_path:
    print("ERROR: No TomTom device found.")
    sys.exit(1)

  while True:
    gps_maps = sorted([
        d
        for d in os.listdir(tomtom_path)
        if is_map_folder(os.path.join(tomtom_path, d))
    ])
    local_maps = sorted([
        d
        for d in os.listdir(local_maps_dir)
        if is_map_folder(os.path.join(local_maps_dir, d))
    ])
    _, _, free_space = shutil.disk_usage(tomtom_path)

    print("\n" + "=" * 54)
    print(f"  TOMTOM MAP MANAGER  |  Free space: {free_space // (1024*1024)} MB")
    print("=" * 54)
    print(f"  On TomTom : {', '.join(gps_maps) if gps_maps else 'None'}")
    print(f"  On PC     : {', '.join(local_maps) if local_maps else 'None'}")
    print("-" * 54)
    print("  1. Swap a map (Replace GPS map with PC map + keep Favorites)")
    print("  2. Install a map (Add PC map to TomTom)")
    print("  3. Extract map(s) (Copy or Move from TomTom to PC)")
    print("  0. Exit")
    print("=" * 54)

    action = input("Select an option: ").strip()

    try:
      if action == "1":
        swap_maps(tomtom_path, local_maps_dir, gps_maps, local_maps)
      elif action == "2":
        install_map(tomtom_path, local_maps_dir, gps_maps, local_maps)
      elif action == "3":
        extract_maps(tomtom_path, local_maps_dir, gps_maps)
      elif action == "0":
        print("\nExiting... Remember to safely eject your TomTom!")
        break
      else:
        print("Invalid option.")
    except KeyboardInterrupt:
      print(
          "\n\nTransfer cancelled by user! Incomplete folder cleaned up"
          " safely."
      )


if __name__ == "__main__":
  try:
    main()
  except SystemExit:
    pass
  except Exception as e:
    print(f"\nUNEXPECTED ERROR: {e}")
  input("\nPress Enter to exit...")

