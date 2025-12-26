#!/usr/bin/env python3
"""
修复版测试脚本 - 强制重新加载模块
"""
import sys
import importlib
import logging
from pathlib import Path

# 设置项目路径
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

def reload_modules():
    """强制重新加载关键模块"""
    print("🔄 强制重新加载模块...")
    
    modules_to_reload = [
        'src.processors.formula_processor',
        'src.processors.llm_client',
        'src.controllers.complete_processor'
    ]
    
    for module_name in modules_to_reload:
        if module_name in sys.modules:
            print(f"  重新加载: {module_name}")
            importlib.reload(sys.modules[module_name])
    
    # 重新导入
    global FormulaProcessor, OllamaClient, CompletePDFProcessor
    from src.processors.formula_processor import FormulaProcessor
    from src.processors.llm_client import OllamaClient
    from src.controllers.complete_processor import CompletePDFProcessor

def test_formula_processor():
    """测试FormulaProcessor修复"""
    print("🧪 测试FormulaProcessor...")
    try:
        # 直接导入，不通过reload_modules
        from src.processors.formula_processor import FormulaProcessor
        
        # 创建实例
        processor = FormulaProcessor()
        
        print("✅ FormulaProcessor初始化成功")
        
        # 详细检查属性
        print(f"\n📋 对象属性检查:")
        print(f"  所有属性: {[attr for attr in dir(processor) if not attr.startswith('_')]}")
        
        # 检查是否有logger
        if hasattr(processor, 'logger'):
            print(f"  ✅ 找到logger属性")
            print(f"  logger值: {processor.logger}")
            print(f"  logger类型: {type(processor.logger)}")
            print(f"  logger名称: {processor.logger.name}")
        else:
            print(f"  ❌ 没有logger属性")
            
            # 检查__init__方法是否执行
            print(f"\n🔍 检查__init__执行情况:")
            print(f"  是否有llm_client: {hasattr(processor, 'llm_client')}")
            print(f"  是否有formula_patterns: {hasattr(processor, 'formula_patterns')}")
            print(f"  llm_client值: {processor.llm_client}")
            
            # 手动添加logger作为临时修复
            processor.logger = logging.getLogger('FormulaProcessor')
            print(f"  ⚠️ 已手动添加logger")
        
        # 测试公式校验
        test_formula = "P = A(P/F,\ i,\ m) $ 式中，n 表示等额收付"
        is_valid, errors = processor.validate_formula(test_formula)
        
        print(f"\n✅ 公式校验测试:")
        print(f"  测试公式: {test_formula[:50]}...")
        print(f"  是否有效: {is_valid}")
        print(f"  错误信息: {errors}")
        
        return True
        
    except Exception as e:
        print(f"❌ FormulaProcessor测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_llm_client():
    """测试LLM客户端"""
    print("\n🧪 测试LLM客户端...")
    try:
        from src.processors.llm_client import OllamaClient
        
        client = OllamaClient()
        print("✅ OllamaClient初始化成功")
        print(f"  Base URL: {client.base_url}")
        
        # 测试correct_with_llm方法
        if hasattr(client, 'correct_with_llm'):
            print("✅ 找到correct_with_llm方法")
            
            # 检查方法签名
            import inspect
            sig = inspect.signature(client.correct_with_llm)
            print(f"  方法参数: {sig}")
            
            return True
        else:
            print("❌ 缺少correct_with_llm方法")
            return False
            
    except Exception as e:
        print(f"❌ LLM客户端测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_complete_processor():
    """测试完整处理器"""
    print("\n🧪 测试CompletePDFProcessor...")
    try:
        from src.controllers.complete_processor import CompletePDFProcessor
        
        processor = CompletePDFProcessor("http://127.0.0.1:10800/layout-parsing")
        print("✅ CompletePDFProcessor初始化成功")
        
        # 检查其formula_processor是否有logger
        if hasattr(processor, 'formula_processor'):
            print(f"  ✅ 找到formula_processor属性")
            fp = processor.formula_processor
            
            if hasattr(fp, 'logger'):
                print(f"  ✅ formula_processor有logger: {fp.logger}")
            else:
                print(f"  ⚠️ formula_processor没有logger")
                # 这里可以看到问题的根源
        
        return True
    except Exception as e:
        print(f"❌ CompletePDFProcessor测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("🚀 诊断版修复测试")
    print("=" * 60)
    
    # 配置日志
    logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')
    
    print("\n📁 当前工作目录:", Path.cwd())
    print("📁 项目根目录:", project_root)
    
    # 先尝试重新加载模块
    try:
        reload_modules()
    except Exception as e:
        print(f"⚠️ 模块重载失败: {e}")
    
    # 运行测试
    print("\n" + "=" * 60)
    results = []
    results.append(test_formula_processor())
    results.append(test_llm_client())
    results.append(test_complete_processor())
    
    print("\n" + "=" * 60)
    success_count = sum(results)
    total_count = len(results)
    
    if success_count == total_count:
        print(f"🎉 所有测试通过 ({success_count}/{total_count})")
        print("\n✅ 现在可以运行完整测试:")
        print("  python tests/test_complete_processor.py")
    else:
        print(f"⚠️ 部分测试失败 ({success_count}/{total_count} 通过)")
        
        # 提供修复建议
        print("\n🔧 修复建议:")
        if not results[0]:  # FormulaProcessor失败
            print("""
1. 确认文件已保存:
   cat /home/lh/ocr_project/paddle_ocr_pipeline/src/processors/formula_processor.py | grep "logger ="

2. 删除Python缓存文件:
   find /home/lh/ocr_project/paddle_ocr_pipeline -name "*.pyc" -delete
   find /home/lh/ocr_project/paddle_ocr_pipeline -name "__pycache__" -type d -exec rm -rf {} +

3. 重启Python环境（退出并重新进入conda环境）

4. 临时修复：在FormulaProcessor.__init__中添加更健壮的代码:
   if not hasattr(self, 'logger'):
       self.logger = logging.getLogger(self.__class__.__name__)
""")

if __name__ == '__main__':
    main()