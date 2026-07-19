"""Классификатор медицинских сущностей на основе словарей"""

import os
from typing import Dict, Set, List


class EntityClassifier:
    """Классификатор медицинских сущностей на основе словарей"""

    def __init__(self):
        self.dictionaries = self._load_dictionaries()

    def _load_dictionaries(self) -> Dict[str, Set[str]]:
        dicts = {
            'diagnosis': set(),
            'symptom': set(),
            'medication': set(),
            'allergy': set()
        }

        base_terms = {
            'diagnosis': {
                'сахарный диабет', 'гипертония', 'ишемическая болезнь сердца',
                'хроническая сердечная недостаточность', 'артериальная гипертензия',
                'сахарный диабет 1 типа', 'сахарный диабет 2 типа', 'гипогликемия',
                'гипергликемия', 'диабетическая нейропатия', 'инфаркт миокарда',
                'инсульт', 'аритмия', 'тахикардия', 'брадикардия', 'гипертонический криз',
                'острая сердечная недостаточность', 'атеросклероз', 'тромбоз'
            },
            'medication': {
                'инсулин', 'глюкофаж', 'метформин', 'лизиноприл', 'бисопролол',
                'аспирин', 'кардиомагнил', 'аторвастатин', 'розувастатин',
                'фуросемид', 'верошпирон', 'эналаприл', 'амлодипин', 'нифедипин',
                'гепарин', 'варфарин', 'диабетон', 'глибенкламид', 'репаглинид'
            },
            'symptom': {
                'головокружение', 'одышка', 'боль', 'тошнота', 'рвота',
                'повышенное давление', 'пониженное давление', 'учащенное сердцебиение',
                'замедленное сердцебиение', 'хрипы', 'кашель', 'отек', 'слабость',
                'утомляемость', 'чувство нехватки воздуха', 'сердцебиение'
            },
            'allergy': {
                'аллергия на пенициллин', 'аллергия на аспирин', 'аллергия на йод',
                'аллергия на пыльцу', 'пищевая аллергия', 'аллергия на латекс',
                'аллергия на сульфаниламиды', 'аллергическая реакция'
            }
        }

        for fact_type, terms in base_terms.items():
            dicts[fact_type].update(terms)

        base_dir = os.path.dirname(__file__)
        dict_dir = os.path.join(base_dir, 'dictionaries')

        for fact_type in dicts.keys():
            file_path = os.path.join(dict_dir, f'{fact_type}.txt')
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        term = line.strip().lower()
                        if term:
                            dicts[fact_type].add(term)

        return dicts

    def is_in_dict(self, term: str, fact_type: str) -> bool:
        if fact_type not in self.dictionaries:
            return False
        return term.lower() in self.dictionaries[fact_type]

    def find_in_dicts(self, term: str) -> List[str]:
        results = []
        for fact_type, dict_set in self.dictionaries.items():
            if term.lower() in dict_set:
                results.append(fact_type)
        return results