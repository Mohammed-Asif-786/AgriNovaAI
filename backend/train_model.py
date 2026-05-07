from pathlib import Path
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator

tf.random.set_seed(42)
np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATASET_DIR = PROJECT_DIR / "dataset"
MODEL_DIR = PROJECT_DIR / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

IMG_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 35


def build_generators():
    train_datagen = ImageDataGenerator(
        rescale=1.0 / 255,
        validation_split=0.2,
        rotation_range=18,
        width_shift_range=0.15,
        height_shift_range=0.15,
        zoom_range=0.2,
        horizontal_flip=True,
        brightness_range=[0.8, 1.2],
    )

    valid_datagen = ImageDataGenerator(
        rescale=1.0 / 255,
        validation_split=0.2,
    )

    train_gen = train_datagen.flow_from_directory(
        str(DATASET_DIR),
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        subset="training",
        shuffle=True,
    )

    valid_gen = valid_datagen.flow_from_directory(
        str(DATASET_DIR),
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        subset="validation",
        shuffle=False,
    )

    return train_gen, valid_gen


def compute_class_weight(train_gen):
    class_counts = np.bincount(train_gen.classes)
    total = len(train_gen.classes)
    num_classes = train_gen.num_classes
    return {
        i: (total / (num_classes * count))
        for i, count in enumerate(class_counts)
        if count > 0
    }


def build_model(num_classes):
    base = tf.keras.applications.MobileNetV2(
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False

    inputs = tf.keras.layers.Input(shape=(IMG_SIZE[0], IMG_SIZE[1], 3))
    x = base(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.35)(x)
    x = tf.keras.layers.Dense(128, activation="relu")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax")(x)
    model = tf.keras.Model(inputs=inputs, outputs=outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def save_metadata(history, train_gen):
    class_map = {str(idx): name for name, idx in train_gen.class_indices.items()}
    (MODEL_DIR / "class_names.json").write_text(json.dumps(class_map, indent=2), encoding="utf-8")

    final_metrics = {
        "train_accuracy": float(history.history.get("accuracy", [0])[-1]),
        "val_accuracy": float(history.history.get("val_accuracy", [0])[-1]),
        "train_loss": float(history.history.get("loss", [0])[-1]),
        "val_loss": float(history.history.get("val_loss", [0])[-1]),
    }
    (MODEL_DIR / "training_metrics.json").write_text(json.dumps(final_metrics, indent=2), encoding="utf-8")


def main():
    train_gen, valid_gen = build_generators()
    class_weight = compute_class_weight(train_gen)
    model = build_model(train_gen.num_classes)

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=6,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=3,
            min_lr=1e-6,
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_DIR / "plant_disease_model.h5"),
            monitor="val_accuracy",
            save_best_only=True,
            mode="max",
        ),
    ]

    history = model.fit(
        train_gen,
        validation_data=valid_gen,
        epochs=EPOCHS,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1,
    )

    save_metadata(history, train_gen)
    print("Model saved to:", MODEL_DIR / "plant_disease_model.h5")


if __name__ == "__main__":
    main()