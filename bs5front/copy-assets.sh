#!/bin/bash

echo "Cleaning old assets."
rm -rf ../celeryanalytics/static/celeryanalytics/static
rm -rf ../celeryanalytics/static/celeryanalytics/assets
rm -f ../celeryanalytics/static/celeryanalytics/manifest.json
echo "Copying new assets."
cp build/static/.vite/manifest.json ../celeryanalytics/static/celeryanalytics/manifest.json
cp -r build/static/assets ../celeryanalytics/static/celeryanalytics/assets
# copy the image/css assets to the correct place, if any were emitted.
if [ -d build/static/static/celeryanalytics/static ]; then
  cp -r build/static/static/celeryanalytics/static ../celeryanalytics/static/celeryanalytics/static
fi
echo "Assets copied successfully."
