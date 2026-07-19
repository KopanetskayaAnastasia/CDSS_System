"""
Модуль извлечения медицинских фактов из текста на основе NER
"""

import re
import spacy
from typing import List, Dict, Any, Optional
from datetime import datetime

from .entity_classifier import EntityClassifier
from .icd10_mapper import ICD10Mapper


class MedicalFactExtractor:
    """Модуль извлечения медицинских фактов из текста"""

    FACT_TYPES = ['diagnosis', 'symptom', 'medication', 'allergy']

    CONTEXT_PATTERNS = {
        'diagnosis': ['диагноз', 'выявлен', 'установлен', 'диагностирован', 'заключение', 'осложнения'],
        'symptom': ['жалуется', 'боль', 'симптом', 'отмечает', 'беспокоит', 'характеризуется'],
        'medication': ['назначен', 'принимает', 'лечение', 'препарат', 'доза', 'применяется'],
        'allergy': ['аллергия', 'непереносимость', 'реакция']
    }

    def __init__(self):
        try:
            self.nlp = spacy.load('ru_core_news_sm')
        except OSError:
            import subprocess
            subprocess.run(['python', '-m', 'spacy', 'download', 'ru_core_news_sm'])
            self.nlp = spacy.load('ru_core_news_sm')

        self.entity_classifier = EntityClassifier()
        self.icd10_mapper = ICD10Mapper()
        print(f"✅ MedicalFactExtractor инициализирован")
        print(f"   Словари: {len(self.entity_classifier.dictionaries)} типов")

    def preprocess_text(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Извлечение сущностей с помощью spaCy"""
        doc = self.nlp(self.preprocess_text(text))
        entities = []

        for ent in doc.ents:
            # Проверяем разные типы сущностей
            if ent.label_ in ['MISC', 'ORG', 'LOC', 'PERSON']:
                # Проверяем, не является ли это медицинским термином
                ent_text = ent.text.lower()
                # Проверяем по словарям
                for fact_type in self.FACT_TYPES:
                    if self.entity_classifier.is_in_dict(ent_text, fact_type):
                        entities.append({
                            'text': ent.text,
                            'start': ent.start_char,
                            'end': ent.end_char,
                            'label': ent.label_,
                            'confidence': getattr(ent._, 'score', 0.8)
                        })
                        break

        # Дополнительно ищем термины из словарей в тексте
        text_lower = text.lower()
        for fact_type, terms in self.entity_classifier.dictionaries.items():
            for term in terms:
                if term in text_lower:
                    # Находим позицию термина
                    idx = text_lower.find(term)
                    if idx != -1:
                        # Проверяем, не добавлена ли уже эта сущность
                        already_added = False
                        for e in entities:
                            if e['text'].lower() == term:
                                already_added = True
                                break
                        if not already_added:
                            entities.append({
                                'text': term,  # Сохраняем оригинальное написание из словаря
                                'start': idx,
                                'end': idx + len(term),
                                'label': 'DICT',
                                'confidence': 0.9
                            })

        return entities

    def _extract_by_context(self, text: str) -> List[Dict[str, Any]]:
        """Извлечение сущностей по контекстным паттернам"""
        entities = []
        text_lower = text.lower()

        # Разбиваем текст на предложения
        sentences = re.split(r'[.!?]\s+', text)

        for sentence in sentences:
            sentence_lower = sentence.lower()

            for fact_type, patterns in self.CONTEXT_PATTERNS.items():
                for pattern in patterns:
                    if pattern in sentence_lower:
                        # Ищем слова рядом с паттерном
                        # Находим позицию паттерна
                        pattern_idx = sentence_lower.find(pattern)
                        if pattern_idx != -1:
                            # Берем фрагмент после паттерна
                            start_idx = min(pattern_idx + len(pattern), len(sentence))
                            end_idx = min(start_idx + 60, len(sentence))
                            fragment = sentence[start_idx:end_idx]

                            # Ищем медицинские термины во фрагменте
                            words = re.findall(r'[а-яёa-z\-]{3,}(?:\s+[а-яёa-z\-]{3,}){0,2}', fragment.lower())
                            for word in words[:2]:  # Берем первые 2 слова
                                if len(word) > 3 and word not in ['это', 'как', 'так', 'для', 'при', 'без', 'под']:
                                    # Проверяем, есть ли это слово в словарях
                                    for ft in self.FACT_TYPES:
                                        if self.entity_classifier.is_in_dict(word, ft):
                                            # Находим оригинальное написание в тексте
                                            original_word = self._find_original_word(text, word)
                                            entities.append({
                                                'text': original_word or word,
                                                'label': 'CONTEXT',
                                                'confidence': 0.7,
                                                'context_type': fact_type
                                            })
                                            break

        return entities

    def _find_original_word(self, text: str, word: str) -> Optional[str]:
        """Находит оригинальное написание слова в тексте (с учетом регистра)"""
        # Ищем слово с учетом регистра
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        match = pattern.search(text)
        if match:
            return match.group()
        return None

    def extract_facts_from_text(self, text: str, patient_id: int, message_id: int) -> List[Dict[str, Any]]:
        """Извлечение фактов из текста"""
        facts = []

        # Проверяем, что текст не пустой
        if not text or len(text.strip()) < 10:
            print(f"   ⚠️ Текст слишком короткий: {len(text) if text else 0} символов")
            return []

        print(f"🔍 Извлечение фактов из текста (длина: {len(text)} символов)")

        # Извлекаем сущности с помощью spaCy
        entities = self.extract_entities(text)
        print(f"   Найдено сущностей: {len(entities)}")

        # Извлекаем по контексту
        context_entities = self._extract_by_context(text)
        print(f"   Найдено контекстных сущностей: {len(context_entities)}")

        # Объединяем
        all_entities = entities + context_entities
        print(f"   Всего сущностей: {len(all_entities)}")

        # Классифицируем каждую сущность
        text_lower = text.lower()
        for entity in all_entities:
            entity_text = entity['text'].lower()
            entity_type = self._classify_entity(entity_text, text_lower)

            if entity_type:
                confidence = self._calculate_confidence(entity, text_lower)

                icd10_code = None
                if entity_type == 'diagnosis':
                    icd10_code = self.icd10_mapper.find_code(entity_text)

                facts.append({
                    'patient_id': patient_id,
                    'fact_type': entity_type,
                    'fact_value': entity['text'],  # Сохраняем оригинальное написание
                    'icd10_code': icd10_code,
                    'source_message_id': message_id,
                    'confidence': confidence,
                    'extracted_at': datetime.utcnow().isoformat(),
                    'is_active': True
                })
                print(f"   ✅ Добавлен факт: {entity_type} = '{entity['text']}' (conf: {confidence})")
            else:
                print(f"   ❌ Не классифицировано: '{entity['text']}'")

        # Дедупликация
        unique_facts = self._deduplicate_facts(facts)
        print(f"   После дедупликации: {len(unique_facts)} фактов")

        return unique_facts

    def _classify_entity(self, entity: str, context: str) -> Optional[str]:
        """Классификация сущности по словарям и контексту"""
        entity_lower = entity.lower()

        # 1. Проверка по словарям
        for fact_type in self.FACT_TYPES:
            if self.entity_classifier.is_in_dict(entity_lower, fact_type):
                return fact_type

        # 2. Проверка по контексту (только если слово длинное)
        if len(entity) > 3:
            for fact_type, patterns in self.CONTEXT_PATTERNS.items():
                for pattern in patterns:
                    if pattern in context:
                        # Проверяем, не является ли слово стоп-словом
                        stop_words = {'это', 'как', 'так', 'для', 'при', 'без', 'под', 'над', 'от', 'до'}
                        if entity_lower not in stop_words:
                            return fact_type

        return None

    def _calculate_confidence(self, entity: Dict[str, Any], context: str) -> float:
        """Расчет уверенности для факта"""
        confidence = entity.get('confidence', 0.5)

        # Повышаем уверенность, если термин найден в словаре
        entity_text = entity['text'].lower()
        for fact_type in self.FACT_TYPES:
            if self.entity_classifier.is_in_dict(entity_text, fact_type):
                confidence = min(0.95, confidence + 0.3)
                break

        # Повышаем уверенность, если есть контекстный паттерн
        for fact_type, patterns in self.CONTEXT_PATTERNS.items():
            for pattern in patterns:
                if pattern in context:
                    confidence = min(0.95, confidence + 0.1)
                    break

        return round(confidence, 2)

    def _deduplicate_facts(self, facts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Дедупликация фактов с нормализацией"""
        seen = {}
        unique_facts = []

        for fact in facts:
            # Нормализуем значение для сравнения
            normalized_value = fact['fact_value'].lower().strip()
            normalized_value = ' '.join(normalized_value.split())  # Удаляем лишние пробелы

            key = (fact['fact_type'], normalized_value)

            if key not in seen:
                seen[key] = True
                # Сохраняем оригинальное значение (первое попавшееся)
                unique_facts.append(fact)
            else:
                print(f"   ⚠️ Дубликат удален: {fact['fact_type']} = '{fact['fact_value']}'")

        return unique_facts

    def extract_facts_from_dialogue(self, dialogue_id: int, db_session) -> List[Dict[str, Any]]:
        """Извлечение фактов из всего диалога с проверкой дублей"""
        from src.models import Dialogue, Message, MedicalFact

        dialogue = db_session.query(Dialogue).filter(Dialogue.id == dialogue_id).first()
        if not dialogue:
            print(f"❌ Диалог {dialogue_id} не найден")
            return []

        if not dialogue.patient_id:
            print(f"⚠️ У диалога {dialogue_id} нет пациента")
            return []

        print(f"📋 Извлечение фактов для пациента {dialogue.patient_id} из диалога {dialogue_id}")

        # Получаем существующие факты для пациента
        existing_facts = db_session.query(MedicalFact).filter(
            MedicalFact.patient_id == dialogue.patient_id,
            MedicalFact.is_active == True
        ).all()

        # Создаем множество существующих фактов для быстрой проверки
        existing_set = set()
        for f in existing_facts:
            # Нормализуем для сравнения
            normalized = f.fact_value.lower().strip()
            normalized = ' '.join(normalized.split())
            existing_set.add((f.fact_type, normalized))

        print(f"   Существующих фактов в БД: {len(existing_set)}")

        # Извлекаем из ВСЕХ сообщений
        messages = db_session.query(Message).filter(
            Message.dialogue_id == dialogue_id
        ).all()

        print(f"   Найдено сообщений: {len(messages)}")

        all_facts = []
        for msg in messages:
            if msg.message_text and len(msg.message_text.strip()) > 10:
                print(f"   Обработка сообщения {msg.id} (sender: {msg.sender})")
                facts = self.extract_facts_from_text(
                    text=msg.message_text,
                    patient_id=dialogue.patient_id,
                    message_id=msg.id
                )
                all_facts.extend(facts)

        # Дедуплицируем извлеченные факты
        unique_facts = self._deduplicate_facts(all_facts)
        print(f"   После дедупликации: {len(unique_facts)} фактов")

        # Сохраняем только новые факты
        saved_count = 0
        for fact in unique_facts:
            # Нормализуем значение
            normalized_value = fact['fact_value'].lower().strip()
            normalized_value = ' '.join(normalized_value.split())
            key = (fact['fact_type'], normalized_value)

            # Проверяем, есть ли уже такой факт
            if key not in existing_set:
                fact_db = MedicalFact(
                    patient_id=fact['patient_id'],
                    fact_type=fact['fact_type'],
                    fact_value=fact['fact_value'],  # Сохраняем оригинальное написание
                    icd10_code=fact.get('icd10_code'),
                    source_message_id=fact['source_message_id'],
                    confidence=fact['confidence'],
                    is_active=True
                )
                db_session.add(fact_db)
                saved_count += 1
                # Добавляем в множество, чтобы избежать дублей в рамках одной сессии
                existing_set.add(key)
            else:
                print(f"   ⚠️ Факт уже существует: {fact['fact_type']} = '{fact['fact_value']}'")

        db_session.commit()
        print(f"✅ Сохранено {saved_count} новых фактов в БД")

        return unique_facts


_extractor_instance = None


def get_extractor() -> MedicalFactExtractor:
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = MedicalFactExtractor()
    return _extractor_instance