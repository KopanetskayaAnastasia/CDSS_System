"""Поиск кодов МКБ-10 для диагнозов"""

from typing import Optional, Dict


class ICD10Mapper:
    """Поиск кодов МКБ-10 для диагнозов"""

    def __init__(self):
        self.mappings = self._load_mappings()

    def _load_mappings(self) -> Dict[str, str]:
        return {
            'сахарный диабет 1 типа': 'E10',
            'сахарный диабет 2 типа': 'E11',
            'сахарный диабет': 'E10-E14',
            'гипертония': 'I10',
            'артериальная гипертензия': 'I10',
            'ишемическая болезнь сердца': 'I20-I25',
            'хроническая сердечная недостаточность': 'I50.0',
            'инфаркт миокарда': 'I21',
            'инсульт': 'I63',
            'аритмия': 'I49',
            'тахикардия': 'I47.1',
            'брадикардия': 'I49.5',
            'гипертонический криз': 'I16',
            'атеросклероз': 'I70',
            'тромбоз': 'I82',
        }

    def find_code(self, diagnosis: str) -> Optional[str]:
        diagnosis_lower = diagnosis.lower()
        if diagnosis_lower in self.mappings:
            return self.mappings[diagnosis_lower]
        for key, code in self.mappings.items():
            if key in diagnosis_lower or diagnosis_lower in key:
                return code
        return None

    def add_mapping(self, diagnosis: str, code: str):
        self.mappings[diagnosis.lower()] = code