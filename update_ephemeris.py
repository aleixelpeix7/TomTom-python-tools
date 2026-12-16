import os
import platform
import shutil
import string
import subprocess
import sys
import tempfile
import urllib.request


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


def get_device_id(tomtom_path):
  bif_path = os.path.join(tomtom_path, "ttgo.bif")
  with open(bif_path, "r", encoding="latin-1") as f:
    for line in f:
      if line.startswith("DeviceUniqueID="):
        return line.split("=", 1)[1].strip().replace(" ", "")
  return "1"


def main():
  print("Searching for TomTom device...")
  tomtom_path = find_tomtom()

  if not tomtom_path:
    print("ERROR: No TomTom device found (missing ttgo.bif).")
    sys.exit(1)

  device_id = get_device_id(tomtom_path)
  print(f"TomTom found at: {tomtom_path} (ID: {device_id})")

  url = f"http://home.tomtom.com/download/Ephemeris.cab?type=ephemeris&eeProvider=globalLocate&devicecode={device_id}"
  ephem_folder = os.path.join(tomtom_path, "ephem")
  os.makedirs(ephem_folder, exist_ok=True)

  with tempfile.TemporaryDirectory() as tmpdir:
    cab_path = os.path.join(tmpdir, "Ephemeris.cab")
    print("Downloading latest QuickGPSfix file...")
    urllib.request.urlretrieve(url, cab_path)

    for file in os.listdir(ephem_folder):
      file_path = os.path.join(ephem_folder, file)
      if os.path.isfile(file_path):
        os.remove(file_path)

    print(f"Extracting new files to {ephem_folder}...")
    if platform.system() == "Windows":
      subprocess.run(
          ["expand.exe", cab_path, "-F:*", ephem_folder],
          check=True,
          stdout=subprocess.DEVNULL,
      )
    else:
      if not shutil.which("cabextract"):
        print(
            "ERROR: 'cabextract' is required on Linux (e.g., sudo apt install"
            " cabextract)."
        )
        sys.exit(1)
      subprocess.run(
          ["cabextract", "-q", "-d", ephem_folder, cab_path], check=True
      )

  print("DONE! You can now safely eject your TomTom.")


if __name__ == "__main__":
  try:
    main()
  except SystemExit:
    pass
  except Exception as e:
    print(f"\nUNEXPECTED ERROR: {e}")
  input("\nPress Enter to exit...")

