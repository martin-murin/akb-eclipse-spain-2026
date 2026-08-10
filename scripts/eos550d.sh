#!/bin/bash

#first time need to type to terminal gio mount -s gphoto2

# --- CONSTANTS ---
ISO="800"
APERTURE="8"
IMAGE_QUAL="RAW"
CAPTURE_TARGET="1"
PORT="usb:001,011"

echo "Starting camera setup..."

# 1. Initialize an array with the base configuration commands
CMD=(gphoto2 
  --set-config capturetarget="$CAPTURE_TARGET"
  --set-config iso="$ISO" 
  --set-config aperture="$APERTURE" 
  --set-config imageformat="$IMAGE_QUAL"
)

# 2. Append the shutter speeds and capture commands for all loops
for i in {0..2}; do
  CMD+=(--set-config shutterspeed="1/350" --capture-image --port $PORT)
  CMD+=(--set-config shutterspeed="1/180" --capture-image --port $PORT)
  CMD+=(--set-config shutterspeed="1/90" --capture-image --port $PORT)
  CMD+=(--set-config shutterspeed="1/45" --capture-image --port $PORT)
  CMD+=(--set-config shutterspeed="1/20" --capture-image --port $PORT)
  CMD+=(--set-config shutterspeed="1/10" --capture-image --port $PORT)
done

# 3. Execute everything in one single USB session
echo "Executing captures..."
"${CMD[@]}"

echo "Done!"