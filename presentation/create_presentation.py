#!/usr/bin/env python3
"""Build the Russian project presentation from the documented study."""

from pathlib import Path
import math

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).with_name("string_vibrations.pptx")

W, H = 13.333, 7.5
RED = "8E2637"
BLUE = "286A9C"
PALE_RED = "F6E9EB"
PALE_BLUE = "EAF2F8"
INK = "26323B"
MUTED = "64717B"
WHITE = "FFFFFF"
LIGHT = "F3F5F6"
GOLD = "D7A84A"
FONT = "Arial"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def textbox(slide, x, y, w, h, text, size=18, color=INK, bold=False,
            align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0.06,
            font=FONT):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(0)
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = rgb(color)
    return shape


def rect(slide, x, y, w, h, fill, line=None, rounded=True):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line or fill)
    if rounded:
        shape.adjustments[0] = 0.12
    return shape


def line(slide, x1, y1, x2, y2, color=BLUE, width=2):
    shape = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    return shape


def new_slide(prs, title, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    rect(slide, 0, 0, W, 0.13, RED, rounded=False)
    textbox(slide, 0.62, 0.28, 12.1, 0.58, title, 27, RED, True)
    line(slide, 0.65, 0.94, 12.68, 0.94, "D8DDE1", 0.8)
    textbox(slide, 0.66, 7.14, 10.7, 0.22,
            "Колебания струны • теоретико-литературное исследование",
            9, MUTED)
    textbox(slide, 12.05, 7.1, 0.55, 0.25, f"{number:02d}", 10,
            MUTED, align=PP_ALIGN.RIGHT)
    return slide


def card(slide, x, y, w, h, heading, body, fill=PALE_BLUE,
         heading_color=BLUE, body_size=16):
    rect(slide, x, y, w, h, fill)
    textbox(slide, x + 0.18, y + 0.14, w - 0.36, 0.38, heading,
            17, heading_color, True)
    textbox(slide, x + 0.18, y + 0.58, w - 0.36, h - 0.72,
            body, body_size, INK)


def bullet_list(slide, x, y, w, h, items, size=17, color=INK, gap=8):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"•  {item}"
        p.level = 0
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.color.rgb = rgb(color)
        p.space_after = Pt(gap)
    return shape


def add_picture(slide, filename, x, y, w, h):
    path = ROOT / filename
    if not path.exists():
        raise FileNotFoundError(f"Required project figure not found: {path}")
    with Image.open(path) as image:
        ratio = image.width / image.height
    fitted_w = min(w, h * ratio)
    fitted_h = fitted_w / ratio
    return slide.shapes.add_picture(
        str(path), Inches(x + (w - fitted_w) / 2),
        Inches(y + (h - fitted_h) / 2),
        width=Inches(fitted_w), height=Inches(fitted_h)
    )


def add_table(slide, x, y, widths, rows, row_h, font_size=13):
    for ri, row in enumerate(rows):
        cx = x
        for ci, value in enumerate(row):
            fill = RED if ri == 0 else (PALE_BLUE if ri % 2 else LIGHT)
            rect(slide, cx, y + ri * row_h, widths[ci], row_h - 0.035,
                 fill, rounded=False)
            textbox(slide, cx + 0.07, y + ri * row_h + 0.04,
                    widths[ci] - 0.14, row_h - 0.12, value,
                    font_size if ri else font_size - 0.5,
                    WHITE if ri == 0 else INK, ri == 0,
                    valign=MSO_ANCHOR.MIDDLE, margin=0.02)
            cx += widths[ci]


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = (
        "Колебания струны при возбуждении пальцем и медиатором"
    )
    prs.core_properties.subject = (
        "Теоретико-литературное исследование: расчёт, виртуальная модель и статьи"
    )
    prs.core_properties.author = "Учебный проект"

    # 1. Title slide
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    rect(slide, 0, 0, 0.2, H, RED, rounded=False)
    textbox(slide, 0.9, 0.82, 11.6, 1.5,
            "Колебания струны при возбуждении\nпальцем и медиатором",
            34, RED, True)
    textbox(slide, 0.95, 2.55, 10.5, 0.7,
            "Модель, виртуальная симуляция и результаты публикаций",
            22, BLUE)
    textbox(slide, 0.98, 3.48, 9.7, 0.6,
            "Теоретико-литературное исследование",
            17, MUTED)
    # A schematic string waveform in the template's blue/red palette.
    points = [(1.2 + i * 0.33, 5.2 - 0.48 * math.sin(i * 0.65))
              for i in range(34)]
    for a, b in zip(points, points[1:]):
        line(slide, a[0], a[1], b[0], b[1], BLUE, 2)
    line(slide, 1.05, 5.2, 1.2, 5.2, RED, 3)
    line(slide, 12.55, 5.2, 12.73, 5.2, RED, 3)
    textbox(slide, 0.98, 6.05, 11.6, 0.55,
            "Важно: собственные аудиозаписи не выполнялись; выводы основаны на расчёте и литературе.",
            14, MUTED)
    textbox(slide, 11.1, 7.1, 1.0, 0.22, "01", 10, MUTED,
            align=PP_ALIGN.RIGHT)

    # 2. Question and evidence types
    slide = new_slide(prs, "Исследовательский вопрос и виды результатов", 2)
    textbox(slide, 0.8, 1.15, 11.7, 0.72,
            "Как форма и ширина контакта со струной связаны с относительными амплитудами гармоник?",
            21, INK, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    card(slide, 0.75, 2.18, 3.85, 2.4, "1. Наш расчёт",
         "Идеальная струна; сравнение заданных начальных профилей 1 и 20 мм.",
         PALE_BLUE, BLUE)
    card(slide, 4.75, 2.18, 3.85, 2.4, "2. Модель Carral",
         "Виртуальная гитара и качественное сравнение узкого и широкого щипка.",
         PALE_RED, RED)
    card(slide, 8.75, 2.18, 3.85, 2.4, "3. Статьи",
         "Физические измерения в отдельных установках; факторы и метрики различаются.",
         PALE_BLUE, BLUE)
    rect(slide, 0.85, 5.05, 11.7, 1.15, "FFF5E2")
    textbox(slide, 1.12, 5.24, 11.15, 0.72,
            "Прямого контролируемого измерения «палец против медиатора» при одинаковых условиях в рассмотренных источниках нет.",
            19, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 3. Physical model
    slide = new_slide(prs, "Модель: струна как система собственных мод", 3)
    rect(slide, 0.8, 1.25, 5.65, 1.16, PALE_BLUE)
    textbox(slide, 1.0, 1.48, 5.25, 0.62,
            "μ · ∂²y/∂t² = T · ∂²y/∂x²",
            26, BLUE, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    rect(slide, 6.8, 1.25, 5.65, 1.16, PALE_RED)
    textbox(slide, 7.0, 1.48, 5.25, 0.62,
            "fₙ = n · c / (2L),   c = √(T/μ)",
            23, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    card(slide, 0.8, 2.8, 3.7, 2.65, "Начальная форма",
         "После отпускания струны профиль y₀(x) раскладывается по синусным модам.",
         PALE_BLUE, BLUE, 15)
    card(slide, 4.82, 2.8, 3.7, 2.65, "Коэффициент моды",
         "aₙ = (2/L) ∫₀ᴸ y₀(x) sin(nπx/L) dx",
         PALE_RED, RED, 16)
    card(slide, 8.84, 2.8, 3.7, 2.65, "Интерпретация",
         "Ширина и форма начального смещения меняют относительный вклад гармоник.",
         PALE_BLUE, BLUE, 15)
    textbox(slide, 1.0, 5.9, 11.2, 0.55,
            "Идеализация: без жёсткости струны, затухания, корпуса, микрофона и комнаты.",
            14, MUTED, align=PP_ALIGN.CENTER)

    # 4. Model setup and profiles
    slide = new_slide(prs, "Собственный расчёт: два заданных профиля", 4)
    add_picture(slide, "docs/figures/model-profiles-and-motion.png",
                0.68, 1.25, 7.75, 4.55)
    card(slide, 8.7, 1.3, 3.85, 1.28, "Параметры",
         "L = 0,643 м; f₁ = 329,63 Гц (принято); x₀/L = 0,2.",
         PALE_BLUE, BLUE, 14)
    card(slide, 8.7, 2.78, 3.85, 1.28, "Профили",
         "Треугольный 1 мм и косинусный 20 мм; максимальный прогиб 1 мм.",
         PALE_RED, RED, 14)
    card(slide, 8.7, 4.26, 3.85, 1.28, "Сравнение",
         "Коэффициенты нормированы на первую моду; энергия профилей не равна.",
         PALE_BLUE, BLUE, 14)
    textbox(slide, 0.85, 6.0, 11.7, 0.48,
            "Это численная модель, а не аудиоспектр и не буквальное изображение пальца и медиатора.",
            13, MUTED, align=PP_ALIGN.CENTER)

    # 5. Model results
    slide = new_slide(prs, "Результат расчёта: спектр зависит от профиля", 5)
    add_picture(slide, "docs/figures/model-spectrum-and-frequencies.png",
                0.72, 1.28, 7.4, 3.72)
    rows = [
        ["Мода", "Частота", "Узкий профиль", "Широкий профиль"],
        ["1", "330 Гц", "1,000", "1,000"],
        ["9", "2 967 Гц", "1,000", "0,988"],
        ["19", "6 263 Гц", "1,000", "0,945"],
        ["29", "9 559 Гц", "1,000", "0,876"],
    ]
    add_table(slide, 8.35, 1.38, [0.75, 1.12, 1.35, 1.55], rows, 0.54, 11)
    rect(slide, 0.9, 5.35, 11.5, 0.85, PALE_RED)
    textbox(slide, 1.15, 5.49, 11.0, 0.56,
            "В этом сценарии широкая форма постепенно ослабляет выбранные верхние моды относительно первой.",
            17, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    textbox(slide, 8.45, 4.25, 4.45, 0.56,
            "Таблица: |aₙ/a₁|; уровни — не дБ звукового давления.",
            11, MUTED)

    # 6. Carral virtual model
    slide = new_slide(prs, "Виртуальная модель Carral: качественное совпадение", 6)
    textbox(slide, 0.9, 1.18, 11.6, 0.58,
            "Модель гитары на основе линейной модели Woodhouse • Figure 4",
            18, MUTED, align=PP_ALIGN.CENTER)
    # Schematic contact-width comparison
    rect(slide, 1.05, 2.0, 5.15, 2.6, PALE_BLUE)
    textbox(slide, 1.35, 2.17, 4.55, 0.42, "Узкий контакт: 1 мм", 19, BLUE, True,
            align=PP_ALIGN.CENTER)
    line(slide, 1.65, 3.45, 5.55, 3.45, INK, 2)
    rect(slide, 3.43, 2.85, 0.1, 0.58, RED, rounded=False)
    textbox(slide, 1.55, 3.77, 4.15, 0.48,
            "Модельный профиль «палец»", 14, MUTED, align=PP_ALIGN.CENTER)
    rect(slide, 7.05, 2.0, 5.15, 2.6, PALE_RED)
    textbox(slide, 7.35, 2.17, 4.55, 0.42, "Широкий контакт: 20 мм", 19, RED, True,
            align=PP_ALIGN.CENTER)
    line(slide, 7.65, 3.45, 11.55, 3.45, INK, 2)
    rect(slide, 9.13, 2.85, 0.78, 0.58, BLUE, rounded=False)
    textbox(slide, 7.55, 3.77, 4.15, 0.48,
            "Модельный профиль «палец»", 14, MUTED, align=PP_ALIGN.CENTER)
    rect(slide, 1.05, 5.08, 11.15, 0.92, "FFF5E2")
    textbox(slide, 1.28, 5.23, 10.7, 0.62,
            "Carral сообщает качественно: узкий профиль даёт более выраженные верхние гармоники. Чисел отдельных гармоник в доступном описании нет.",
            16, INK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    textbox(slide, 1.1, 6.33, 11.0, 0.35,
            "Виртуальный результат, не физическое измерение; сравнение ширин профиля не равно тесту «реальный палец vs медиатор».",
            11, MUTED, align=PP_ALIGN.CENTER)

    # 7. Published measurements
    slide = new_slide(prs, "Что измеряли в опубликованных работах", 7)
    rows = [
        ["Источник", "Что меняли / измеряли", "Вывод и границы применения"],
        ["Carral & Paset (2008)",
         "Искусственный механизм; медиаторы 0,46 / 0,96 / 2,00 мм; 25 нот.",
         "Некоторые гармоники различались на ~5–10 дБ. Не сравнение с пальцем."],
        ["Perov et al. (2016)",
         "Открытая струна; FFT; меняли точку щипка; измеряли относительные моды.",
         "Показывает роль точки щипка. Не сравнение типа контакта."],
        ["Atre & Apte (2017)",
         "Записи нот, сыгранных пальцем и медиатором; частотный анализ.",
         "Не приводит сопоставимых относительных амплитуд гармоник для нашего вывода."],
    ]
    add_table(slide, 0.78, 1.35, [2.28, 4.48, 4.8], rows, 1.05, 13)
    rect(slide, 0.95, 5.95, 11.35, 0.65, PALE_BLUE)
    textbox(slide, 1.14, 6.05, 10.95, 0.43,
            "Это результаты отдельных публикаций, а не измерения нашей группы.",
            15, BLUE, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 8. Why not combine values
    slide = new_slide(prs, "Почему результаты нельзя свести к одной ошибке", 8)
    card(slide, 0.82, 1.3, 3.75, 2.2, "Разные воздействия",
         "Ширина профиля • точка щипка • толщина медиатора",
         PALE_BLUE, BLUE, 16)
    card(slide, 4.8, 1.3, 3.75, 2.2, "Разные измерения",
         "Модальные коэффициенты • напряжение сигнала • излучённый звук",
         PALE_RED, RED, 16)
    card(slide, 8.78, 1.3, 3.75, 2.2, "Разные условия",
         "Струна, датчик, установка, окно времени и нормировка",
         PALE_BLUE, BLUE, 16)
    textbox(slide, 1.15, 4.02, 11.0, 0.6,
            "Сопоставление допустимо только качественно, с явным указанием источника и допущений.",
            19, INK, True, align=PP_ALIGN.CENTER)
    rect(slide, 1.05, 4.95, 11.2, 1.15, PALE_RED)
    textbox(slide, 1.32, 5.16, 10.65, 0.72,
            "Не строим общую таблицу численной ошибки: это создало бы ложную точность.",
            20, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 9. Proposed controlled protocol
    slide = new_slide(prs, "Как проверить разницу напрямую: протокол опыта", 9)
    steps = [
        ("1", "Зафиксировать", "Одна струна и строй; натяжение; точка щипка; микрофон и расстояние."),
        ("2", "Повторить", "Сделать несколько попыток пальцем и медиатором в одинаковых условиях."),
        ("3", "Контролировать", "Сохранять максимальное отклонение и по возможности силу/время контакта."),
        ("4", "Ограничение", "Если усилие не контролируется, отметить его как источник разброса."),
    ]
    for i, (n, heading, body) in enumerate(steps):
        y = 1.35 + i * 1.22
        rect(slide, 0.92, y, 0.58, 0.58, RED)
        textbox(slide, 0.92, y + 0.03, 0.58, 0.48, n, 18, WHITE, True,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        textbox(slide, 1.75, y, 2.5, 0.42, heading, 18, BLUE, True)
        textbox(slide, 4.1, y - 0.01, 7.9, 0.72, body, 16, INK)
    rect(slide, 1.0, 6.25, 11.1, 0.48, "FFF5E2")
    textbox(slide, 1.15, 6.28, 10.8, 0.37,
            "Это предложенный план, а не выполненный эксперимент.",
            13, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 10. Signal processing
    slide = new_slide(prs, "Обработка аудио: что потребовалось бы измерить", 10)
    card(slide, 0.85, 1.35, 3.72, 2.05, "1. Запись WAV",
         "Одинаковая частота дискретизации, уровень записи и положение микрофона.",
         PALE_BLUE, BLUE, 15)
    card(slide, 4.8, 1.35, 3.72, 2.05, "2. Спектр",
         "Выбрать одинаковое временное окно, убрать постоянную составляющую, применить FFT.",
         PALE_RED, RED, 15)
    card(slide, 8.75, 1.35, 3.72, 2.05, "3. Повторы",
         "Найти f₀ и гармоники; сравнить амплитуды относительно основной и разброс повторов.",
         PALE_BLUE, BLUE, 15)
    rect(slide, 0.95, 3.88, 11.45, 1.15, LIGHT)
    textbox(slide, 1.2, 4.08, 10.95, 0.72,
            "Исходных WAV в проекте нет: CQTMFCC_features.xlsx содержит только готовые признаки, а archive.zip — таблицу продаж.",
            17, INK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    rect(slide, 1.0, 5.48, 11.3, 0.75, PALE_RED)
    textbox(slide, 1.18, 5.61, 10.95, 0.48,
            "Поэтому реальные спектры, стандартные отклонения и оценка шума в этой работе не заявляются.",
            16, RED, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 11. Conclusions
    slide = new_slide(prs, "Выводы: что подтверждено и что остаётся открытым", 11)
    bullet_list(slide, 0.95, 1.3, 11.25, 3.5, [
        "Расчёт и виртуальная модель качественно подтверждают: ширина и форма возбуждения влияют на спектр.",
        "Публикации показывают влияние места щипка и толщины медиатора в своих экспериментальных условиях.",
        "Рассмотренные источники не дают контролируемого количественного ответа «палец против медиатора».",
    ], size=19, gap=16)
    rect(slide, 1.0, 5.12, 11.2, 1.02, PALE_BLUE)
    textbox(slide, 1.25, 5.28, 10.7, 0.66,
            "Итог: гипотеза о влиянии формы возбуждения поддерживается; величина реального эффекта требует отдельного контролируемого опыта.",
            18, BLUE, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 12. Sources
    slide = new_slide(prs, "Источники", 12)
    left = [
        "[1] Smith, J. O. Physical Audio Signal Processing: The Ideal Plucked String. CCRMA, Stanford.",
        "[2] Mahaffy, J. Vibrating String. Math 531: Partial Differential Equations, SDSU.",
        "[3] Carral, S.; Paset, M. The influence of plectrum thickness on the radiated sound of the guitar. JASA 123(5), 2008. DOI: 10.1121/1.2934020.",
        "[4] Carral, S. Plucking the String: The Excitation Mechanism of the Guitar. JASA 128(4), 2010.",
    ]
    right = [
        "[5] Woodhouse, J. On the synthesis of guitar plucks. Acta Acustica united with Acustica 90, 2004.",
        "[6] Perov, A.; Johnson, W.; Perova-Mello, N. The physics of guitar string vibrations. American Journal of Physics 84(1), 2016. DOI: 10.1119/1.4935088.",
        "[7] Atre, M. P.; Apte, S. Mathematical Analysis of Acoustic Guitar Notes. International Journal of Signal Processing 2, 2017.",
    ]
    bullet_list(slide, 0.8, 1.23, 5.8, 4.65, left, size=12, gap=13)
    bullet_list(slide, 6.8, 1.23, 5.7, 4.65, right, size=12, gap=16)
    line(slide, 6.65, 1.3, 6.65, 5.92, "D8DDE1", 1)
    rect(slide, 1.08, 6.12, 11.15, 0.63, PALE_RED)
    textbox(slide, 1.3, 6.21, 10.7, 0.43,
            "Спасибо за внимание!", 20, RED, True,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    print(f"Created {OUTPUT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build()
