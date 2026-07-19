"""
Модуль извлечения медицинских фактов из текста (NER)
"""
from .medical_extractor import MedicalFactExtractor, get_extractor
from .entity_classifier import EntityClassifier
from .icd10_mapper import ICD10Mapper

__all__ = ["MedicalFactExtractor", "get_extractor", "EntityClassifier", "ICD10Mapper"]