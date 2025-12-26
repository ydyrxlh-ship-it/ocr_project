import fitz  # PyMuPDF
import os
from pathlib import Path

class PDFProcessor:
    def pdf_to_images(self, pdf_path, output_dir):
        """将PDF每一页转换为图片并保存"""
        pdf_document = fitz.open(pdf_path)
        image_paths = []
        
        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # 2倍缩放，更清晰
            img_name = f"page_{page_num + 1:03d}.png"
            img_path = os.path.join(output_dir, img_name)
            pix.save(img_path)
            image_paths.append(img_path)
            
        pdf_document.close()
        return image_paths