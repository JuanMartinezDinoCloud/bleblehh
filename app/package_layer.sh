#!/bin/bash

set -e

echo "🏗️  Packaging Lambda layer..."

rm -rf temp_layer
rm -f lambda_layer.zip

mkdir -p temp_layer/python

echo "📦 Copying layer code..."
cp -r layer/python/* temp_layer/python/

echo "📥 Installing dependencies..."
if [ -f "layer/requirements.txt" ]; then
    pip install -r layer/requirements.txt -t temp_layer/python/
fi

echo "🗜️  Creating ZIP file..."
cd temp_layer
zip -r ../lambda_layer.zip .
cd ..

rm -rf temp_layer

echo "✅ Layer packaged in lambda_layer.zip"
echo "📁 Size: $(du -h lambda_layer.zip | cut -f1)"
