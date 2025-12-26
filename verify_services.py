# verify_services.py
import sys
import os
from pathlib import Path

# 解决导入问题：确保能找到 src 目录
current_dir = Path(__file__).resolve().parent
sys.path.append(str(current_dir))

import requests
from paddle_ocr_pipeline.src.processors.ocr_client import OCRServiceClient
from paddle_ocr_pipeline.src.processors.llm_client import OllamaClient

def test_ocr_service():
    print("--- 1. 测试 OCR 服务 (10800) ---")
    url = "http://127.0.0.1:10800/layout-parsing"
    try:
        # 随便找一张本地小图测试，如果没有，就只测端口存活
        response = requests.get("http://127.0.0.1:10800/docs") # 尝试访问文档页
        if response.status_code == 200:
            print("✅ OCR 服务端口响应正常")
        else:
            print(f"❌ OCR 服务返回状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 无法连接 OCR 服务: {e}")

def test_llm_service():
    print("\n--- 2. 测试 Ollama 服务 (11434) ---")
    client = OllamaClient("http://172.19.160.1:11434")
    try:
        # 简单问一个问题
        response = client.correct_with_llm("1+1=?", "formula", "test", "qwen2.5:1.5b-instruct")
        if response:
            print(f"✅ LLM 服务响应正常: {response[:20]}...")
        else:
            print("❌ LLM 返回结果为空")
    except Exception as e:
        print(f"❌ 无法连接 LLM 服务: {e}")

if __name__ == "__main__":
    test_ocr_service()
    test_llm_service()