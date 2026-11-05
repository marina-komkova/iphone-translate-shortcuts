#!/bin/sh
# Собирает и подписывает команды из src/ в shortcuts/. Нужен macOS (команда `shortcuts sign`).
set -e
cd "$(dirname "$0")"
TMP=$(mktemp -d)
build() {
  python3 "src/$1.py" "$TMP/$1.shortcut"
  shortcuts sign --mode anyone --input "$TMP/$1.shortcut" --output "shortcuts/$2.shortcut"
  echo "✓ $2"
}
build perevedi      "Переведи"
build perevedi_ai   "Переведи ИИ"
build perevedi_foto "Переведи фото"
rm -rf "$TMP"
