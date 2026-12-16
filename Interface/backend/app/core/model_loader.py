"""Load and validate a saved Keras segmentation checkpoint."""

from pathlib import Path

if __package__ in {"application.core", "webapp.streamlit_legacy.core"}:
    from ..config import INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH, NUMBER_OF_CLASSES
else:
    from app.settings import INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH, NUMBER_OF_CLASSES


def load_keras_model(path: Path):
    model_path = Path(path)
    if not model_path.is_file():
        raise FileNotFoundError(f"Model checkpoint not found: {model_path}")
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError(
            "TensorFlow is not installed. Activate the application environment "
            "and install webapp/streamlit_legacy/requirements.txt."
        ) from exc

    model = tf.keras.models.load_model(str(model_path), compile=False)
    expected_input = (None, INPUT_HEIGHT, INPUT_WIDTH, INPUT_CHANNELS)
    expected_output = (None, INPUT_HEIGHT, INPUT_WIDTH, NUMBER_OF_CLASSES)
    if tuple(model.input_shape) != expected_input:
        raise ValueError(
            f"Checkpoint input shape {model.input_shape} does not match "
            f"the required {expected_input}."
        )
    if tuple(model.output_shape) != expected_output:
        raise ValueError(
            f"Checkpoint output shape {model.output_shape} does not match "
            f"the required {expected_output}."
        )
    return model
