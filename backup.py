from datetime import datetime
import os
import platform
import shutil
import string
import sys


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


def main():
  script_dir = os.path.dirname(os.path.abspath(__file__))
  backups_dir = os.path.join(script_dir, "backups")
  os.makedirs(backups_dir, exist_ok=True)

  print("Searching for TomTom device...")
  tomtom_path = find_tomtom()

  if not tomtom_path:
    print("ERROR: No TomTom device found (missing ttgo.bif).")
    sys.exit(1)

  print(f"TomTom found at: {tomtom_path}")

  timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
  backup_folder_name = f"backup_{timestamp}"
  dest_path = os.path.join(backups_dir, backup_folder_name)

  print(f"Creating full backup in '{dest_path}'...")
  print("This may take a few minutes depending on your USB speed...")

  shutil.copytree(
      tomtom_path,
      dest_path,
      ignore=shutil.ignore_patterns(
          "System Volume Information", "$RECYCLE.BIN", ".Trash*"
      ),
  )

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

  print("DONE! Only the latest 2 backups are kept. You can safely eject your TomTom.")


if __name__ == "__main__":
  main()
