#!/bin/bash
# download_checkpoints.sh
# LightFC / LightFC-ViT のチェックポイントを Google Drive からDLして展開する

set -e

DEST_DIR="${1:-./checkpoints}"
mkdir -p "$DEST_DIR"

# gdown がなければインストール
if ! command -v gdown &> /dev/null; then
    pip install gdown
fi

# LightFC
gdown "https://drive.google.com/uc?id=1ns7NQJCt078547X483skqjX1qM1rBqLP" -O "$DEST_DIR/lightfc.zip"
# LightFC-ViT
gdown "https://drive.google.com/uc?id=1tckIW9P0RFheAAoGoSZR9Lgnet7-HNOL" -O "$DEST_DIR/lightfc_vit.zip"

# 展開（zip想定。実際の形式に応じて変更）
for f in "$DEST_DIR"/*.zip; do
    unzip -o "$f" -d "$DEST_DIR"
done

echo "Done. Checkpoints extracted to $DEST_DIR"