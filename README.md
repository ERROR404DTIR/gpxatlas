# GPX Atlas

A small, offline GPX inspector for people who want useful route statistics without uploading their tracks to a website.

## What it does

- Reads GPX track, route and waypoint points.
- Calculates distance, elevation gain/loss, elevation range and elapsed time.
- Estimates average speed when timestamps are present.
- Exports the route geometry as GeoJSON.
- Runs with Python's standard library; no API key or network connection.

## Run

```bash
python3 main.py hike.gpx --pretty
python3 main.py hike.gpx --geojson hike.geojson
```

The report is JSON, so it can be piped into other tools:

```bash
python3 main.py walk.gpx | python3 -m json.tool
```

## Verify

```bash
python3 main.py --self-test
```

The built-in checks cover great-circle distance, elevation gain/loss and GeoJSON output.

## Notes

- Distances use the haversine formula and are approximate.
- Missing or malformed elevation/time values are ignored rather than guessed.
- The program only reads the GPX you specify and writes GeoJSON only when requested.
- GPX files are processed locally; nothing is uploaded.

## Project layout

- `main.py` — parser, analysis, GeoJSON exporter and self-test.
- `assets/route.svg` — lightweight animated route illustration.

## License

MIT. See [LICENSE](LICENSE).
