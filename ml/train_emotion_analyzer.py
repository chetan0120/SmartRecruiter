"""
Training script for Emotion Analyzer model.
This trains a model to predict emotion metrics (confidence, engagement, positivity) from video/audio features.
"""
import tensorflow as tf
import numpy as np
import os
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense, Dropout, BatchNormalization
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
import json


class EmotionAnalyzerTrainer:
    """Trainer for emotion analyzer model."""
    
    def __init__(self, input_dim=128, hidden_dims=[256, 128, 64]):
        self.input_dim = input_dim  # Feature vector dimension
        self.hidden_dims = hidden_dims
        self.model = None
    
    def build_model(self) -> Model:
        """Build the emotion analyzer model."""
        inputs = Input(shape=(self.input_dim,))
        
        x = inputs
        for dim in self.hidden_dims:
            x = Dense(dim, activation='relu')(x)
            x = BatchNormalization()(x)
            x = Dropout(0.3)(x)
        
        # Output layer: 3 metrics (confidence, engagement, positivity)
        outputs = Dense(3, activation='sigmoid', name='emotion_metrics')(x)
        
        model = Model(inputs=inputs, outputs=outputs)
        model.compile(
            optimizer='adam',
            loss='mse',  # Mean squared error for regression
            metrics=['mae', 'mse']
        )
        
        return model
    
    def train(self, X_train: np.ndarray, y_train: np.ndarray,
              X_val: np.ndarray = None, y_val: np.ndarray = None,
              epochs=100, batch_size=32, model_dir='models/emotion_analyzer'):
        """Train the model."""
        os.makedirs(model_dir, exist_ok=True)
        
        self.model = self.build_model()
        
        callbacks = [
            ModelCheckpoint(
                os.path.join(model_dir, 'best_model.h5'),
                monitor='val_loss' if X_val is not None else 'loss',
                save_best_only=True,
                verbose=1
            ),
            EarlyStopping(
                monitor='val_loss' if X_val is not None else 'loss',
                patience=15,
                restore_best_weights=True,
                verbose=1
            )
        ]
        
        validation_data = (X_val, y_val) if X_val is not None else None
        
        history = self.model.fit(
            X_train, y_train,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )
        
        # Save as SavedModel
        self.model.export(os.path.join(model_dir, 'saved_model'))
        
        # Save model metadata
        metadata = {
            'input_dim': self.input_dim,
            'hidden_dims': self.hidden_dims,
            'output_dim': 3,
            'output_names': ['confidence', 'engagement', 'positivity']
        }
        
        with open(os.path.join(model_dir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Model saved to {model_dir}")
        return history
    
    def load_model(self, model_dir='models/emotion_analyzer'):
        """Load trained model."""
        self.model = tf.keras.models.load_model(os.path.join(model_dir, 'saved_model'))
        
        with open(os.path.join(model_dir, 'metadata.json'), 'r') as f:
            metadata = json.load(f)
            self.input_dim = metadata['input_dim']
            self.hidden_dims = metadata['hidden_dims']


def generate_sample_features(num_samples=500, feature_dim=128):
    """Generate sample feature vectors (simulating extracted video/audio features)."""
    # Simulate feature extraction from video/audio
    # In production, these would come from actual feature extraction (facial landmarks, MFCC, etc.)
    
    X = np.random.randn(num_samples, feature_dim)
    # Normalize features
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-8)
    
    # Generate corresponding emotion labels
    # Simulate correlation between features and emotions
    y = np.zeros((num_samples, 3))
    
    for i in range(num_samples):
        # Confidence: correlated with feature magnitude
        confidence = np.clip(0.5 + 0.3 * np.tanh(np.linalg.norm(X[i]) / 10), 0, 1)
        
        # Engagement: correlated with certain features
        engagement = np.clip(0.5 + 0.3 * np.tanh(X[i, 0] + X[i, 1]), 0, 1)
        
        # Positivity: correlated with other features
        positivity = np.clip(0.5 + 0.3 * np.tanh(X[i, 2] + X[i, 3]), 0, 1)
        
        y[i] = [confidence, engagement, positivity]
    
    return X, y


if __name__ == '__main__':
    print("=" * 60)
    print("Training Emotion Analyzer Model")
    print("=" * 60)
    
    # Generate sample data
    print("\n1. Generating sample training data...")
    print("   (In production, use real extracted features from video/audio)")
    
    feature_dim = 128  # Dimension of extracted features
    X, y = generate_sample_features(num_samples=1000, feature_dim=feature_dim)
    
    # Split data
    split_idx = int(len(X) * 0.8)
    X_train = X[:split_idx]
    y_train = y[:split_idx]
    X_val = X[split_idx:]
    y_val = y[split_idx:]
    
    print(f"Training samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    print(f"Feature dimension: {feature_dim}")
    print(f"Output metrics: confidence, engagement, positivity")
    
    # Initialize trainer
    trainer = EmotionAnalyzerTrainer(
        input_dim=feature_dim,
        hidden_dims=[256, 128, 64]
    )
    
    # Train model
    print("\n2. Training model...")
    history = trainer.train(
        X_train, y_train,
        X_val, y_val,
        epochs=50,
        batch_size=32
    )
    
    print("\n3. Training complete!")
    print(f"Model saved to: models/emotion_analyzer/")
    print("\nNote: This model expects extracted features, not raw video/audio.")
    print("Raw media should be deleted immediately after feature extraction.")

