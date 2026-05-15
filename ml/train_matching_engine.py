"""
Training script for Matching Engine model.
This trains a ranking model to score candidate-JD matches.
"""
import tensorflow as tf
import numpy as np
import os
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense, Dropout, BatchNormalization
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
import json


class MatchingEngineTrainer:
    """Trainer for matching engine model."""
    
    def __init__(self, input_dim=5, hidden_dims=[64, 32, 16]):
        """
        Initialize trainer.
        
        Input features:
        0: skill_overlap (0-1)
        1: years_match (0-1)
        2: assessment_score (0-1)
        3: recency (0-1)
        4: emotion_score (0-1)
        """
        self.input_dim = input_dim
        self.hidden_dims = hidden_dims
        self.model = None
    
    def build_model(self) -> Model:
        """Build the matching engine model."""
        inputs = Input(shape=(self.input_dim,))
        
        x = inputs
        for dim in self.hidden_dims:
            x = Dense(dim, activation='relu')(x)
            x = BatchNormalization()(x)
            x = Dropout(0.2)(x)
        
        # Output: match score (0-1, will be scaled to 0-100)
        outputs = Dense(1, activation='sigmoid', name='match_score')(x)
        
        model = Model(inputs=inputs, outputs=outputs)
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae', 'mse']
        )
        
        return model
    
    def train(self, X_train: np.ndarray, y_train: np.ndarray,
              X_val: np.ndarray = None, y_val: np.ndarray = None,
              epochs=100, batch_size=32, model_dir='models/matching_engine'):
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
            'input_features': [
                'skill_overlap',
                'years_match',
                'assessment_score',
                'recency',
                'emotion_score'
            ],
            'hidden_dims': self.hidden_dims,
            'output': 'match_score (0-1, scale to 0-100)'
        }
        
        with open(os.path.join(model_dir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Model saved to {model_dir}")
        return history
    
    def load_model(self, model_dir='models/matching_engine'):
        """Load trained model."""
        self.model = tf.keras.models.load_model(os.path.join(model_dir, 'saved_model'))
        
        with open(os.path.join(model_dir, 'metadata.json'), 'r') as f:
            metadata = json.load(f)
            self.input_dim = metadata['input_dim']
            self.hidden_dims = metadata['hidden_dims']


def generate_sample_data(num_samples=1000):
    """Generate sample training data."""
    X = np.zeros((num_samples, 5))
    y = np.zeros((num_samples, 1))
    
    for i in range(num_samples):
        # Generate random feature values
        skill_overlap = np.random.beta(2, 2)  # Skewed towards middle
        years_match = np.random.beta(2, 2)
        assessment_score = np.random.beta(3, 2)  # Slightly positive
        recency = np.random.beta(2, 1)  # More recent applications
        emotion_score = np.random.beta(3, 2)
        
        X[i] = [skill_overlap, years_match, assessment_score, recency, emotion_score]
        
        # Calculate match score (weighted combination)
        # Higher weights for skill_overlap and assessment_score
        match_score = (
            0.4 * skill_overlap +
            0.2 * years_match +
            0.2 * assessment_score +
            0.1 * recency +
            0.1 * emotion_score
        )
        
        # Add some noise
        match_score += np.random.normal(0, 0.05)
        match_score = np.clip(match_score, 0, 1)
        
        y[i] = match_score
    
    return X, y


if __name__ == '__main__':
    print("=" * 60)
    print("Training Matching Engine Model")
    print("=" * 60)
    
    # Generate sample data
    print("\n1. Generating sample training data...")
    print("   Features: skill_overlap, years_match, assessment_score, recency, emotion_score")
    
    X, y = generate_sample_data(num_samples=2000)
    
    # Split data
    split_idx = int(len(X) * 0.8)
    X_train = X[:split_idx]
    y_train = y[:split_idx]
    X_val = X[split_idx:]
    y_val = y[split_idx:]
    
    print(f"Training samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    print(f"Feature dimension: 5")
    print(f"Output: match_score (0-1, scale to 0-100)")
    
    # Initialize trainer
    trainer = MatchingEngineTrainer(
        input_dim=5,
        hidden_dims=[64, 32, 16]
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
    print(f"Model saved to: models/matching_engine/")
    print("\nThe model outputs a score between 0-1, which should be scaled to 0-100 for display.")

