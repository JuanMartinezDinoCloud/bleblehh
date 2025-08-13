#!/bin/bash

set -e

echo "🏗️  Packaging Lambda function..."

rm -f lambda_function.zip

echo "📦 Creating Lambda function ZIP..."
cd function

echo "📄 Files to package:"
find . -name "*.py" -o -name "*.json" -o -name "*.yml" -o -name "*.yaml" | while read file; do
    echo "  - $file"
done

zip -r ../lambda_function.zip . -i "*.py" "*.json" "*.yml" "*.yaml"

cd ..

echo "✅ Lambda function packaged in lambda_function.zip"
echo "📁 Size: $(du -h lambda_function.zip | cut -f1)"
echo "📋 ZIP contents:"
unzip -l lambda_function.zip
