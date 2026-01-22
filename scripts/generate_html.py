#!/usr/bin/env python3
"""
生成前沿设计风格的 HTML 页面 - 优化版
"""
import sys
import os
import re
from pathlib import Path
import markdown
from markdown.extensions.toc import TocExtension

# 定义前沿设计的 CSS 样式
MODERN_CSS = """
:root {
    --primary-color: #2c3e50;
    --accent-color: #556b2f; /* Sage Green from reference */
    --accent-light: #e8f5e9;
    --text-color: #333333;
    --text-light: #666666;
    --bg-color: #fcfbf9; /* Warm off-white */
    --card-bg: #ffffff;
    --heading-font: "Songti SC", "Noto Serif SC", serif;
    --body-font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    --max-width: 800px;
}

* {
    box-sizing: border-box;
}

body {
    font-family: var(--body-font);
    line-height: 1.8;
    color: var(--text-color);
    background-color: var(--bg-color);
    margin: 0;
    padding: 0;
    font-size: 18px; /* Optimized base size */
    overflow-x: hidden;
    scroll-behavior: smooth;
}

.container {
    max-width: var(--max-width);
    margin: 0 auto;
    padding: 60px 20px;
}

/* 布局优化：Hero Section */
.hero {
    text-align: center;
    padding: 80px 0 40px;
    margin-bottom: 60px;
    animation: fade-in-up 0.8s ease-out;
}

h1 {
    font-family: var(--heading-font);
    font-size: 3em;
    font-weight: 700;
    color: #1a1a1a;
    margin: 0 0 0.5em 0;
    line-height: 1.2;
    border-bottom: none;
    padding-bottom: 0;
    letter-spacing: -0.02em;
}

/* Metadata Row */
.metadata-row {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 20px;
    margin-top: 30px;
    font-size: 0.9em;
    color: var(--text-light);
}

.metadata-item {
    display: flex;
    align-items: center;
    gap: 6px;
}

.metadata-icon {
    opacity: 0.6;
}

/* Content Sections */
section {
    margin-bottom: 60px;
    opacity: 0;
    transform: translateY(20px);
    transition: opacity 0.5s ease-out, transform 0.5s ease-out;
}

section.visible {
    opacity: 1;
    transform: translateY(0);
}

h2 {
    font-family: var(--heading-font);
    font-size: 2.2em;
    margin-top: 2em;
    margin-bottom: 1em;
    font-weight: 700;
    position: relative;
    border-left: none;
    padding-left: 0;
    text-align: left;
}

/* Eyebrow tag for H2 */
h2::before {
    content: "SECTION"; /* Will be replaced by JS or specific content */
    display: block;
    font-family: var(--body-font);
    font-size: 0.4em;
    font-weight: 600;
    color: var(--accent-color);
    margin-bottom: 10px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    opacity: 0.8;
}

/* Customize specific H2 eyebrows based on common content */
h2#_1::before { content: "INTRODUCTION"; } /* First section */
h2#_2::before { content: "ANALYSIS"; }
h2#_3::before { content: "METHODOLOGY"; }
h2#_4::before { content: "ALGORITHM"; }
h2#_5::before { content: "OPTIMIZATION"; }
h2#agl::before { content: "CONCLUSION"; }

p {
    margin-bottom: 1.8em;
    font-size: 1.1em;
    text-align: justify;
    color: var(--text-color);
    letter-spacing: 0.01em;
}

/* Blockquote Style (Quote) */
blockquote {
    background: transparent;
    border-left: none;
    margin: 2.5em 0;
    padding: 2em;
    color: #444;
    position: relative;
    font-family: var(--heading-font);
    font-size: 1.2em;
    background-color: #f4f1ea; /* Light beige from reference */
    border-radius: 8px;
}

blockquote::before {
    content: "“";
    font-size: 4em;
    color: #e0dcd0;
    position: absolute;
    top: -20px;
    left: 20px;
    font-family: serif;
}

blockquote p {
    margin: 0;
}

/* Highlighted Text */
code {
    background-color: var(--accent-light);
    color: var(--accent-color);
    padding: 2px 6px;
    border-radius: 4px;
    font-family: var(--body-font); /* Use body font for inline code highlights unless it's actual code */
    font-size: 0.95em;
    font-weight: 500;
}

pre {
    background-color: #f4f4f4;
    padding: 20px;
    border-radius: 8px;
    overflow-x: auto;
    font-family: 'Fira Code', Consolas, monospace;
    font-size: 0.9em;
    margin: 2em 0;
}

pre code {
    background-color: transparent;
    color: inherit;
    font-family: inherit;
    padding: 0;
}

/* Images */
img {
    max-width: 100%;
    height: auto;
    display: block;
    margin: 3em auto;
    border-radius: 8px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.08);
    transition: transform 0.3s ease;
}

img:hover {
    transform: scale(1.01);
}

/* Scroll Indicator */
.scroll-indicator {
    text-align: center;
    margin-top: 40px;
    opacity: 0.6;
    animation: bounce 2s infinite;
}

.scroll-text {
    font-size: 0.8em;
    margin-bottom: 8px;
    letter-spacing: 2px;
}

.scroll-line {
    width: 1px;
    height: 40px;
    background: #ccc;
    margin: 0 auto;
}

/* Animations */
@keyframes fade-in-up {
    from { opacity: 0; transform: translateY(30px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes bounce {
    0%, 20%, 50%, 80%, 100% {transform: translateY(0);}
    40% {transform: translateY(-10px);}
    60% {transform: translateY(-5px);}
}

/* Responsive */
@media (max-width: 768px) {
    :root {
        --max-width: 100%;
    }
    
    .container {
        padding: 30px 20px;
    }
    
    h1 {
        font-size: 2.2em;
    }
    
    h2 {
        font-size: 1.8em;
    }
    
    .metadata-row {
        flex-direction: column;
        gap: 10px;
    }
}

/* Footer */
.footer {
    margin-top: 80px;
    padding-top: 40px;
    border-top: 1px solid #eee;
    text-align: center;
    font-size: 0.9em;
    color: #999;
}
"""

