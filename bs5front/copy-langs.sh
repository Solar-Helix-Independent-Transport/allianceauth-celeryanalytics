#!/bin/bash
echo "Cleaning old translations."
rm -rf ../celeryanalytics/static/celeryanalytics/i18n
echo "Copying new translations."
cp -r i18n ../celeryanalytics/static/celeryanalytics/i18n
echo "Translations copied successfully."
