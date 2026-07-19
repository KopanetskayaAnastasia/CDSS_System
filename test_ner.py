
"""Тест извлечения фактов в Docker окружении"""
import sys
import os
import uuid
from datetime import datetime

# Добавляем путь к проекту
sys.path.append('/app')

from src.database import SessionLocal
from src.extractor.medical_extractor import get_extractor
from src.models import Dialogue, Message, Patient, Doctor, Role, MedicalFact
from src.auth import auth_handler


def init_test_data(db):
    """Инициализация тестовых данных"""

    # Проверяем роли
    role = db.query(Role).filter(Role.role_name == "Doctor").first()
    if not role:
        role = Role(role_name="Doctor", description="Врач")
        db.add(role)
        db.commit()
        db.refresh(role)

    # Создаем тестового врача, если нет
    doctor = db.query(Doctor).filter(Doctor.login == "test_doctor").first()
    if not doctor:
        doctor = Doctor(
            login="test_doctor",
            password_hash=auth_handler.hash_password("test123"),
            full_name="Test Doctor",
            specialty="Tester",
            role_id=role.id,
            is_active=True
        )
        db.add(doctor)
        db.commit()
        db.refresh(doctor)
        print(f"✅ Создан тестовый врач ID: {doctor.id}")
    else:
        print(f"✅ Найден тестовый врач ID: {doctor.id}")

    return doctor


def test_extraction():
    """Тест извлечения фактов"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ ИЗВЛЕЧЕНИЯ ФАКТОВ В DOCKER")
    print("=" * 60)

    db = SessionLocal()

    try:
        # Инициализация
        doctor = init_test_data(db)

        # Проверяем, есть ли уже тестовый пациент
        patient = db.query(Patient).filter(Patient.snils == "12345678901").first()
        if not patient:
            patient = Patient(
                full_name="Тестовый пациент для фактов",
                snils="12345678901"
            )
            db.add(patient)
            db.commit()
            db.refresh(patient)
            print(f"✅ Создан пациент ID: {patient.id}")
        else:
            print(f"✅ Найден пациент ID: {patient.id}")

        # Создаем тестовый диалог с валидным UUID
        session_uuid = uuid.uuid4()  # ← ИСПРАВЛЕНО: используем uuid.uuid4()
        dialogue = Dialogue(
            session_uuid=session_uuid,
            doctor_id=doctor.id,
            patient_id=patient.id,
            role_id=doctor.role_id,
            status="active"
        )
        db.add(dialogue)
        db.commit()
        db.refresh(dialogue)
        print(f"✅ Создан диалог ID: {dialogue.id}, UUID: {session_uuid}")

        # Текст с множеством фактов для извлечения
        text = """
        Сахарный диабет 2 типа у детей характеризуется полиурией, полидипсией,
        повышенной утомляемостью. У пациентов часто наблюдается ожирение и
        инсулинорезистентность. Для лечения применяется метформин.
        При развитии кетоза отмечается запах ацетона изо рта, сухость кожных покровов.
        Девочки с СД2 часто имеют гирсутизм и нарушение менструального цикла.
        Осложнения: диабетическая нефропатия, ретинопатия, нейропатия.
        """

        # Добавляем сообщение
        message = Message(
            dialogue_id=dialogue.id,
            doctor_id=doctor.id,
            patient_id=patient.id,
            role_id=doctor.role_id,
            sender="assistant",
            message_text=text,
            timestamp=datetime.now()
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        print(f"✅ Создано сообщение ID: {message.id}")
        print(f"   Текст: {text[:100]}...")

        # Проверяем словари
        print("\n📚 Проверка словарей:")
        extractor = get_extractor()
        for fact_type, terms in extractor.entity_classifier.dictionaries.items():
            print(f"   {fact_type}: {len(terms)} терминов")
            if len(terms) > 0:
                sample = list(terms)[:3]
                print(f"      Примеры: {sample}")

        # Извлекаем факты
        print("\n🔍 Извлечение фактов...")
        facts = extractor.extract_facts_from_dialogue(dialogue.id, db)

        print(f"\n📊 Извлечено {len(facts)} фактов:")
        if facts:
            print("-" * 40)
            for i, f in enumerate(facts, 1):
                emoji = {
                    'diagnosis': '🩺',
                    'symptom': '🤒',
                    'medication': '💊',
                    'allergy': '⚠️'
                }.get(f['fact_type'], '📌')
                print(f"{i}. {emoji} {f['fact_type'].capitalize()}: {f['fact_value']}")
                print(f"   Уверенность: {f['confidence']}")
                if f.get('icd10_code'):
                    print(f"   МКБ-10: {f['icd10_code']}")
                print("-" * 40)

            # Проверяем, что факты сохранились в БД
            print("\n🔍 Проверка фактов в БД:")
            saved_facts = db.query(MedicalFact).filter(
                MedicalFact.patient_id == patient.id,
                MedicalFact.is_active == True
            ).all()
            print(f"   Найдено в БД: {len(saved_facts)} фактов")
            for f in saved_facts:
                print(f"   - {f.fact_type}: {f.fact_value} (conf: {f.confidence})")
        else:
            print("❌ Факты не найдены!")

            # Диагностика
            print("\n🔧 Диагностика:")
            print("   Проверка извлечения сущностей из текста...")
            entities = extractor.extract_entities(text)
            print(f"   Найдено сущностей spaCy: {len(entities)}")
            for e in entities[:5]:
                print(f"      - '{e['text']}' ({e['label']})")

            print("\n   Проверка классификации...")
            text_lower = text.lower()
            test_terms = ['сахарный диабет', 'метформин', 'полиурия', 'ожирение', 'инсулинорезистентность']
            for term in test_terms:
                classified = extractor._classify_entity(term, text_lower)
                in_dict = extractor.entity_classifier.is_in_dict(term, 'diagnosis') or \
                          extractor.entity_classifier.is_in_dict(term, 'symptom') or \
                          extractor.entity_classifier.is_in_dict(term, 'medication')
                print(
                    f"      '{term}' -> {classified if classified else '❌ НЕ КЛАССИФИЦИРОВАН'} (в словаре: {in_dict})")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("🏁 ТЕСТ ЗАВЕРШЕН")
    print("=" * 60)


if __name__ == "__main__":
    test_extraction()