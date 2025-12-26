# src/processors/output_formatter.py
import json
import re
from pathlib import Path
from typing import Dict, Any, List
import markdown
from markdown.extensions.tables import TableExtension
import html2text

class OutputFormatter:
    """多格式输出处理器"""
    
    def __init__(self):
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = False
    
    def markdown_to_json(self, markdown_text: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        将Markdown转换为结构化JSON
        
        返回: 结构化文档
        """
        # 分割文档为章节
        sections = self._extract_sections(markdown_text)
        
        # 提取表格和公式
        tables = self._extract_tables(markdown_text)
        formulas = self._extract_formulas(markdown_text)
        
        result = {
            'metadata': metadata or {},
            'content': {
                'sections': sections,
                'summary': {
                    'section_count': len(sections),
                    'table_count': len(tables),
                    'formula_count': len(formulas),
                    'total_length': len(markdown_text)
                }
            },
            'tables': tables,
            'formulas': formulas
        }
        
        return result
    
    def _extract_sections(self, markdown_text: str) -> List[Dict[str, Any]]:
        """提取章节"""
        sections = []
        current_section = None
        
        lines = markdown_text.split('\n')
        
        for line in lines:
            # 检测标题
            if line.startswith('# '):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'title': line[2:].strip(),
                    'level': 1,
                    'content': []
                }
            elif line.startswith('## '):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'title': line[3:].strip(),
                    'level': 2,
                    'content': []
                }
            elif line.startswith('### '):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'title': line[4:].strip(),
                    'level': 3,
                    'content': []
                }
            else:
                if current_section and line.strip():
                    current_section['content'].append(line.strip())
        
        if current_section:
            sections.append(current_section)
        
        return sections
    
    def _extract_tables(self, markdown_text: str) -> List[Dict[str, Any]]:
        """提取表格"""
        tables = []
        
        # 查找HTML表格
        html_table_pattern = r'<table[^>]*>.*?</table>'
        for match in re.finditer(html_table_pattern, markdown_text, re.DOTALL | re.IGNORECASE):
            table_html = match.group()
            tables.append({
                'html': table_html,
                'position': match.span(),
                'row_count': self._count_html_table_rows(table_html)
            })
        
        return tables
    
    def _extract_formulas(self, markdown_text: str) -> List[Dict[str, Any]]:
        """提取公式"""
        formulas = []
        
        # 查找行内公式
        inline_pattern = r'\$[^$]+\$'
        for match in re.finditer(inline_pattern, markdown_text):
            formulas.append({
                'type': 'inline',
                'formula': match.group(),
                'position': match.span()
            })
        
        # 查找显示公式
        display_pattern = r'\$\$[^$]+\$\$'
        for match in re.finditer(display_pattern, markdown_text):
            formulas.append({
                'type': 'display',
                'formula': match.group(),
                'position': match.span()
            })
        
        return formulas
    
    def _count_html_table_rows(self, table_html: str) -> int:
        """计算HTML表格行数"""
        import re
        return len(re.findall(r'<tr[^>]*>', table_html, re.IGNORECASE))
    
    def markdown_to_plain_text(self, markdown_text: str, include_structure: bool = True) -> str:
        """
        将Markdown转换为纯文本
        
        参数:
            include_structure: 是否包含标题结构
        """
        if include_structure:
            # 使用html2text转换，保留基本结构
            return self.html_converter.handle(markdown_text)
        else:
            # 简单转换：移除Markdown标记
            text = markdown_text
            
            # 移除标题标记
            text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
            
            # 移除粗体、斜体标记
            text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
            text = re.sub(r'\*(.*?)\*', r'\1', text)
            
            # 移除链接标记
            text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
            
            # 移除图片标记
            text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
            
            # 清理多余空行
            text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
            
            return text.strip()
    
    def save_to_multiple_formats(self, markdown_text: str, base_path: Path, 
                               metadata: Dict[str, Any] = None):
        """
        保存为多种格式
        
        生成:
            - .md (原始Markdown)
            - .json (结构化JSON)
            - .txt (纯文本)
            - .html (HTML格式，可选)
        """
        base_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 1. 保存Markdown
        md_path = base_path.with_suffix('.md')
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(markdown_text)
        
        # 2. 保存JSON
        json_data = self.markdown_to_json(markdown_text, metadata)
        json_path = base_path.with_suffix('.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        # 3. 保存纯文本（带结构）
        txt_path = base_path.with_suffix('.txt')
        plain_text = self.markdown_to_plain_text(markdown_text, include_structure=True)
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(plain_text)
        
        # 4. 保存纯文本（无结构，仅内容）
        clean_txt_path = base_path.parent / f"{base_path.stem}_clean.txt"
        clean_text = self.markdown_to_plain_text(markdown_text, include_structure=False)
        with open(clean_txt_path, 'w', encoding='utf-8') as f:
            f.write(clean_text)
        
        return {
            'markdown': md_path,
            'json': json_path,
            'text': txt_path,
            'clean_text': clean_txt_path
        }