def convert_to_html(markdown_path, output_path=None):
    """
    将Markdown转换为美观的HTML (优化版)
    """
    if output_path is None:
        output_path = str(Path(markdown_path).with_suffix('.html'))
        
    with open(markdown_path, 'r', encoding='utf-8') as f:
        md_content = f.read()
        
    # 处理图片路径
    def fix_image_path(match):
        alt_text = match.group(1)
        original_path = match.group(2)
        if 'illustrations/' in original_path:
            new_path = original_path.split('illustrations/')[-1]
            new_path = f"illustrations/{new_path}"
            md_dir = Path(markdown_path).parent
            if (md_dir / new_path).exists():
                return f'![{alt_text}]({new_path})'
        if 'images/' in original_path:
            new_path = original_path.split('images/')[-1]
            new_path = f"images/{new_path}"
            md_dir = Path(markdown_path).parent
            if (md_dir / new_path).exists():
                return f'![{alt_text}]({new_path})'
        return match.group(0)

    md_content = re.sub(r'!\[(.*?)\]\((.*?)\)', fix_image_path, md_content)
    
    # 提取并分离 Metadata (Title, Blockquote metadata)
    lines = md_content.split('\n')
    title = "Document"
    metadata_lines = []
    content_lines = []
    
    in_metadata = True
    for line in lines:
        if line.startswith('# '):
            title = line[2:].strip()
            continue # Skip adding title to content, we will put it in Hero
        
        if in_metadata and line.strip().startswith('>'):
            # Extract metadata key-value
            clean_line = line.strip().replace('>', '').replace('**', '').strip()
            metadata_lines.append(clean_line)
        else:
            if line.strip() != "":
                in_metadata = False
            content_lines.append(line)
            
    # Process metadata into HTML
    metadata_html = ""
    if metadata_lines:
        metadata_html = '<div class="metadata-row">'
        for item in metadata_lines:
            if ':' in item:
                key, val = item.split(':', 1)
                # Select icon based on key
                icon = "📄"
                if "作者" in key: icon = "✍️"
                elif "时间" in key or "Date" in key: icon = "📅"
                elif "关键词" in key: icon = "🏷️"
                
                # Format specific items
                if "关键词" in key:
                    tags = [t.strip() for t in val.split(',')]
                    val_html = "".join([f'<span style="background:#e8f5e9;color:#556b2f;padding:2px 8px;border-radius:12px;margin-right:5px;font-size:0.8em">{t}</span>' for t in tags])
                    metadata_html += f'<div class="metadata-item"><span class="metadata-icon">{icon}</span> {val_html}</div>'
                else:
                    metadata_html += f'<div class="metadata-item"><span class="metadata-icon">{icon}</span> {key}: {val.strip()}</div>'
            else:
                 metadata_html += f'<div class="metadata-item">{item}</div>'
        metadata_html += '</div>'
        
    # Re-assemble content for Markdown parser
    body_md = "\n".join(content_lines)
    
    # Convert Markdown
    try:
        html_body = markdown.markdown(
            body_md,
            extensions=[
                'tables', 
                'fenced_code', 
                'toc',
                'attr_list',
                'def_list',
                'footnotes'
            ]
        )
    except ImportError:
        html_body = markdown.markdown(body_md)
        
    # Wrap H2 sections for animation
    # Split by <h2> tags and wrap content
    # This is a simple regex approach; for complex nested structures a parser is better, 
    # but for flat markdown structure this works well.
    # parts = re.split(r'(<h2.*?>.*?</h2>)', html_body, flags=re.DOTALL)
    # new_body = ""
    # for part in parts:
    #     if part.startswith('<h2'):
    #         new_body += '<section class="animate-on-scroll">' + part
    #     else:
    #         new_body += part + '</section>' if new_body else part # Close previous section
    
    # Simpler approach: Just use JS to wrap or add classes
    
    full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        {MODERN_CSS}
    </style>
