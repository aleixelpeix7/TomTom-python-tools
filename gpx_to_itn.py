import os
import platform
import shutil
import string
import sys
import xml.etree.ElementTree as ET

MAX_TOMTOM_WAYPOINTS = 48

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

def parse_gpx(gpx_path):
  tree = ET.parse(gpx_path)
  root = tree.getroot()

  for elem in root.iter():
    if "}" in elem.tag:
      elem.tag = elem.tag.split("}", 1)[1]

  points = []
  for tag in ["rtept", "trkpt", "wpt"]:
    found = root.findall(f".//{tag}")
    if found:
      for pt in found:
        lat = float(pt.attrib["lat"])
        lon = float(pt.attrib["lon"])
        name_elem = pt.find("name")
        custom_name = (
            name_elem.text.strip().replace("|", "-").replace("\n", " ")
            if (name_elem is not None and name_elem.text)
            else None
        )
        points.append((lon, lat, custom_name))
      break

  return points

def downsample_points(points, max_pts=MAX_TOMTOM_WAYPOINTS):
  if len(points) <= max_pts:
    return points
  step = (len(points) - 1) / (max_pts - 1)
  return [points[round(i * step)] for i in range(max_pts)]

def write_itn(points, itn_path):
  total = len(points)
  with open(itn_path, "w", encoding="latin-1", errors="replace") as f:
    for idx, (lon, lat, custom_name) in enumerate(points):
      lon_int = int(round(lon * 100000))
      lat_int = int(round(lat * 100000))

      if custom_name:
        label = custom_name
      elif idx == 0:
        label = "Start"
      elif idx == total - 1:
        label = "Destination"
      else:
        label = f"Waypoint {idx + 1}"

      flag = 2 if idx == total - 1 else 0
      f.write(f"{lon_int}|{lat_int}|{label}|{flag}|\n")

def main():
  script_dir = os.path.dirname(os.path.abspath(__file__))
  gpx_dir = os.path.join(script_dir, "gpx")
  out_dir = os.path.join(script_dir, "itn_output")
  os.makedirs(gpx_dir, exist_ok=True)
  os.makedirs(out_dir, exist_ok=True)

  gpx_files = sorted(
      [f for f in os.listdir(gpx_dir) if f.lower().endswith(".gpx")]
  )
  if not gpx_files:
    print(f"No .gpx files found in '{gpx_dir}'.")
    print("Put your .gpx route files inside the 'gpx' folder and run again.")
    sys.exit(0)

  print("Available .gpx files:")
  for i, fname in enumerate(gpx_files, 1):
    print(f"  {i}. {fname}")

  choice = input("\nSelect file number to convert (or 0 to exit): ").strip()
  if not choice.isdigit() or not (1 <= int(choice) <= len(gpx_files)):
    print("Operation cancelled.")
    sys.exit(0)

  selected_gpx = gpx_files[int(choice) - 1]
  gpx_path = os.path.join(gpx_dir, selected_gpx)
  itn_name = os.path.splitext(selected_gpx)[0] + ".itn"
  local_itn_path = os.path.join(out_dir, itn_name)

  print(f"\nParsing '{selected_gpx}'...")
  points = parse_gpx(gpx_path)
  if len(points) < 2:
    print("ERROR: The GPX file must contain at least 2 points.")
    sys.exit(1)

  print(f"Found {len(points)} raw points.")
  if len(points) > MAX_TOMTOM_WAYPOINTS:
    points = downsample_points(points, MAX_TOMTOM_WAYPOINTS)
    print(
        f"Simplified cleanly to {len(points)} waypoints (TomTom ONE limit)."
    )

  write_itn(points, local_itn_path)
  print(f"Saved clean ITN file at: {local_itn_path}")

  tomtom_path = find_tomtom()
  if tomtom_path:
    gps_itn_dir = os.path.join(tomtom_path, "itn")
    os.makedirs(gps_itn_dir, exist_ok=True)
    shutil.copy2(local_itn_path, os.path.join(gps_itn_dir, itn_name))
    print(f"SUCCESS! Automatically copied '{itn_name}' to TomTom ({gps_itn_dir}).")
  else:
    print(
        "Note: No TomTom connected. Copy the .itn file to your GPS 'itn'"
        " folder later."
    )

if __name__ == "__main__":
  main()
