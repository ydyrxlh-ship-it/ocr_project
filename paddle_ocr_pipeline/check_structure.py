# check_structure.py
#!/usr/bin/env python3
"""检查项目结构"""
import sys
from pathlib import Path

def check_project_structure():
    """检查项目结构完整性"""
    print("🔍 检查项目结构...")
    print("=" * 60)
    
    project_root = Path(__file__).parent
    required_dirs = [
        "src",
        "src/controllers",
        "src/processors", 
        "src/utils",
        "tests",
        "output",
        "configs",
        "logs"
    ]
    
    required_files = [
        "src/__init__.py",
        "src/controllers/__init__.py",
        "src/processors/__init__.py",
        "src/utils/__init__.py",
        "tests/__init__.py",
        "configs/paths.yaml",
        "requirements.txt",
        "README.md"
    ]
    
    missing_dirs = []
    missing_files = []
    
    # 检查目录
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if not full_path.exists():
            missing_dirs.append(dir_path)
        else:
            print(f"✅ 目录存在: {dir_path}")
    
    # 检查文件
    for file_path in required_files:
        full_path = project_root / file_path
        if not full_path.exists():
            missing_files.append(file_path)
        else:
            print(f"✅ 文件存在: {file_path}")
    
    if missing_dirs or missing_files:
        print("\n⚠️  发现缺失的项目结构:")
        if missing_dirs:
            print("\n缺失的目录:")
            for d in missing_dirs:
                print(f"  - {d}")
                (project_root / d).mkdir(parents=True, exist_ok=True)
                print(f"    -> 已创建")
        
        if missing_files:
            print("\n缺失的文件:")
            for f in missing_files:
                print(f"  - {f}")
                if f.endswith('__init__.py'):
                    (project_root / f).touch()
                    print(f"    -> 已创建空文件")
                elif f == "configs/paths.yaml":
                    # 创建默认配置文件
                    config_content = """# 服务配置
services:
  ocr_service_url: "http://127.0.0.1:10800/layout-parsing"
  llm_service_url: "http://172.19.160.1:11434"
"""
                    (project_root / f).parent.mkdir(parents=True, exist_ok=True)
                    with open(project_root / f, 'w') as file:
                        file.write(config_content)
                    print(f"    -> 已创建默认配置文件")
                elif f == "requirements.txt":
                    # 创建requirements.txt
                    req_content = """paddleocr
paddlepaddle
pdf2image
pillow
requests
beautifulsoup4
html2text
markdown
pyyaml
tqdm
psutil
"""
                    with open(project_root / f, 'w') as file:
                        file.write(req_content)
                    print(f"    -> 已创建requirements.txt")
    else:
        print("\n✅ 项目结构完整！")
    
    # 检查Python路径
    print("\n🔗 检查Python导入路径...")
    try:
        sys.path.insert(0, str(project_root))
        
        # 测试导入关键模块
        test_imports = [
            "src.controllers.complete_processor",
            "src.processors.ocr_client",
            "src.processors.llm_client",
            "src.utils.logger"
        ]
        
        for module in test_imports:
            try:
                __import__(module)
                print(f"✅ 可以导入: {module}")
            except ImportError as e:
                print(f"❌ 无法导入 {module}: {e}")
                
    except Exception as e:
        print(f"⚠️  导入检查失败: {e}")
    
    print("\n" + "=" * 60)
    print("项目结构检查完成！")

if __name__ == '__main__':
    check_project_structure()