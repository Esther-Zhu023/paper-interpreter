#!/usr/bin/env python3
"""
生成 PDF 文档
使用 fpdf2 将 Markdown/HTML 内容转换为 PDF
"""
import sys
import os
from pathlib import Path
from fpdf import FPDF
import re

class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        # 添加中文字体支持
        # 注意：这里需要一个支持中文的 .ttf 字体文件
        # 如果系统中有，可以直接加载；否则可能需要下载
        # 暂时使用默认字体，或者尝试加载系统字体
        
        # 尝试查找常见的中文字体
        self.font_path = self._find_chinese_font()
        if self.font_path:
            self.add_font('Chinese', '', self.font_path)
            self.set_font('Chinese', size=12)
        else:
            print("⚠️  未找到中文字体，PDF中文可能无法显示")
            self.set_font('Arial', size=12)

    def _find_chinese_font(self):
        """查找系统中的中文字体"""
        candidates = [
            # macOS
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/STHeiti Light.ttc',
            '/System/Library/Fonts/Supplemental/Songti.ttc',
            # Linux
            '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            # Windows
            'C:\\Windows\\Fonts\\msyh.ttc',
            'C:\\Windows\\Fonts\\simsun.ttc',
        ]
        
        for font in candidates:
            if os.path.exists(font):
                return font
        return None

    def header(self):
        # Logo or Title
        pass

    def footer(self):
        self.set_y(-15)
        if self.font_path:
            self.set_font('Chinese', '', 8)
        else:
            self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

    def chapter_title(self, label):
        if self.font_path:
            self.set_font('Chinese', '', 16)
        else:
            self.set_font('Arial', 'B', 16)
        self.cell(0, 10, label, new_x="LMARGIN", new_y="NEXT", align='L')
        self.ln(4)

    def chapter_body(self, body):
        if self.font_path:
            self.set_font('Chinese', '', 11)
        else:
            self.set_font('Arial', '', 11)
        self.multi_cell(0, 8, body)
        self.ln()

    def add_image(self, image_path):
        if os.path.exists(image_path):
            try:
                # 调整图片大小以适应页面
                self.image(image_path, w=170) 
                self.ln(10)
            except Exception as e:
                print(f"⚠️  无法添加图片 {image_path}: {e}")

def parse_markdown_to_pdf(markdown_path, output_path=None):
    if output_path is None:
        output_path = str(Path(markdown_path).with_suffix('.pdf'))

    pdf = PDF()
    pdf.add_page()
    
    with open(markdown_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # 标题处理
        if line.startswith('# '):
            pdf.chapter_title(line[2:])
        elif line.startswith('## '):
            pdf.chapter_title(line[3:])
        elif line.startswith('### '):
            # 小标题
            if pdf.font_path:
                pdf.set_font('Chinese', '', 14)
            else:
                pdf.set_font('Arial', 'B', 14)
            pdf.cell(0, 10, line[4:], new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        
        # 图片处理
        elif line.startswith('![') and '](' in line:
            # 提取图片路径
            match = re.search(r'\((.*?)\)', line)
            if match:
                img_path = match.group(1)
                
                # 修复 Obsidian 路径问题
                if 'illustrations/' in img_path:
                    img_path = 'illustrations/' + img_path.split('illustrations/')[-1]
                elif 'images/' in img_path:
                    img_path = 'images/' + img_path.split('images/')[-1]
                
                # 处理相对路径
                if not os.path.isabs(img_path):
                    # 尝试相对于 markdown 文件的路径
                    potential_path = os.path.join(os.path.dirname(markdown_path), img_path)
                    if os.path.exists(potential_path):
                        img_path = potential_path
                    else:
                        # 尝试当前工作目录
                        potential_path = os.path.abspath(img_path)
                        if os.path.exists(potential_path):
                            img_path = potential_path
                            
                pdf.add_image(img_path)
                
        # 普通文本
        else:
            pdf.chapter_body(line)
            
    pdf.output(output_path)
    print(f"✅ PDF 文档已生成: {output_path}")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generate_pdf.py <markdown_file>")
        sys.exit(1)
        
    parse_markdown_to_pdf(sys.argv[1])
