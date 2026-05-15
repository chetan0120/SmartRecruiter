"""
ML Services for match scoring and emotion analysis.
"""
from typing import Dict, List, Tuple, Any
import os
from django.conf import settings


def score_match(candidate: Dict, jd: Dict) -> Tuple[float, List[str]]:
    """
    Score candidate-JD match using ML model.
    
    Returns:
        - match_score: float (0-100)
        - reasons: List of top 3 explainable reasons
    """
    # In production, this would:
    # 1. Load matching model from MATCHING_MODEL_PATH
    # 2. Create feature vector: skill_overlap, years_match, assessment_score, recency, emotion_score
    # 3. Run inference
    # 4. Return score and explainability
    
    # Stub implementation with rule-based scoring
    candidate_skills = set(candidate.get('skills', []))
    jd_skills = {s['skill'] for s in jd.get('required_skills', [])}
    
    if not jd_skills:
        return 0.0, ['No required skills specified']
    
    # Skill overlap
    skill_overlap = len(candidate_skills & jd_skills) / len(jd_skills)
    
    # Assessment scores (if available)
    assessment_scores = []
    for assessment_id in candidate.get('assessments', []):
        # Would fetch actual assessment scores
        assessment_scores.append(0.75)  # Stub
    
    avg_assessment_score = sum(assessment_scores) / len(assessment_scores) if assessment_scores else 0.5
    
    # Emotion scores (if available and not opted out)
    emotion_scores = []
    for assessment_id in candidate.get('assessments', []):
        # Would fetch emotion summaries
        # Check opt_out_ranking flag
        pass
    
    # Calculate match score
    match_score = (skill_overlap * 0.6 + avg_assessment_score * 0.4) * 100
    
    # Generate explainability reasons
    reasons = []
    if skill_overlap > 0.8:
        reasons.append(f"Strong skill match: {len(candidate_skills & jd_skills)}/{len(jd_skills)} required skills")
    elif skill_overlap > 0.5:
        reasons.append(f"Moderate skill match: {len(candidate_skills & jd_skills)}/{len(jd_skills)} required skills")
    else:
        reasons.append(f"Limited skill match: {len(candidate_skills & jd_skills)}/{len(jd_skills)} required skills")
    
    if avg_assessment_score > 0.7:
        reasons.append("Strong assessment performance")
    
    if len(reasons) < 3:
        reasons.append("Based on resume and assessment data")
    
    return round(match_score, 2), reasons[:3]


def score_emotion(emotion_data: Dict) -> Dict[str, float]:
    """
    Score emotion from input data.
    
    NOTE: This function should:
    1. Extract features from raw media (if server-side processing)
    2. DELETE raw media immediately after feature extraction
    3. Return only numeric metrics
    
    For privacy-first design, prefer client-side processing.
    """
    # In production, this would:
    # 1. Load emotion model from EMOTION_MODEL_PATH
    # 2. Process frames/audio to extract features
    # 3. DELETE raw media immediately (critical for privacy)
    # 4. Run inference on features
    # 5. Return calibrated metrics
    
    # Stub implementation
    # If emotion_data contains raw media, extract features and delete immediately
    if 'frames' in emotion_data or 'audio' in emotion_data:
        # Extract features
        features = extract_emotion_features(emotion_data)
        # DELETE raw media immediately
        emotion_data.pop('frames', None)
        emotion_data.pop('audio', None)
        # Process features
        return process_emotion_features(features)
    
    # If already processed features, use directly
    return {
        'confidence': emotion_data.get('confidence', 0.7),
        'engagement': emotion_data.get('engagement', 0.65),
        'positivity': emotion_data.get('positivity', 0.68)
    }


def extract_emotion_features(emotion_data: Dict) -> Dict:
    """Extract features from raw media (stub)."""
    # In production, this would:
    # - Extract facial landmarks, audio features, etc.
    # - Return feature vector
    return {}


def process_emotion_features(features: Dict) -> Dict[str, float]:
    """Process emotion features and return metrics (stub)."""
    # In production, this would run TF model inference
    return {
        'confidence': 0.75,
        'engagement': 0.70,
        'positivity': 0.72
    }

