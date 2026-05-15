"""
Resume parsing module using TensorFlow and rule-based fallback.
"""
import os
import tempfile
from typing import Dict, List, Any
import PyPDF2
from docx import Document
import re


def extract_text_from_pdf(file) -> str:
    """Extract text from PDF file."""
    pdf_reader = PyPDF2.PdfReader(file)
    text = ''
    for page in pdf_reader.pages:
        text += page.extract_text() + '\n'
    return text


def extract_text_from_docx(file) -> str:
    """Extract text from DOCX file."""
    doc = Document(file)
    text = ''
    for paragraph in doc.paragraphs:
        text += paragraph.text + '\n'
    return text


def parse_resume(file) -> Dict[str, Any]:
    """
    Parse resume file and extract structured data.
    
    This function:
    1. Extracts text from PDF/DOCX
    2. Uses TensorFlow model (if available) or rule-based parsing
    3. Returns structured JSON with skills, experience, education
    
    NOTE: Raw resume text is NOT stored - only parsed structured data.
    """
    file_extension = file.name.lower().split('.')[-1]
    
    # Extract text
    if file_extension == 'pdf':
        text = extract_text_from_pdf(file)
    elif file_extension in ['docx', 'doc']:
        text = extract_text_from_docx(file)
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")
    
    # Try TensorFlow model first (stub - would load actual model)
    parsed_data = parse_with_tf_model(text)
    
    # Fallback to rule-based parsing if TF model fails
    if not parsed_data or not parsed_data.get('skills'):
        parsed_data = parse_with_rules(text)
    
    # Ensure required fields
    if 'skills' not in parsed_data:
        parsed_data['skills'] = []
    if 'experience' not in parsed_data:
        parsed_data['experience'] = []
    if 'education' not in parsed_data:
        parsed_data['education'] = []
    
    # CRITICAL: Do not store raw text - only structured data
    # The 'text' variable is discarded after parsing
    
    return parsed_data


def parse_with_tf_model(text: str) -> Dict[str, Any]:
    """
    Parse resume using TensorFlow model.
    
    In production, this would:
    1. Load a SavedModel from RESUME_PARSER_MODEL_PATH
    2. Tokenize and process the text
    3. Extract entities (skills, dates, organizations, etc.)
    4. Return structured data
    """
    # Stub implementation
    # In production, load model:
    # import tensorflow as tf
    # model = tf.saved_model.load(RESUME_PARSER_MODEL_PATH)
    # predictions = model(text)
    
    return {}


def parse_with_rules(text: str) -> Dict[str, Any]:
    """
    Rule-based resume parsing fallback.
    Extracts skills, experience, and education using regex patterns.
    """
    text_lower = text.lower()
    
    # Common skills keywords
    skills_keywords = [
        'python', 'javascript', 'java', 'react', 'node.js', 'django', 'flask',
        'sql', 'mongodb', 'postgresql', 'aws', 'docker', 'kubernetes',
        'machine learning', 'tensorflow', 'pytorch', 'git', 'agile', 'scrum'
    ]
    
    # Extract skills
    skills = []
    for skill in skills_keywords:
        if skill in text_lower:
            skills.append(skill.title())
    
    # Extract experience (look for date patterns and job titles)
    experience = []
    experience_pattern = r'(\d{4})\s*[-–]\s*(\d{4}|present|current)'
    matches = re.finditer(experience_pattern, text, re.IGNORECASE)
    for match in matches:
        # Extract surrounding text as experience entry
        start = max(0, match.start() - 50)
        end = min(len(text), match.end() + 200)
        exp_text = text[start:end]
        experience.append({
            'period': match.group(0),
            'description': exp_text[:150] + '...' if len(exp_text) > 150 else exp_text
        })
    
    # Extract education (look for degree keywords)
    education = []
    degree_keywords = ['bachelor', 'master', 'phd', 'degree', 'university', 'college']
    for keyword in degree_keywords:
        if keyword in text_lower:
            # Extract surrounding text
            idx = text_lower.find(keyword)
            edu_text = text[max(0, idx-30):min(len(text), idx+200)]
            education.append({
                'degree': keyword.title(),
                'description': edu_text[:150] + '...' if len(edu_text) > 150 else edu_text
            })
    
    return {
        'skills': list(set(skills)),  # Remove duplicates
        'experience': experience[:5],  # Limit to 5 most recent
        'education': education[:3]  # Limit to 3 entries
    }

