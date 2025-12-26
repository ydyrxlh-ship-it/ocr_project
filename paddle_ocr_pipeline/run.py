# paddle_ocr_pipeline/run.py
import sys
import os
import time
from pathlib import Path

# 确保导入路径正确
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from paddle_ocr_pipeline.src.utils.service_manager import ServiceManager
from paddle_ocr_pipeline.src.controllers.complete_processor import CompletePDFProcessor

def main():
    # --- 第一阶段：环境自检与修复 ---
    sm = ServiceManager()
    if not sm.ensure_services():
        confirm = input("❗ 部分服务未能启动，可能导致处理失败。是否强制继续？(y/n): ")
        if confirm.lower() != 'y':
            return

    # --- 第二阶段：参数配置 ---
    OCR_URL = "http://127.0.0.1:10800/layout-parsing"
    LLM_URL = "http://172.19.160.1:11434"
    DEFAULT_MODEL = "qwen2.5:7b-instruct-q4_K_M"
    
    # 路径配置（修改为你自己的路径）
    input_dir = Path("/mnt/d/1-文件/知识库文件") # 待处理的PDF文件夹
    output_root = Path("/mnt/d/1-文件/知识库文件/output_results")
    
    input_dir.mkdir(parents=True, exist_ok=True)
    output_root.mkdir(parents=True, exist_ok=True)

    # --- 第三阶段：执行批量处理 ---
    processor = CompletePDFProcessor(OCR_URL, LLM_URL)
    
    # 获取目录下所有 PDF
    pdf_files = list(input_dir.glob("*.pdf"))
    if not pdf_files:
        print(f"ℹ️  在 {input_dir} 中没发现PDF文件，请放入文件后重试。")
        return

    print(f"📚 发现 {len(pdf_files)} 个待处理文档。")

    for i, pdf_path in enumerate(pdf_files):
        print(f"\n[{i+1}/{len(pdf_files)}] 🚀 准备处理: {pdf_path.name}")
        
        # 实现断点续传的逻辑判定
        # 如果最终输出的 .md 已经存在，我们询问是否跳过
        final_md = output_root / pdf_path.stem / f"{pdf_path.stem}.md"
        if final_md.exists():
            print(f"⏭️  检测到该文档已完成：{final_md.name}")
            # 如果你想强制重新处理，可以注释掉下面这两行
            print("   已自动跳过。如需重新处理，请删除输出文件夹。")
            continue

        try:
            # 执行处理
            result = processor.process_pdf_complete(
                pdf_path=pdf_path,
                output_root=output_root,
                llm_model=DEFAULT_MODEL
            )
            print(f"✅ 处理成功: {pdf_path.name}")
        except Exception as e:
            print(f"❌ 处理出错 {pdf_path.name}: {e}")
            import traceback
            traceback.print_exc()
            print("⏳ 3秒后尝试处理下一个文件...")
            time.sleep(3)

    print("\n🏁 所有任务执行完毕！")

if __name__ == "__main__":
    main()