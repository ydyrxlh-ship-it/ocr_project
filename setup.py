# 文件路径: /home/lh/ocr_project/setup.py

from setuptools import setup, find_packages

setup(
    name="ocr_pipeline",
    version="0.1.0",
    description="OCR Pipeline with PaddleOCR and LLM",
    packages=find_packages(include=[
        "src*",
        "paddle_ocr_pipeline*"
    ]),
    python_requires=">=3.8",
)