</head>
<body>
    <div class="container">
        <header class="hero">
            <div style="font-size: 0.8em; color: #556b2f; background: #e8f5e9; display: inline-block; padding: 4px 12px; border-radius: 20px; margin-bottom: 20px; font-weight: 600;">PAPER INTERPRETER</div>
            <h1>{title}</h1>
            {metadata_html}
            
            <div class="scroll-indicator">
                <div class="scroll-text">向下滚动</div>
                <div class="scroll-line"></div>
            </div>
        </header>
        
        <main>
            {html_body}
        </main>
        
        <div class="footer">
            <p>Generated by Qiaomu Paper Interpreter</p>
        </div>
    </div>

    <script>
        // Scroll Animation Observer
        document.addEventListener('DOMContentLoaded', () => {{
            const observerOptions = {{
                root: null,
                rootMargin: '0px',
                threshold: 0.1
            }};

            const observer = new IntersectionObserver((entries, observer) => {{
                entries.forEach(entry => {{
                    if (entry.isIntersecting) {{
                        entry.target.classList.add('visible');
                        observer.unobserve(entry.target); // Only animate once
                    }}
                }});
            }}, observerOptions);

            // Target H2s, Paragraphs, Blockquotes, Images
            const elements = document.querySelectorAll('main > h2, main > p, main > blockquote, main > ul, main > ol, main > div > img');
            
            // Group elements into sections logic could go here, but simple element animation is also nice
            elements.forEach((el, index) => {{
                el.style.opacity = '0';
                el.style.transform = 'translateY(20px)';
                el.style.transition = 'opacity 0.6s ease-out, transform 0.6s ease-out';
                // Add slight delay based on index for cascade effect
                // el.style.transitionDelay = `${{index % 3 * 0.1}}s`; 
                
                observer.observe(el);
            }});
            
            // Helper to add 'visible' class
            const addVisible = (entries) => {{
                entries.forEach(entry => {{
                    if (entry.isIntersecting) {{
                        entry.target.style.opacity = '1';
                        entry.target.style.transform = 'translateY(0)';
                    }}
                }});
            }};
            
            const elementObserver = new IntersectionObserver(addVisible, observerOptions);
            elements.forEach(el => elementObserver.observe(el));
        }});
    </script>
</body>
</html>
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
        
    print(f"✅ HTML 页面已生成: {output_path}")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generate_html.py <markdown_file>")
        sys.exit(1)
        
    convert_to_html(sys.argv[1])
