from datetime import datetime, timezone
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


def parse_bif(tomtom_path):
  info = {}
  bif_path = os.path.join(tomtom_path, "ttgo.bif")
  with open(bif_path, "r", encoding="latin-1") as f:
    for line in f:
      if "=" in line:
        key, val = line.split("=", 1)
        info[key.strip()] = val.strip()
  return info


def check_quickgpsfix(tomtom_path):
  meta_path = os.path.join(tomtom_path, "ephem", "ee_meta.txt")
  if not os.path.exists(meta_path):
    return "Missing (No ee_meta.txt found)"

  with open(meta_path, "r", encoding="latin-1") as f:
    for line in f:
      if line.startswith("Expiry="):
        try:
          expiry_ts = int(line.split("=", 1)[1].strip())
          expiry_dt = datetime.fromtimestamp(expiry_ts, tz=timezone.utc)
          now_dt = datetime.now(tz=timezone.utc)
          status = "EXPIRED" if expiry_dt < now_dt else "VALID"
          return f"{expiry_dt.strftime('%Y-%m-%d %H:%M UTC')} [{status}]"
        except ValueError:
          return "Unknown format"
  return "Unknown (No Expiry tag found)"


def is_map_folder(folder_path):
  if not os.path.isdir(folder_path):
    return False
  for file in os.listdir(folder_path):
    if file.endswith(".pna") or file == "cline.dat":
      return True
  return False


def main():
  tomtom_path = find_tomtom()
  if not tomtom_path:
    print("ERROR: No TomTom device found.")
    sys.exit(1)

  bif = parse_bif(tomtom_path)
  total, used, free = shutil.disk_usage(tomtom_path)

  maps = [
      d
      for d in os.listdir(tomtom_path)
      if is_map_folder(os.path.join(tomtom_path, d))
  ]

  print("=" * 50)
  print("           TOMTOM DEVICE INFORMATION")
  print("=" * 50)
  print(f"Mount Path      : {tomtom_path}")
  print(f"Device Name     : {bif.get('DeviceName', 'Unknown')}")
  print(f"Serial Number   : {bif.get('DeviceSerialNumber', 'Unknown')}")
  print(f"Device UniqueID : {bif.get('DeviceUniqueID', 'Unknown')}")
  print(
      f"Navcore Version : {bif.get('ApplicationVersionVersionNumber', 'Unknown')}"
      f" (Build {bif.get('ApplicationVersion', 'Unknown')})"
  )
  print(f"Bootloader      : {bif.get('BootLoaderVersion', 'Unknown')}")
  print(f"GPS Chip Type   : {bif.get('GPSFirmwareVersion', 'Unknown')}")
  print("-" * 50)
  print(
      f"Storage Total   : {total // (1024*1024)} MB"
  )
  print(
      f"Storage Used    : {used // (1024*1024)} MB"
  )
  print(
      f"Storage Free    : {free // (1024*1024)} MB"
  )
  print("-" * 50)
  print(f"Installed Maps  : {', '.join(maps) if maps else 'None'}")
  print(f"QuickGPSfix     : {check_quickgpsfix(tomtom_path)}")
  print("=" * 50)


if __name__ == "__main__":
  try:
    main()
  except SystemExit:
    pass
  except Exception as e:
    print(f"\nUNEXPECTED ERROR: {e}")
  input("\nPress Enter to exit...")
