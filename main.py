import fitz
from googletrans import Translator
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os
import arabic_reshaper
from bidi.algorithm import get_display

def translate_pdf(input_pdf, output_pdf):
    # 1. تسجيل الخط
    # يجب أن يكون ملف arial.ttf موجوداً في نفس مجلد المشروع،
    # أو قم بتغيير المسار إلى مكانه في جهازك (مثلاً في C:\Windows\Fonts)
    font_path = "arial.ttf" 
    
    # محاولة تسجيل الخط
    try:
        pdfmetrics.registerFont(TTFont('ArabicFont', font_path))
        print(f"Font loaded successfully from {font_path}")
    except:
        print(f"Error: Could not find font file at '{font_path}'. Arabic text may not display correctly.")
        # إذا لم يجد الخط، سيعود للخط الافتراضي (لن يدعم العربية)
        font_name_to_use = "Helvetica" 
    else:
        font_name_to_use = "ArabicFont"

    doc = fitz.open(input_pdf)
    translator = Translator()

    c = canvas.Canvas(output_pdf, pagesize=letter)
    print("ceviri yapiliyor..")
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text_blocks = page.get_text("blocks")
        images = page.get_images(full=True)
        
        page_width = page.rect.width
        page_height = page.rect.height
        c.setPageSize((page_width, page_height))
        
        # معالجة الصور
        for img_index, img in enumerate(images):
            if len(img) > 3:
                xref = img[0]
                img_info = doc.extract_image(xref)
                image_bytes = img_info.get("image")
                if image_bytes:
                    image_filename = f"temp_img_{page_num}_{img_index}.png"
                    with open(image_filename, "wb") as f:
                        f.write(image_bytes)
                    
                    rects = page.get_image_rects(xref)
                    if rects:
                        rect = rects[0]
                        x, y, w, h = rect.x0, rect.y0, rect.width, rect.height
                    else:
                        x, y, w, h = 0, 0, 100, 100  
                    
                    c.drawImage(image_filename, x, page_height - y - h, w, h, preserveAspectRatio=True, anchor='nw')
                    os.remove(image_filename)
        
        # معالجة النصوص
        for block in text_blocks:
            x, y, w, h, text, *_ = block
            try:
                # الترجمة إلى العربية
                translation_result = translator.translate(text, dest='ar')
                translated_text = translation_result.text if translation_result else text
                
                # === معالجة النص العربي ===
                if font_name_to_use == "ArabicFont":
                    # 1. تشكيل الحروف (Reshaping)
                    reshaped_text = arabic_reshaper.reshape(translated_text)
                    # 2. ترتيب الاتجاه (Bidirectional) لعرضها من اليمين لليسار
                    bidi_text = get_display(reshaped_text)
                else:
                    bidi_text = translated_text
                # =========================

            except Exception as e:
                #print(f"Translation error: {e}")
                bidi_text = text
            
            font_size = 7.50
            
            # ضبط حجم الخط ليناسب المساحة
            while c.stringWidth(bidi_text, font_name_to_use, font_size) > w and font_size > 7:
                font_size -= 1
            
            c.setFont(font_name_to_use, font_size)
            
            # تقسيم النص لأسطر
            text_lines = simpleSplit(bidi_text, font_name_to_use, font_size, w)
            
            for i, line in enumerate(text_lines):
                # رسم النص
                c.drawString(x, page_height - y - (i * font_size * 1.2), line)

        c.showPage()
       
    c.save()
    print(f"Translated PDF saved as {output_pdf}")

translate_pdf("Ramanujan.pdf", "Ramanujan_translated.pdf")