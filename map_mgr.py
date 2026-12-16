import os
import platform
import shutil
import string
import sys
import tempfile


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


def main():
  script_dir = os.path.dirname(os.path.abspath(__file__))
  local_maps_dir = os.path.join(script_dir, "maps")
  os.makedirs(local_maps_dir, exist_ok=True)

  tomtom_path = find_tomtom()
  if not tomtom_path:
    print("ERROR: No TomTom device found.")
    sys.exit(1)

  print(f"TomTom detected at: {tomtom_path}\n")

  gps_maps = [
      d
      for d in os.listdir(tomtom_path)
      if is_map_folder(os.path.join(tomtom_path, d))
  ]
  print(
      "Maps currently on TomTom:"
      f" {', '.join(gps_maps) if gps_maps else 'None'}"
  )

  local_maps = sorted([
      d
      for d in os.listdir(local_maps_dir)
      if is_map_folder(os.path.join(local_maps_dir, d))
  ])
  if not local_maps:
    print(f"\nNo maps found in '{local_maps_dir}'.")
    print(
        "Copy your already activated map folders here and run the script again."
    )
    sys.exit(0)

  print("\nAvailable maps in 'maps' folder:")
  for i, map_name in enumerate(local_maps, 1):
    print(f"  {i}. {map_name}")

  choice = input(
      "\nSelect the map number to install (or 0 to exit): "
  ).strip()
  if not choice.isdigit() or int(choice) == 0 or int(choice) > len(local_maps):
    print("Operation cancelled.")
    sys.exit(0)

  selected_map = local_maps[int(choice) - 1]
  src = os.path.join(local_maps_dir, selected_map)
  dst = os.path.join(tomtom_path, selected_map)

  with tempfile.TemporaryDirectory() as tmpdir:
    saved_settings_path = None

    if gps_maps:
      for m in gps_maps:
        candidate = os.path.join(tomtom_path, m, "MapSettings.cfg")
        if os.path.exists(candidate):
          saved_settings_path = os.path.join(tmpdir, "MapSettings.cfg")
          shutil.copy2(candidate, saved_settings_path)
          print(f"\nFound favorites & settings (MapSettings.cfg) in '{m}'.")
          break

      delete_old = (
          input(
              "Do you want to delete the current map(s) on the GPS"
              f" ({', '.join(gps_maps)}) before copying the new one? [y/N]: "
          )
          .strip()
          .lower()
      )
      if delete_old == "y":
        for m in gps_maps:
          m_path = os.path.join(tomtom_path, m)
          if not os.path.exists(os.path.join(local_maps_dir, m)):
            print(
                f"Backing up '{m}' to local 'maps' folder before deleting..."
            )
            shutil.copytree(m_path, os.path.join(local_maps_dir, m))
          print(f"Deleting '{m}' from TomTom...")
          shutil.rmtree(m_path)

    _, _, free_space = shutil.disk_usage(tomtom_path)
    map_size = sum(
        os.path.getsize(os.path.join(dirpath, filename))
        for dirpath, _, filenames in os.walk(src)
        for filename in filenames
    )

    if map_size > free_space:
      print(
          "\nERROR: Not enough free space on TomTom (Required:"
          f" {map_size // (1024*1024)} MB, Available:"
          f" {free_space // (1024*1024)} MB)."
      )
      sys.exit(1)

    print(
        f"\nCopying '{selected_map}' to TomTom (this may take a few minutes"
        " over USB 1.1)..."
    )
    if os.path.exists(dst):
      shutil.rmtree(dst)
    shutil.copytree(src, dst)

    if saved_settings_path:
      keep_favs = (
          input(
              "Do you want to transfer your saved favorites (MapSettings.cfg)"
              f" to '{selected_map}'? [Y/n]: "
          )
          .strip()
          .lower()
      )
      if keep_favs != "n":
        shutil.copy2(saved_settings_path, os.path.join(dst, "MapSettings.cfg"))
        print("Favorites and recent destinations restored successfully.")

  print(
      "\nDONE! Remember to safely eject the device before unplugging it."
  )


if __name__ == "__main__":
  main()
