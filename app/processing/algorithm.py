from __future__ import annotations

from pathlib import Path
from typing import Any
import time

import numpy as np
import pandas as pd
from PIL import Image


def process_image_to_dataframe(image_path: Path, params: dict[str, Any]) -> pd.DataFrame:
    """Example algorithm: compute basic per-channel statistics.

    Params may include keys like 'sample_stride' to downsample pixels.
    """
    image = Image.open(image_path).convert('RGB')
    arr = np.array(image)

    stride = int(params.get('sample_stride', 1) or 1)
    arr = arr[::stride, ::stride, :]

    # Simulate long-running work
    time.sleep(0.5)

    channels = ['R', 'G', 'B']
    rows = []
    for i, ch in enumerate(channels):
        data = arr[:, :, i].astype(np.float32).reshape(-1)
        rows.append({
            'channel': ch,
            'min': float(np.min(data)),
            'max': float(np.max(data)),
            'mean': float(np.mean(data)),
            'std': float(np.std(data)),
            'num_samples': int(data.size),
        })
    df = pd.DataFrame(rows)
    return df


