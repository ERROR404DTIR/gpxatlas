#!/usr/bin/env python3
"""Analyze GPX tracks without network access or third-party packages."""
from __future__ import annotations
import argparse, json, math, sys
from datetime import datetime
from pathlib import Path
import xml.etree.ElementTree as ET

EARTH_M = 6_371_008.8

def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]

def parse_time(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None

def distance_m(a, b):
    lat1, lon1 = math.radians(a["lat"]), math.radians(a["lon"])
    lat2, lon2 = math.radians(b["lat"]), math.radians(b["lon"])
    dlat, dlon = lat2-lat1, lon2-lon1
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 2 * EARTH_M * math.asin(min(1.0, math.sqrt(h)))

def load_points(path: Path):
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise ValueError(f"cannot read GPX: {exc}") from exc
    points = []
    for node in root.iter():
        if local(node.tag) not in {"trkpt", "rtept", "wpt"}:
            continue
        try:
            lat, lon = float(node.attrib["lat"]), float(node.attrib["lon"])
        except (KeyError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        item = {"lat": lat, "lon": lon, "ele": None, "time": None}
        for child in node:
            name = local(child.tag)
            if name == "ele":
                try: item["ele"] = float(child.text)
                except (TypeError, ValueError): pass
            elif name == "time":
                item["time"] = parse_time(child.text)
        points.append(item)
    if len(points) < 2:
        raise ValueError("GPX must contain at least two valid track, route or waypoint points")
    return points

def analyze(points):
    segments = [distance_m(a, b) for a, b in zip(points, points[1:])]
    total = sum(segments)
    elevations = [p["ele"] for p in points if p["ele"] is not None]
    gain = loss = 0.0
    for a, b in zip(points, points[1:]):
        if a["ele"] is not None and b["ele"] is not None:
            delta = b["ele"] - a["ele"]
            if delta > 0: gain += delta
            else: loss -= delta
    times = [p["time"] for p in points if p["time"] is not None]
    duration = (times[-1] - times[0]).total_seconds() if len(times) >= 2 else None
    if duration is not None and duration < 0: duration = None
    return {
        "points": len(points), "distance_m": round(total, 1),
        "distance_km": round(total / 1000, 3),
        "elevation_gain_m": round(gain, 1), "elevation_loss_m": round(loss, 1),
        "min_elevation_m": round(min(elevations), 1) if elevations else None,
        "max_elevation_m": round(max(elevations), 1) if elevations else None,
        "duration_seconds": round(duration) if duration is not None else None,
        "average_speed_kmh": round(total / duration * 3.6, 2) if duration and duration > 0 else None,
        "start": {"lat": points[0]["lat"], "lon": points[0]["lon"]},
        "end": {"lat": points[-1]["lat"], "lon": points[-1]["lon"]},
    }

def to_geojson(points):
    return {"type":"FeatureCollection","features":[{
        "type":"Feature","properties":{"source":"GPX"},
        "geometry":{"type":"LineString","coordinates":[[p["lon"],p["lat"],p["ele"]] if p["ele"] is not None else [p["lon"],p["lat"]] for p in points]}
    }]}

def self_test():
    a={"lat":0.0,"lon":0.0}; b={"lat":0.0,"lon":1.0}
    assert 111_000 < distance_m(a,b) < 112_000
    pts=[{"lat":0,"lon":0,"ele":10,"time":None},{"lat":0,"lon":1,"ele":15,"time":None},{"lat":0,"lon":2,"ele":12,"time":None}]
    report=analyze(pts)
    assert report["points"] == 3 and report["elevation_gain_m"] == 5 and report["elevation_loss_m"] == 3
    assert to_geojson(pts)["features"][0]["geometry"]["type"] == "LineString"
    print("Self-test passed.")

def main():
    parser=argparse.ArgumentParser(description="Offline GPX distance and elevation analyzer")
    parser.add_argument("file", nargs="?", type=Path, help="input .gpx file")
    parser.add_argument("--geojson", type=Path, help="write route geometry to this GeoJSON file")
    parser.add_argument("--pretty", action="store_true", help="pretty-print JSON report")
    parser.add_argument("--self-test", action="store_true", help="run built-in checks")
    args=parser.parse_args()
    if args.self_test:
        self_test(); return 0
    if not args.file:
        parser.error("provide a GPX file")
    try:
        points=load_points(args.file)
        report=analyze(points)
        print(json.dumps(report, indent=2 if args.pretty else None))
        if args.geojson:
            args.geojson.write_text(json.dumps(to_geojson(points), indent=2), encoding="utf-8")
    except (ValueError, OSError) as exc:
        print(f"gpxatlas: {exc}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
