"""
Training script for Resume Parser model.
This trains a TensorFlow model to extract skills, experience, and education from resumes.
"""
import tensorflow as tf
import numpy as np
import json
import os
from typing import List, Dict, Tuple
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Embedding, LSTM, Dense, Bidirectional, TimeDistributed
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
import pickle


class ResumeParserTrainer:
    """Trainer for resume parser model."""
    
    def __init__(self, vocab_size=10000, max_length=500, embedding_dim=128, lstm_units=128):
        self.vocab_size = vocab_size
        self.max_length = max_length
        self.embedding_dim = embedding_dim
        self.lstm_units = lstm_units
        self.tokenizer = None
        self.model = None
    
    def prepare_data(self, texts: List[str], labels: List[Dict]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare training data.
        
        Args:
            texts: List of resume texts
            labels: List of dictionaries with keys: skills, experience, education
        """
        # Tokenize texts
        if not self.tokenizer:
            self.tokenizer = Tokenizer(num_words=self.vocab_size, oov_token='<OOV>')
            self.tokenizer.fit_on_texts(texts)
        
        sequences = self.tokenizer.texts_to_sequences(texts)
        X = pad_sequences(sequences, maxlen=self.max_length, padding='post')
        
        # Create labels (multi-label classification for skills)
        # For simplicity, we'll create binary labels for each skill
        all_skills = set()
        for label in labels:
            all_skills.update(label.get('skills', []))
        
        self.skill_vocab = sorted(list(all_skills))
        self.num_skills = len(self.skill_vocab)
        
        y_skills = np.zeros((len(texts), self.num_skills))
        for i, label in enumerate(labels):
            for skill in label.get('skills', []):
                if skill in self.skill_vocab:
                    idx = self.skill_vocab.index(skill)
                    y_skills[i, idx] = 1
        
        return X, y_skills
    
    def build_model(self) -> Model:
        """Build the resume parser model."""
        inputs = Input(shape=(self.max_length,))
        
        # Embedding layer
        embedding = Embedding(self.vocab_size, self.embedding_dim)(inputs)
        
        # Bidirectional LSTM
        lstm = Bidirectional(LSTM(self.lstm_units, return_sequences=False))(embedding)
        
        # Dense layers
        dense1 = Dense(256, activation='relu')(lstm)
        dropout1 = tf.keras.layers.Dropout(0.3)(dense1)
        dense2 = Dense(128, activation='relu')(dropout1)
        dropout2 = tf.keras.layers.Dropout(0.3)(dense2)
        
        # Output layer (multi-label classification for skills)
        outputs = Dense(self.num_skills, activation='sigmoid')(dropout2)
        
        model = Model(inputs=inputs, outputs=outputs)
        model.compile(
            optimizer='adam',
            loss='binary_crossentropy',
            metrics=['accuracy', 'precision', 'recall']
        )
        
        return model
    
    def train(self, X_train: np.ndarray, y_train: np.ndarray, 
              X_val: np.ndarray = None, y_val: np.ndarray = None,
              epochs=50, batch_size=32, model_dir='models/resume_parser'):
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
                patience=10,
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
        
        # Save tokenizer and skill vocabulary
        with open(os.path.join(model_dir, 'tokenizer.pkl'), 'wb') as f:
            pickle.dump(self.tokenizer, f)
        
        with open(os.path.join(model_dir, 'skill_vocab.json'), 'w') as f:
            json.dump(self.skill_vocab, f)
        
        # Save as SavedModel
        self.model.export(os.path.join(model_dir, 'saved_model'))
        
        print(f"Model saved to {model_dir}")
        return history
    
    def load_model(self, model_dir='models/resume_parser'):
        """Load trained model."""
        self.model = tf.keras.models.load_model(os.path.join(model_dir, 'saved_model'))
        
        with open(os.path.join(model_dir, 'tokenizer.pkl'), 'rb') as f:
            self.tokenizer = pickle.load(f)
        
        with open(os.path.join(model_dir, 'skill_vocab.json'), 'r') as f:
            self.skill_vocab = json.load(f)
        
        self.num_skills = len(self.skill_vocab)


def generate_sample_data(num_samples=100):
    """Generate sample training data."""
    texts = []
    labels = []
    
    skills_pool = [
        'Python', 'JavaScript', 'Java', 'React', 'Node.js', 'Django', 'Flask',
        'MongoDB', 'PostgreSQL', 'MySQL', 'AWS', 'Docker', 'Kubernetes',
        'TensorFlow', 'PyTorch', 'Machine Learning', 'Deep Learning',
        'Git', 'CI/CD', 'REST API', 'GraphQL', 'TypeScript', 'Angular',
        'Vue.js', 'Redis', 'Elasticsearch', 'Kafka', 'Spark', 'Hadoop'
    ]
    
    experience_templates = [
        "Senior Software Engineer at TechCorp from 2020 to 2023",
        "Full Stack Developer at StartupXYZ from 2019 to 2021",
        "Backend Developer at BigTech from 2018 to 2020",
        "Machine Learning Engineer at AI Labs from 2021 to 2023"
    ]
    
    education_templates = [
        "BS Computer Science from State University (2015-2019)",
        "MS Software Engineering from Tech University (2019-2021)",
        "BS Information Technology from College XYZ (2014-2018)"
    ]
    
    for i in range(num_samples):
        # Generate random resume text
        num_skills = np.random.randint(3, 8)
        selected_skills = np.random.choice(skills_pool, num_skills, replace=False).tolist()
        
        resume_text = f"""
        John Doe
        Software Engineer
        
        Skills: {', '.join(selected_skills)}
        
        Experience:
        {np.random.choice(experience_templates)}
        
        Education:
        {np.random.choice(education_templates)}
        """
        
        texts.append(resume_text)
        labels.append({
            'skills': selected_skills,
            'experience': [np.random.choice(experience_templates)],
            'education': [np.random.choice(education_templates)]
        })
    
    return texts, labels


if __name__ == '__main__':
    print("=" * 60)
    print("Training Resume Parser Model")
    print("=" * 60)
    
    # Generate or load training data
    print("\n1. Preparing training data...")
    texts, labels = generate_sample_data(num_samples=200)
    
    # Split data
    split_idx = int(len(texts) * 0.8)
    train_texts = texts[:split_idx]
    train_labels = labels[:split_idx]
    val_texts = texts[split_idx:]
    val_labels = labels[split_idx:]
    
    # Initialize trainer
    trainer = ResumeParserTrainer(
        vocab_size=5000,
        max_length=500,
        embedding_dim=128,
        lstm_units=128
    )
    
    # Prepare data
    print("\n2. Tokenizing and preparing data...")
    X_train, y_train = trainer.prepare_data(train_texts, train_labels)
    X_val, y_val = trainer.prepare_data(val_texts, val_labels)
    
    print(f"Training samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    print(f"Number of skills: {trainer.num_skills}")
    
    # Train model
    print("\n3. Training model...")
    history = trainer.train(
        X_train, y_train,
        X_val, y_val,
        epochs=30,
        batch_size=16
    )
    
    print("\n4. Training complete!")
    print(f"Model saved to: models/resume_parser/")
    print("\nYou can now use this model in resume_parser_stub.py")

