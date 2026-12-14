
from pathlib import Path

import numpy as np
import torch
from torchreid.utils import FeatureExtractor


class OSNetExtractor:
    """Extract normalized appearance embeddings from person images."""

    def __init__(self, model_path=None):
        root = Path(__file__).resolve().parents[3]

        if model_path is None:
            matches = sorted(
                (root / "models").glob("osnet_x1_0_msmt17*.pth")
            )
            if not matches:
                raise FileNotFoundError("OSNet weights not found.")
            model_path = matches[0]

        self.device = (
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.extractor = FeatureExtractor(
            model_name="osnet_x1_0",
            model_path=str(model_path),
            device=self.device,
            verbose=False,
        )

    def extract(self, image):
        """
        Accept an image path or a NumPy RGB image.
        Return a normalized appearance embedding.
        """
        if isinstance(image, (str, Path)):
            if not Path(image).is_file():
                raise FileNotFoundError(image)
            image = str(image)

        with torch.inference_mode():
            features = self.extractor([image])
            features = torch.nn.functional.normalize(
                features, p=2, dim=1
            )

        return features[0].cpu().numpy().astype(np.float32)

    @staticmethod
    def similarity(embedding_a, embedding_b):
        """Cosine similarity between normalized embeddings."""
        a = np.asarray(embedding_a, dtype=np.float32)
        b = np.asarray(embedding_b, dtype=np.float32)

        denominator = (
            np.linalg.norm(a) * np.linalg.norm(b)
        )

        if denominator == 0:
            return 0.0

        return float(np.dot(a, b) / denominator)
