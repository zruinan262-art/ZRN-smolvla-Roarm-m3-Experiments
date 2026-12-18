#!/usr/bin/env bash
set -u
cd /mnt/f/VLA_Resources/Toolchain/installers
status=0
name=nvtop-3.4.0-x86_64.AppImage
if curl -fL --max-time 75 -sS -o "$name.partial" "https://github.com/Syllo/nvtop/releases/download/3.4.0/$name" &&
   printf '%s  %s\n' 61a0c11d9b0f7e78193acc9991d00b0dcc5ae1facd58a984414ae0cfbcd5ae6d "$name.partial" | sha256sum --strict -c; then
  mv "$name.partial" "$name"
else
  status=1
fi
mkdir -p debs
cd debs
for package in ros-humble-plotjuggler ros-humble-plotjuggler-ros ros-humble-plotjuggler-msgs ros-humble-data-tamer-cpp libqt5websockets5 liblua5.1-0; do
  spec=$(apt-get --print-uris download "$package" | head -1)
  read -r url file size hash <<< "$spec"
  url=${url//\'/}
  url=${url/http:/https:}
  if curl -fL --max-time 30 -sS -o "$file.partial" "$url" &&
     printf '%s  %s\n' "${hash#SHA256:}" "$file.partial" | sha256sum --strict -c; then
    mv "$file.partial" "$file"
    printf '%s\t%s\t%s\t%s\n' "$file" "$url" "$size" "$hash" >> sources.tsv
  else
    status=1
  fi
done
exit "$status"
