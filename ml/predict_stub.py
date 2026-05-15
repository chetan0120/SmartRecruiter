"""
Example inference script for ML models.
This demonstrates how to use the ML models for predictions.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.resume_parser_stub import ResumeParserModel
from ml.emotion_analyzer_stub import EmotionAnalyzerModel
from ml.matching_engine_stub import MatchingEngineModel


def example_resume_parsing():
    """Example: Parse a resume."""
    print("=" * 50)
    print("Resume Parser Example")
    print("=" * 50)
    
    parser = ResumeParserModel()
    sample_text = """
    Jane Smith
    Software Engineer
    
    Skills: Python, JavaScript, React, Node.js, MongoDB, AWS
    
    Experience:
    2021-Present: Senior Software Engineer at TechCorp
    - Led development of microservices architecture
    - Improved system performance by 40%
    
    2019-2021: Software Engineer at StartupXYZ
    - Developed RESTful APIs using Django
    - Implemented CI/CD pipelines
    
    Education:
    2015-2019: BS Computer Science, State University
    """
    
    result = parser.predict(sample_text)
    print("\nParsed Resume Data:")
    print(f"Skills: {result.get('skills', [])}")
    print(f"Experience entries: {len(result.get('experience', []))}")
    print(f"Education entries: {len(result.get('education', []))}")


def example_emotion_analysis():
    """Example: Analyze emotion."""
    print("\n" + "=" * 50)
    print("Emotion Analyzer Example")
    print("=" * 50)
    
    analyzer = EmotionAnalyzerModel()
    
    # In production, this would receive actual video frames and audio
    # For stub, we simulate with None
    result = analyzer.predict()
    
    print("\nEmotion Metrics (normalized 0-1):")
    print(f"Confidence: {result['confidence']:.2f}")
    print(f"Engagement: {result['engagement']:.2f}")
    print(f"Positivity: {result['positivity']:.2f}")
    
    print("\nNote: In production, raw video/audio would be deleted immediately after feature extraction.")


def example_matching():
    """Example: Match candidate to JD."""
    print("\n" + "=" * 50)
    print("Matching Engine Example")
    print("=" * 50)
    
    engine = MatchingEngineModel()
    
    candidate = {
        'skills': ['Python', 'Django', 'React', 'MongoDB', 'AWS'],
        'assessments': ['assess1', 'assess2']
    }
    
    jd = {
        'required_skills': [
            {'skill': 'Python', 'weight': 1.0},
            {'skill': 'Django', 'weight': 0.9},
            {'skill': 'React', 'weight': 0.8},
            {'skill': 'PostgreSQL', 'weight': 0.7}
        ]
    }
    
    # Create feature vector
    feature_vector = engine.create_feature_vector(
        candidate,
        jd,
        assessment_scores=[0.85, 0.90],
        emotion_scores=[
            {'confidence': 0.80, 'engagement': 0.75, 'positivity': 0.78}
        ]
    )
    
    # Predict match
    match_score, reasons = engine.predict(feature_vector)
    
    print(f"\nMatch Score: {match_score}%")
    print("\nTop Reasons:")
    for i, reason in enumerate(reasons, 1):
        print(f"{i}. {reason}")


if __name__ == '__main__':
    example_resume_parsing()
    example_emotion_analysis()
    example_matching()
    
    print("\n" + "=" * 50)
    print("All examples completed!")
    print("=" * 50)

