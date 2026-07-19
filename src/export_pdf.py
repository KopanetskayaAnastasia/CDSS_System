# src/export_pdf.py
"""
Экспорт диалога в PDF с поддержкой кириллицы
"""
import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY, TA_CENTER
from reportlab.lib.colors import HexColor, black, blue, darkgreen, grey
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from sqlalchemy.orm import Session
from io import BytesIO
from datetime import datetime
from .models import Dialogue, Message, Citation, Doctor, Patient


# Регистрируем шрифты с поддержкой кириллицы
def register_russian_fonts():
    """Регистрация шрифтов для поддержки кириллицы"""
    try:
        # Пути к шрифтам в системе
        font_paths = [
            # Linux (Ubuntu/Debian)
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
            '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf',
            # Windows
            'C:/Windows/Fonts/arial.ttf',
            'C:/Windows/Fonts/times.ttf',
            # macOS
            '/Library/Fonts/Arial.ttf',
            '/System/Library/Fonts/Helvetica.ttf',
        ]

        font_found = False
        for font_path in font_paths:
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('RussianFont', font_path))
                font_found = True
                print(f"✅ Шрифт загружен: {font_path}")
                break

        if not font_found:
            # Если системных шрифтов нет, используем встроенный
            print("⚠️ Системные шрифты не найдены, использую стандартный")
            # Регистрируем стандартный шрифт (может не работать с кириллицей)
            pdfmetrics.registerFont(TTFont('RussianFont', 'Helvetica'))

    except Exception as e:
        print(f"❌ Ошибка загрузки шрифта: {e}")
        # Используем Helvetica как запасной вариант
        pdfmetrics.registerFont(TTFont('RussianFont', 'Helvetica'))


# Регистрируем шрифты при импорте
register_russian_fonts()


def export_dialogue_to_pdf(db: Session, dialogue_id: int) -> bytes:
    """Экспорт диалога в PDF с поддержкой кириллицы"""

    # Получаем диалог
    dialogue = db.query(Dialogue).filter(Dialogue.id == dialogue_id).first()
    if not dialogue:
        raise ValueError(f"Диалог {dialogue_id} не найден")

    # Получаем врача и пациента
    doctor = db.query(Doctor).filter(Doctor.id == dialogue.doctor_id).first()
    patient = None
    if dialogue.patient_id:
        patient = db.query(Patient).filter(Patient.id == dialogue.patient_id).first()

    # Получаем сообщения
    messages = db.query(Message).filter(
        Message.dialogue_id == dialogue_id
    ).order_by(Message.timestamp).all()

    if not messages:
        raise ValueError(f"Нет сообщений в диалоге {dialogue_id}")

    # Создаем PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )

    # Стили с поддержкой кириллицы
    styles = getSampleStyleSheet()

    # Базовый стиль с русским шрифтом
    base_style = ParagraphStyle(
        'BaseStyle',
        parent=styles['Normal'],
        fontName='RussianFont',
        fontSize=10,
        encoding='utf-8'
    )

    title_style = ParagraphStyle(
        'TitleStyle',
        parent=base_style,
        fontSize=20,
        alignment=TA_CENTER,
        spaceAfter=20,
        textColor=HexColor('#1a73e8'),
        fontName='RussianFont'
    )

    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=base_style,
        fontSize=12,
        alignment=TA_LEFT,
        spaceAfter=6,
        textColor=black,
        fontName='RussianFont'
    )

    user_style = ParagraphStyle(
        'UserStyle',
        parent=base_style,
        fontSize=11,
        textColor=HexColor('#1a73e8'),
        leftIndent=20,
        spaceAfter=6,
        spaceBefore=6,
        fontName='RussianFont'
    )

    assistant_style = ParagraphStyle(
        'AssistantStyle',
        parent=base_style,
        fontSize=11,
        textColor=HexColor('#0d652d'),
        leftIndent=20,
        spaceAfter=6,
        spaceBefore=6,
        fontName='RussianFont'
    )

    message_style = ParagraphStyle(
        'MessageStyle',
        parent=base_style,
        fontSize=10,
        leftIndent=40,
        spaceAfter=10,
        alignment=TA_JUSTIFY,
        fontName='RussianFont'
    )

    citation_style = ParagraphStyle(
        'CitationStyle',
        parent=base_style,
        fontSize=9,
        textColor=HexColor('#666666'),
        leftIndent=40,
        spaceAfter=4,
        fontName='RussianFont'
    )

    timestamp_style = ParagraphStyle(
        'TimestampStyle',
        parent=base_style,
        fontSize=8,
        textColor=HexColor('#999999'),
        leftIndent=40,
        spaceAfter=2,
        fontName='RussianFont'
    )

    # Сборка документа
    story = []

    # Заголовок
    story.append(Paragraph(f"Диалог #{dialogue_id}", title_style))
    story.append(Spacer(1, 12))

    # Информация о диалоге
    if doctor:
        story.append(Paragraph(f"👨‍⚕️ Врач: {doctor.full_name}", header_style))
    if patient:
        story.append(Paragraph(f"🩺 Пациент: {patient.full_name}", header_style))
    story.append(Paragraph(f"📅 Дата: {dialogue.started_at.strftime('%Y-%m-%d %H:%M')}", header_style))
    story.append(Paragraph(f"📊 Статус: {dialogue.status}", header_style))
    story.append(Spacer(1, 24))

    # Сообщения
    for i, msg in enumerate(messages, 1):
        # Время сообщения
        timestamp = msg.timestamp.strftime('%H:%M:%S') if msg.timestamp else ''
        story.append(Paragraph(f"<font size=8 color=#999999>{timestamp}</font>", timestamp_style))

        # Заголовок сообщения
        if msg.sender == "user":
            story.append(Paragraph(f"👤 <b>Врач:</b>", user_style))
        else:
            story.append(Paragraph(f"🤖 <b>Ассистент:</b>", assistant_style))

        # Текст сообщения
        # Экранируем специальные символы для HTML
        text = msg.message_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        # Разбиваем на параграфы
        paragraphs = text.split('\n\n')
        for p in paragraphs:
            if p.strip():
                # Заменяем переносы строк на <br/>
                p = p.replace('\n', '<br/>')
                story.append(Paragraph(p, message_style))

        # Цитаты (для сообщений ассистента)
        if msg.sender == "assistant":
            citations = db.query(Citation).filter(
                Citation.message_id == msg.id
            ).order_by(Citation.citation_order).all()

            if citations:
                story.append(Spacer(1, 6))
                story.append(Paragraph("<b>📚 Источники:</b>", citation_style))
                for c in citations:
                    cit_text = f"[{c.citation_order}] {c.source_title or 'Источник'}"
                    if c.page_number:
                        cit_text += f", стр. {c.page_number}"
                    if c.section:
                        cit_text += f", раздел: {c.section}"
                    if c.cosine_similarity:
                        cit_text += f" (сходство: {c.cosine_similarity*100:.1f}%)"
                    story.append(Paragraph(cit_text, citation_style))

        story.append(Spacer(1, 12))

        # Разделитель между сообщениями
        if i < len(messages):
            story.append(Paragraph("<hr color='#EEEEEE'/>", message_style))
            story.append(Spacer(1, 6))

    # Строим PDF
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()