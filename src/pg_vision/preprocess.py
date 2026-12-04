"""ONE preprocessing definition, used by BOTH training and inference (and serialised into ModelRecord.preprocessing).

If training and serving preprocess differently, the model sees a different world in production. So:
  * training calls Preprocessor.batch(...)
  * the inference service rebuilds the SAME Preprocessor from the model record: Preprocessor.from_dict(record.preprocessing)
  * tests check both paths give identical arrays.

Train-only augmentations must keep the defect's meaning. See SAFE_AUGMENTATIONS / UNSAFE_AUGMENTATIONS.
"""
from __future__ import annotations

import io
from dataclasses import asdict, dataclass
from typing import Any, Optional

import numpy as np
from PIL import Image

# grey replicated to 3 channels: average of the ImageNet channel statistics (what the pretrained backbone expects)
DEFAULT_MEAN = 0.449
DEFAULT_STD = 0.226

SAFE_AUGMENTATIONS = {
    "horizontal_flip": "A crack mirrored is still a crack. Cells have no preferred left/right.",
    "vertical_flip": "Same reason; busbars stay vertical.",
    "exposure_jitter_10pct": "Real EL exposure varies by a few %. Small changes keep every dark line visible.",
    "small_shift_2pct": "Cell placement varies slightly at the station.",
}
UNSAFE_AUGMENTATIONS = {
    "heavy_blur": "Erases 1-3 px cracks: a defect image becomes a 'good' image with a defect label.",
    "large_random_crop": "Can cut the only defect out of the frame (label becomes wrong).",
    "cutmix_or_mixup": "Pastes defects into good cells or blends labels: fabricates defects that do not exist.",
    "colour_or_intensity_inversion": "Dark cracks become bright lines: not a physical EL appearance.",
    "strong_contrast_stretch": "Turns poly grain boundaries into crack-like edges (fabricates look-alikes).",
    "random_erasing_or_occlusion_patches": "Draws dark rectangles that look like dead areas / finger breaks.",
    "rotation_90": "Busbars become horizontal: a cell layout the line never produces (OK only if the camera can rotate).",
}


@dataclass(frozen=True)
class Preprocessor:
    size: int = 224
    mean: float = DEFAULT_MEAN
    std: float = DEFAULT_STD
    channels: int = 3
    resample: str = "bilinear"

    # ------------------------------------------------------------------ (de)serialisation
    def to_dict(self) -> dict[str, Any]:
        return {"resize": self.size, **{k: v for k, v in asdict(self).items() if k != "size"}, "layout": "NCHW",
                "input": "grey uint8 -> [0,1] -> (x-mean)/std -> replicated to channels"}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Preprocessor:
        return cls(size=int(d.get("resize", d.get("size", 224))), mean=float(d.get("mean", DEFAULT_MEAN)),
                   std=float(d.get("std", DEFAULT_STD)), channels=int(d.get("channels", 3)),
                   resample=str(d.get("resample", "bilinear")))

    # ------------------------------------------------------------------ transforms
    def to_grey(self, img: np.ndarray | Image.Image) -> np.ndarray:
        """Any PIL image / array -> grey uint8 HxW at the model size."""
        if not isinstance(img, Image.Image):
            arr = np.asarray(img)
            if arr.ndim == 3:
                arr = arr[..., :3].mean(axis=2)
            img = Image.fromarray(arr.astype(np.uint8))
        if img.mode != "L":
            img = img.convert("L")
        if img.size != (self.size, self.size):
            rs = Image.Resampling.BILINEAR if self.resample == "bilinear" else Image.Resampling.NEAREST
            img = img.resize((self.size, self.size), rs)
        return np.asarray(img, dtype=np.uint8)

    def __call__(self, img: np.ndarray | Image.Image) -> np.ndarray:
        """One image -> float32 [channels, size, size]."""
        g = self.to_grey(img).astype(np.float32) / 255.0
        g = (g - self.mean) / self.std
        return np.repeat(g[None], self.channels, axis=0).astype(np.float32)

    def batch(self, imgs) -> np.ndarray:
        """Many images (list or uint8 array [n,h,w]) -> float32 [n, channels, size, size]."""
        return np.stack([self(im) for im in imgs]).astype(np.float32) if len(imgs) else \
            np.zeros((0, self.channels, self.size, self.size), np.float32)

    def decode(self, data: bytes) -> np.ndarray:
        """Encoded bytes (PNG/JPEG) -> grey uint8 at its ORIGINAL size (the quality gate looks at this)."""
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            return np.asarray(im.convert("L"), dtype=np.uint8)


def augment_batch(x, generator=None, exposure: float = 0.1, flips: bool = True):
    """Train-only, defect-preserving augmentation on a torch batch [n,c,h,w] (already normalised).

    Flips and a small exposure change applied in the raw [0,1] space. Nothing here can erase or invent a defect.
    """
    import torch

    g = generator
    if flips and torch.rand(1, generator=g).item() < 0.5:
        x = x.flip(3)
    if flips and torch.rand(1, generator=g).item() < 0.5:
        x = x.flip(2)
    if exposure:
        f = 1 + exposure * 2 * (torch.rand(len(x), 1, 1, 1, generator=g) - 0.5)
        x = (x * DEFAULT_STD + DEFAULT_MEAN) * f
        x = (x - DEFAULT_MEAN) / DEFAULT_STD
    return x


# ----------------------------------------------------------------------------- image statistics (audit, quality gate, drift)
def sharpness(g: np.ndarray) -> float:
    """Variance of a 4-neighbour Laplacian on the grey image in [0,255]. Low = blurred."""
    a = g.astype(np.float32)
    if a.shape[0] < 3 or a.shape[1] < 3:
        return 0.0
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())


def image_stats(g: np.ndarray, ref_size: Optional[int] = None) -> dict[str, float]:
    """mean, std, contrast (p99-p1), sharpness (Laplacian variance, size-normalised), saturated / dark pixel shares."""
    a = g.astype(np.float32)
    if ref_size and a.shape[0] != ref_size:
        a = np.asarray(Image.fromarray(g).resize((ref_size, ref_size), Image.Resampling.BILINEAR), dtype=np.float32)
    p1, p99 = np.percentile(a, [1, 99])
    return {
        "mean": float(a.mean()),
        "std": float(a.std()),
        "contrast": float(p99 - p1),
        "sharpness": sharpness(a),
        "saturated_share": float((a >= 250).mean()),
        "dark_share": float((a <= 5).mean()),
    }
