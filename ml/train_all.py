"""
Master script to train all ML models.
Run this to train all three models sequentially.
"""
import os
import sys

def train_resume_parser():
    """Train resume parser model."""
    print("\n" + "=" * 60)
    print("TRAINING RESUME PARSER")
    print("=" * 60)
    os.system("python train_resume_parser.py")

def train_emotion_analyzer():
    """Train emotion analyzer model."""
    print("\n" + "=" * 60)
    print("TRAINING EMOTION ANALYZER")
    print("=" * 60)
    os.system("python train_emotion_analyzer.py")

def train_matching_engine():
    """Train matching engine model."""
    print("\n" + "=" * 60)
    print("TRAINING MATCHING ENGINE")
    print("=" * 60)
    os.system("python train_matching_engine.py")

if __name__ == '__main__':
    print("=" * 60)
    print("Training All ML Models")
    print("=" * 60)
    print("\nThis will train:")
    print("1. Resume Parser")
    print("2. Emotion Analyzer")
    print("3. Matching Engine")
    print("\nThis may take a while...")
    
    input("\nPress Enter to continue...")
    
    # Change to ml directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Train all models
    train_resume_parser()
    train_emotion_analyzer()
    train_matching_engine()
    
    print("\n" + "=" * 60)
    print("All models trained successfully!")
    print("=" * 60)
    print("\nModels saved to:")
    print("- models/resume_parser/")
    print("- models/emotion_analyzer/")
    print("- models/matching_engine/")

