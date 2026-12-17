#!/bin/sh
set -eu
# Run from repository root. Uses synthetic fixtures only.
compose() { docker compose -f compose.yaml -f compose.homelab.yaml "$@"; }
compose exec -T studio sh -c '
  set -eu
  root=$(mktemp -d)
  trap "rm -rf \"$root\"" EXIT
  export TMPDIR="$root"
  python -c "from PIL import Image; import os; Image.new(\"RGB\",(800,800),\"blue\").save(os.path.join(os.environ[\"TMPDIR\"],\"fixture.png\"))"
  echo "Baseline cgroup memory:"
  cat /sys/fs/cgroup/memory.current 2>/dev/null || true
  time python -m renderer.video "$root/pilot.mp4" "$root/fixture.png" "$root/fixture.png" --profile tiktok --seconds 2 --motion ken-burns --transition crossfade --title "Pilot" --end-seconds 2
  ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height -of json "$root/pilot.mp4"
  echo "Cgroup memory peak (container lifetime):"
  cat /sys/fs/cgroup/memory.peak 2>/dev/null || true
  df -h "$root"
'
