#!/usr/bin/env python3
"""Convert assets/icon.png to a multi-size Windows .ico (needs Pillow)."""
import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
Image.open(src).convert("RGBA").save(dst, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("wrote", dst)
