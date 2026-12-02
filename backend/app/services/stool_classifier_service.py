from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image


CLASS_NAMES = ["hard", "formed", "loose", "watery"]
IMAGE_SIZE = 224


class StoolClassifierService:
    def __init__(self, weights_path: Path):
        self.weights_path = Path(weights_path)
        self._model = None
        self._preprocess_input = None

    def predict(self, image_bytes: bytes) -> dict:
        model = self._get_model()
        image = self._prepare_image(image_bytes)
        probabilities = model.predict(image, verbose=0)[0]
        class_index = int(np.argmax(probabilities))
        return {
            "label": CLASS_NAMES[class_index],
            "confidence": float(probabilities[class_index]),
            "probabilities": {
                class_name: float(probabilities[index])
                for index, class_name in enumerate(CLASS_NAMES)
            },
            "weights_path": str(self.weights_path),
        }

    def _get_model(self):
        if self._model is None:
            if not self.weights_path.exists():
                raise FileNotFoundError(f"Stool classifier weights not found: {self.weights_path}")
            model = self._build_model()
            model.load_weights(str(self.weights_path))
            self._model = model
        return self._model

    def _build_model(self):
        import tensorflow as tf

        self._preprocess_input = tf.keras.applications.resnet50.preprocess_input
        base = tf.keras.applications.ResNet50(
            include_top=False,
            weights=None,
            input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
        )
        base.trainable = False
        inputs = tf.keras.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, 3))
        features = base(inputs, training=False)
        pooled = tf.keras.layers.GlobalAveragePooling2D()(features)
        hidden = tf.keras.layers.Dropout(0.30)(pooled)
        hidden = tf.keras.layers.Dense(128, activation="relu")(hidden)
        hidden = tf.keras.layers.Dropout(0.30)(hidden)
        outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax")(hidden)
        return tf.keras.Model(inputs, outputs, name="resnet50_bitss_classifier")

    def _prepare_image(self, image_bytes: bytes) -> np.ndarray:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image = image.convert("RGB").resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
            batch = np.expand_dims(np.asarray(image, dtype=np.float32), axis=0)

        if self._preprocess_input is None:
            self._get_model()
        return self._preprocess_input(batch)
