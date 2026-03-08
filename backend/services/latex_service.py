"""
LaTeX parsing and translation service for academic papers.
Handles extraction of text content from LaTeX files while preserving
math formulas, figures, tables, and structural elements.
"""

import os
import re
import logging
from typing import List, Dict, Optional, Tuple, Any
from pathlib import Path
import zipfile
import tempfile
import shutil
import hashlib
import base64

logger = logging.getLogger(__name__)


class LatexService:
    """Service for LaTeX file operations including parsing and translation."""
    
    def __init__(self):
        self.parser = LaTeXParser()
        self.translation_service = None
        self.image_processor = None
        self.table_processor = None
    
    def parse_latex_file(self, latex_path: str) -> Dict:
        """Parse a LaTeX file and return structured content."""
        return self.parser.parse_latex_file(latex_path)
    
    def translate(self, text: str, source_lang: str = 'en', target_lang: str = 'zh') -> str:
        """Translate LaTeX content using translation service."""
        if self.translation_service is None:
            from backend.services.translation_service import TranslationService
            self.translation_service = TranslationService()
        
        return self.translation_service._translate_segment(text, source_lang, target_lang)
    
    def save_translation(self, latex_path: str, translated_content: str, source_lang: str = 'en') -> str:
        """Save translated content to markdown file."""
        from pathlib import Path
        from config import Config
        
        latex_dir = Path(latex_path)
        arxiv_id = latex_dir.name
        
        output_dir = Path(Config.TRANSLATED_DIR)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        md_filename = f"{arxiv_id}_translated.md"
        md_path = output_dir / md_filename
        
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(translated_content)
        
        return str(md_path)
    
    def process_images(self, latex_path: str, arxiv_id: str, figures_data: List[Dict]) -> Dict[str, str]:
        """Process LaTeX images and return path mapping."""
        if self.image_processor is None:
            from backend.services.latex_image_processor import LatexImageProcessor
            self.image_processor = LatexImageProcessor()
        
        return self.image_processor.process_all_images(
            latex_dir=latex_path,
            arxiv_id=arxiv_id,
            figures_data=figures_data
        )
    
    def translate_with_images(
        self,
        latex_path: str,
        arxiv_id: str,
        source_lang: str = 'en',
        target_lang: str = 'zh',
        translation_service=None
    ) -> Dict:
        """
        翻译LaTeX并处理所有图片
        
        Args:
            latex_path: LaTeX源文件目录
            arxiv_id: arXiv论文ID
            source_lang: 源语言
            target_lang: 目标语言
            translation_service: 翻译服务实例
            
        Returns:
            包含翻译结果和图片信息的字典
        """
        logger.info(f"Starting LaTeX translation with images for {arxiv_id}")
        
        # 1. 解析LaTeX
        parsed = self.parse_latex_file(latex_path)
        logger.info(f"Parsed LaTeX: {len(parsed.get('text_segments', []))} text segments, "
                   f"{len(parsed.get('figures', []))} figures, "
                   f"{len(parsed.get('tables', []))} tables")
        
        # 2. 处理图片
        logger.info(f"Processing images for {arxiv_id}")
        image_map = self.process_images(latex_path, arxiv_id, parsed.get('figures', []))
        logger.info(f"Processed {len(image_map)} images")
        
        # 3. 设置翻译服务
        if translation_service:
            self.translation_service = translation_service
        elif self.translation_service is None:
            from backend.services.translation_service import TranslationService
            self.translation_service = TranslationService()
        
        # 4. 翻译文本段落
        translated_segments = []
        text_segments = parsed.get('text_segments', [])
        
        for i, segment in enumerate(text_segments):
            try:
                logger.debug(f"Translating segment {i+1}/{len(text_segments)}")
                translated_text = self.translation_service._translate_segment(
                    segment['original'],
                    source_lang,
                    target_lang
                )
                translated_segments.append({
                    'id': segment['id'],
                    'original': segment['original'],
                    'translated': translated_text
                })
            except Exception as e:
                logger.error(f"Error translating segment {segment['id']}: {e}")
                translated_segments.append({
                    'id': segment['id'],
                    'original': segment['original'],
                    'translated': segment['original'],
                    'error': str(e)
                })
        
        # 5. 处理表格
        if self.table_processor is None:
            from backend.services.latex_image_processor import LatexTableProcessor
            self.table_processor = LatexTableProcessor()
        
        markdown_tables = self.table_processor.convert_tables_to_markdown(
            parsed.get('tables', [])
        )
        
        # 6. 生成带图片的Markdown
        markdown_content = self.parser.to_markdown_with_images(
            parsed_content=parsed,
            image_map=image_map,
            markdown_tables=markdown_tables,
            arxiv_id=arxiv_id
        )
        
        # 7. 保存翻译结果
        md_path = self.save_translation(latex_path, markdown_content, source_lang)
        
        return {
            'success': True,
            'arxiv_id': arxiv_id,
            'latex_path': latex_path,
            'markdown_path': md_path,
            'markdown_content': markdown_content,
            'image_map': image_map,
            'translated_segments': translated_segments,
            'metadata': parsed.get('metadata', {}),
            'figures': parsed.get('figures', []),
            'tables': markdown_tables,
            'stats': {
                'total_segments': len(text_segments),
                'translated_segments': len(translated_segments),
                'total_images': len(image_map),
                'total_figures': len(parsed.get('figures', [])),
                'total_tables': len(markdown_tables)
            }
        }


class LaTeXParser:
    """Parser for LaTeX files with preservation of structure."""
    
    MATH_ENVIRONMENTS = [
        'equation', 'equation*', 'align', 'align*', 'gather', 'gather*',
        'multline', 'multline*', 'eqnarray', 'eqnarray*', 'displaymath',
        'math', 'array', 'matrix', 'pmatrix', 'bmatrix', 'vmatrix', 'Vmatrix',
        'cases', 'split', 'aligned', 'gathered', 'alignedat'
    ]
    
    FIGURE_ENVIRONMENTS = ['figure', 'figure*']
    
    TABLE_ENVIRONMENTS = ['table', 'table*']
    
    FLOAT_ENVIRONMENTS = ['algorithm', 'algorithmic', 'listing', 'lstlisting']
    
    def __init__(self):
        self.protected_elements = {}
        self.counter = 0
    
    def _generate_placeholder(self, element_type: str, content: str) -> str:
        """Generate a unique placeholder for protected content."""
        self.counter += 1
        hash_val = hashlib.md5(content.encode()).hexdigest()[:8]
        placeholder = f"__PROTECTED_{element_type}_{self.counter}_{hash_val}__"
        self.protected_elements[placeholder] = content
        return placeholder
    
    def find_main_tex_file(self, latex_dir: str) -> Optional[str]:
        """Find the main .tex file in a LaTeX directory."""
        latex_path = Path(latex_dir)
        
        if latex_path.is_file() and latex_path.suffix == '.tex':
            return str(latex_path)
        
        common_main_files = ['main.tex', 'paper.tex', 'article.tex', 'document.tex']
        
        for main_file in common_main_files:
            candidate = latex_path / main_file
            if candidate.exists():
                return str(candidate)
        
        tex_files = list(latex_path.rglob('*.tex'))
        if tex_files:
            tex_files.sort(key=lambda x: x.stat().st_size, reverse=True)
            return str(tex_files[0])
        
        return None
    
    def extract_math_environments(self, content: str) -> str:
        """Extract and protect all math environments."""
        protected = content
        
        for env in self.MATH_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_math(match):
                full_match = match.group(0)
                return self._generate_placeholder('MATH', full_match)
            
            protected = pattern.sub(replace_math, protected)
        
        display_math_patterns = [
            (r'\$\$(.*?)\$\$', 'DISPLAY_MATH'),
            (r'\\\[(.*?)\\\]', 'DISPLAY_MATH_BRACKET'),
        ]
        
        for pattern, elem_type in display_math_patterns:
            compiled = re.compile(pattern, re.DOTALL)
            
            def replace_display(match):
                return self._generate_placeholder(elem_type, match.group(0))
            
            protected = compiled.sub(replace_display, protected)
        
        inline_math_pattern = re.compile(r'\$([^\$\n]+?)\$')
        
        def replace_inline(match):
            return self._generate_placeholder('INLINE_MATH', match.group(0))
        
        protected = inline_math_pattern.sub(replace_inline, protected)
        
        return protected
    
    def extract_figures(self, content: str) -> str:
        """Extract and protect all figure environments."""
        protected = content
        
        for env in self.FIGURE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_figure(match):
                full_match = match.group(0)
                return self._generate_placeholder('FIGURE', full_match)
            
            protected = pattern.sub(replace_figure, protected)
        
        includegraphics_pattern = re.compile(
            r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}'
        )
        
        def replace_includegraphics(match):
            return self._generate_placeholder('GRAPHICS', match.group(0))
        
        protected = includegraphics_pattern.sub(replace_includegraphics, protected)
        
        return protected
    
    def extract_tables(self, content: str) -> str:
        """Extract and protect all table environments."""
        protected = content
        
        for env in self.TABLE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_table(match):
                full_match = match.group(0)
                return self._generate_placeholder('TABLE', full_match)
            
            protected = pattern.sub(replace_table, protected)
        
        tabular_pattern = re.compile(
            r'\\begin\{tabular\*?\}(.*?)\\end\{tabular\*?\}',
            re.DOTALL
        )
        
        def replace_tabular(match):
            return self._generate_placeholder('TABULAR', match.group(0))
        
        protected = tabular_pattern.sub(replace_tabular, protected)
        
        return protected
    
    def extract_special_environments(self, content: str) -> str:
        """Extract and protect special environments like algorithms, code blocks."""
        protected = content
        
        for env in self.FLOAT_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_special(match):
                return self._generate_placeholder('SPECIAL', match.group(0))
            
            protected = pattern.sub(replace_special, protected)
        
        verbatim_pattern = re.compile(
            r'\\begin\{verbatim\}(.*?)\\end\{verbatim\}',
            re.DOTALL
        )
        
        def replace_verbatim(match):
            return self._generate_placeholder('VERBATIM', match.group(0))
        
        protected = verbatim_pattern.sub(replace_verbatim, protected)
        
        lstlisting_pattern = re.compile(
            r'\\begin\{lstlisting\}(.*?)\\end\{lstlisting\}',
            re.DOTALL
        )
        
        def replace_lstlisting(match):
            return self._generate_placeholder('CODE', match.group(0))
        
        protected = lstlisting_pattern.sub(replace_lstlisting, protected)
        
        return protected
    
    def extract_citations_and_refs(self, content: str) -> str:
        """Extract and protect citations and references."""
        protected = content
        
        cite_pattern = re.compile(r'\\cite[pt]?\*?\{([^}]+)\}')
        
        def replace_cite(match):
            return self._generate_placeholder('CITE', match.group(0))
        
        protected = cite_pattern.sub(replace_cite, protected)
        
        ref_pattern = re.compile(r'\\ref\{([^}]+)\}')
        
        def replace_ref(match):
            return self._generate_placeholder('REF', match.group(0))
        
        protected = ref_pattern.sub(replace_ref, protected)
        
        label_pattern = re.compile(r'\\label\{([^}]+)\}')
        
        def replace_label(match):
            return self._generate_placeholder('LABEL', match.group(0))
        
        protected = label_pattern.sub(replace_label, protected)
        
        return protected
    
    def remove_comments(self, content: str) -> str:
        """Remove LaTeX comments while preserving content."""
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            in_string = False
            result = []
            i = 0
            
            while i < len(line):
                if line[i] == '%' and not in_string:
                    break
                elif line[i] == '"':
                    in_string = not in_string
                    result.append(line[i])
                else:
                    result.append(line[i])
                i += 1
            
            cleaned_lines.append(''.join(result))
        
        return '\n'.join(cleaned_lines)
    
    def extract_structure_commands(self, content: str) -> str:
        """Extract and protect structural commands."""
        protected = content
        
        structure_commands = [
            'section', 'subsection', 'subsubsection', 'paragraph', 'subparagraph',
            'chapter', 'part'
        ]
        
        for cmd in structure_commands:
            pattern = re.compile(
                rf'\\{cmd}\*?\s*\{{([^}}]+)\}}',
                re.DOTALL
            )
            
            def replace_structure(match):
                return self._generate_placeholder('STRUCTURE', match.group(0))
            
            protected = pattern.sub(replace_structure, protected)
        
        return protected
    
    def protect_all_content(self, content: str) -> Tuple[str, Dict[str, str]]:
        """Protect all special LaTeX content in the correct order."""
        self.protected_elements = {}
        self.counter = 0
        
        protected = content
        
        protected = self.remove_comments(protected)
        
        protected = self.extract_math_environments(protected)
        
        protected = self.extract_figures(protected)
        
        protected = self.extract_tables(protected)
        
        protected = self.extract_special_environments(protected)
        
        protected = self.extract_citations_and_refs(protected)
        
        protected = self.extract_structure_commands(protected)
        
        return protected, self.protected_elements
    
    def restore_content(self, text: str, placeholders: Dict[str, str]) -> str:
        """Restore protected content after translation."""
        restored = text
        
        sorted_placeholders = sorted(
            placeholders.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
        
        for placeholder, original in sorted_placeholders:
            restored = restored.replace(placeholder, original)
        
        return restored
    
    def extract_text_segments(self, content: str) -> List[Dict[str, Any]]:
        """Extract translatable text segments from LaTeX content."""
        segments = []
        
        paragraphs = re.split(r'\n\s*\n', content)
        
        for i, para in enumerate(paragraphs):
            para = para.strip()
            
            if not para:
                continue
            
            if re.match(r'^__PROTECTED_', para):
                continue
            
            if para.startswith('\\'):
                if not re.match(r'\\(textbf|textit|emph|underline)\s*\{', para):
                    continue
            
            text = re.sub(r'\\[a-zA-Z]+\*?\s*', '', para)
            text = re.sub(r'[{}]', '', text)
            text = re.sub(r'\s+', ' ', text).strip()
            
            if text and len(text) > 10:
                segments.append({
                    'id': i,
                    'original': para,
                    'text': text,
                    'type': 'paragraph'
                })
        
        return segments
    
    def extract_metadata(self, content: str) -> Dict[str, Any]:
        """Extract metadata from LaTeX content."""
        metadata = {}
        
        title_match = re.search(r'\\title\{([^}]+)\}', content)
        if title_match:
            metadata['title'] = title_match.group(1).strip()
        
        author_match = re.search(r'\\author\{([^}]+)\}', content, re.DOTALL)
        if author_match:
            metadata['author'] = author_match.group(1).strip()
        
        abstract_match = re.search(
            r'\\begin\{abstract\}(.*?)\\end\{abstract\}',
            content,
            re.DOTALL
        )
        if abstract_match:
            metadata['abstract'] = abstract_match.group(1).strip()
        
        keywords_match = re.search(r'\\keywords\{([^}]+)\}', content)
        if keywords_match:
            metadata['keywords'] = keywords_match.group(1).strip()
        
        return metadata
    
    def extract_images_info(self, content: str) -> List[Dict[str, str]]:
        """Extract information about all images in the document."""
        images = []
        
        includegraphics_pattern = re.compile(
            r'\\includegraphics\s*(?:\[([^\]]*)\])?\s*\{([^}]+)\}'
        )
        
        for match in includegraphics_pattern.finditer(content):
            options = match.group(1) or ''
            image_path = match.group(2)
            
            width_match = re.search(r'width=([^\s,]+)', options)
            height_match = re.search(r'height=([^\s,]+)', options)
            
            images.append({
                'path': image_path,
                'options': options,
                'width': width_match.group(1) if width_match else None,
                'height': height_match.group(1) if height_match else None,
                'full_command': match.group(0)
            })
        
        return images
    
    def extract_figures_info(self, content: str) -> List[Dict[str, Any]]:
        """Extract information about all figure environments."""
        figures = []
        
        for env in self.FIGURE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            for match in pattern.finditer(content):
                figure_content = match.group(1)
                
                caption_match = re.search(
                    r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                    figure_content,
                    re.DOTALL
                )
                caption = caption_match.group(1).strip() if caption_match else None
                
                label_match = re.search(r'\\label\{([^}]+)\}', figure_content)
                label = label_match.group(1) if label_match else None
                
                images = self.extract_images_info(figure_content)
                
                figures.append({
                    'environment': env,
                    'caption': caption,
                    'label': label,
                    'images': images,
                    'full_content': match.group(0)
                })
        
        return figures
    
    def extract_tables_info(self, content: str) -> List[Dict[str, Any]]:
        """Extract information about all table environments."""
        tables = []
        
        for env in self.TABLE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            for match in pattern.finditer(content):
                table_content = match.group(1)
                
                caption_match = re.search(
                    r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                    table_content,
                    re.DOTALL
                )
                caption = caption_match.group(1).strip() if caption_match else None
                
                label_match = re.search(r'\\label\{([^}]+)\}', table_content)
                label = label_match.group(1) if label_match else None
                
                tables.append({
                    'environment': env,
                    'caption': caption,
                    'label': label,
                    'full_content': match.group(0)
                })
        
        return tables
    
    def parse_latex_file(self, latex_path: str) -> Dict:
        """Parse a LaTeX file and return structured content."""
        main_tex = self.find_main_tex_file(latex_path)
        if not main_tex:
            raise FileNotFoundError(f"No main .tex file found in {latex_path}")
        
        with open(main_tex, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        metadata = self.extract_metadata(content)
        
        protected_content, placeholders = self.protect_all_content(content)
        
        text_segments = self.extract_text_segments(protected_content)
        
        images_info = self.extract_images_info(content)
        
        figures_info = self.extract_figures_info(content)
        
        tables_info = self.extract_tables_info(content)
        
        return {
            'content': protected_content,
            'original_content': content,
            'placeholders': placeholders,
            'metadata': metadata,
            'text_segments': text_segments,
            'images': images_info,
            'figures': figures_info,
            'tables': tables_info,
            'main_tex_path': main_tex
        }
    
    def to_markdown(self, parsed_content: Dict) -> str:
        """Convert parsed LaTeX content to Markdown format."""
        return self.to_markdown_with_images(parsed_content, {}, [], "")
    
    def to_markdown_with_images(
        self,
        parsed_content: Dict,
        image_map: Dict[str, str],
        markdown_tables: List[Dict],
        arxiv_id: str
    ) -> str:
        """
        Convert parsed LaTeX content to Markdown format with embedded images.
        
        Args:
            parsed_content: 解析后的LaTeX内容
            image_map: 图片路径映射 {原始路径: 转换后路径}
            markdown_tables: Markdown格式的表格列表
            arxiv_id: arXiv论文ID
        """
        md_lines = []
        
        # 元数据
        metadata = parsed_content.get('metadata', {})
        if metadata.get('title'):
            md_lines.append(f"# {metadata['title']}\n")
        
        if metadata.get('author'):
            md_lines.append(f"**作者:** {metadata['author']}\n")
        
        if metadata.get('abstract'):
            md_lines.append("\n## 摘要\n")
            abstract = metadata['abstract']
            abstract = self._convert_latex_to_markdown(abstract)
            md_lines.append(abstract)
            md_lines.append("\n")
        
        # 获取原始内容
        original_content = parsed_content.get('original_content', '')
        
        # 转换figures为带图片引用的Markdown
        content_with_images = self._convert_figures_with_images(
            original_content, image_map
        )
        
        # 转换表格
        content_with_tables = self._convert_tables_with_markdown(
            content_with_images, markdown_tables
        )
        
        # 转换其他LaTeX语法
        final_content = self._convert_latex_to_markdown(content_with_tables)
        
        md_lines.append(final_content)
        
        # 添加图表列表附录
        figures = parsed_content.get('figures', [])
        if figures:
            md_lines.append("\n\n---\n")
            md_lines.append("## 图表列表\n")
            for i, figure in enumerate(figures, 1):
                caption = figure.get('caption', '无标题')
                md_lines.append(f"\n### 图 {i}: {caption}\n")
                
                if figure.get('label'):
                    md_lines.append(f"*标签: `{figure['label']}`*\n")
                
                # 显示图片
                for img in figure.get('images', []):
                    img_path = img.get('path', '')
                    # 使用映射后的路径
                    mapped_path = image_map.get(img_path, img_path)
                    md_lines.append(f"\n![图 {i}: {caption}]({mapped_path})\n")
        
        # 添加表格附录
        if markdown_tables:
            md_lines.append("\n\n---\n")
            md_lines.append("## 表格详情\n")
            for table in markdown_tables:
                caption = table.get('caption', '无标题')
                md_lines.append(f"\n### 表 {table.get('number', '?')}: {caption}\n")
                
                if table.get('label'):
                    md_lines.append(f"*标签: `{table['label']}`*\n\n")
                
                md_lines.append(table.get('markdown', ''))
                md_lines.append("\n")
        
        return '\n'.join(md_lines)
    
    def _convert_figures_with_images(self, content: str, image_map: Dict[str, str]) -> str:
        """转换figure环境，使用映射后的图片路径"""
        result = content
        
        for env in self.FIGURE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_figure(match):
                figure_content = match.group(1)
                
                # 提取caption
                caption_match = re.search(
                    r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                    figure_content,
                    re.DOTALL
                )
                caption = caption_match.group(1).strip() if caption_match else ''
                
                # 提取label
                label_match = re.search(r'\\label\{([^}]+)\}', figure_content)
                label = label_match.group(1) if label_match else ''
                
                # 提取并替换所有includegraphics
                md_images = []
                subfig_letter = 'a'
                
                for img_match in re.finditer(
                    r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}',
                    figure_content
                ):
                    original_path = img_match.group(1)
                    # 使用映射后的路径
                    mapped_path = image_map.get(original_path, original_path)
                    
                    # 生成Markdown图片引用
                    img_caption = f"{caption} ({subfig_letter})" if label else caption
                    md_images.append(f"\n![{img_caption}]({mapped_path})\n")
                    subfig_letter = chr(ord(subfig_letter) + 1)
                
                # 组合figure的Markdown
                md_figure = '\n'.join(md_images)
                if caption:
                    md_figure += f"\n**图: {caption}**\n"
                if label:
                    md_figure += f"\n*标签: `{label}`*\n"
                
                return md_figure
            
            result = pattern.sub(replace_figure, result)
        
        # 处理独立的includegraphics
        def replace_includegraphics(match):
            original_path = match.group(1)
            mapped_path = image_map.get(original_path, original_path)
            return f"\n![图片]({mapped_path})\n"
        
        result = re.sub(
            r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}',
            replace_includegraphics,
            result
        )
        
        return result
    
    def _convert_tables_with_markdown(self, content: str, markdown_tables: List[Dict]) -> str:
        """转换table环境为预处理的Markdown表格"""
        result = content
        table_index = 0
        
        for env in self.TABLE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_table(match):
                nonlocal table_index
                table_index += 1
                
                # 查找对应的Markdown表格
                md_table = None
                for mt in markdown_tables:
                    if mt.get('number') == table_index:
                        md_table = mt
                        break
                
                if md_table:
                    caption = md_table.get('caption', '')
                    label = md_table.get('label', '')
                    table_content = md_table.get('markdown', '')
                    
                    md_result = f"\n**表 {table_index}: {caption}**\n\n"
                    if label:
                        md_result += f"*标签: `{label}`*\n\n"
                    md_result += table_content + "\n"
                    return md_result
                
                return "\n[表格内容]\n"
            
            result = pattern.sub(replace_table, result)
        
        return result
    
    def _convert_latex_to_markdown(self, content: str) -> str:
        """Convert LaTeX syntax to Markdown syntax."""
        result = content
        
        result = re.sub(r'\\documentclass\[?[^\]]*\]?\{[^}]+\}', '', result)
        result = re.sub(r'\\usepackage\[?[^\]]*\]?\{[^}]+\}', '', result)
        result = re.sub(r'\\maketitle', '', result)
        result = re.sub(r'\\date\{[^}]+\}', '', result)
        
        result = self._convert_math_to_markdown(result)
        
        result = self._convert_figures_to_markdown(result)
        
        result = self._convert_tables_to_markdown(result)
        
        result = re.sub(r'\\section\*?\{([^}]+)\}', r'\n## \1\n', result)
        result = re.sub(r'\\subsection\*?\{([^}]+)\}', r'\n### \1\n', result)
        result = re.sub(r'\\subsubsection\*?\{([^}]+)\}', r'\n#### \1\n', result)
        result = re.sub(r'\\paragraph\*?\{([^}]+)\}', r'\n**\1**\n', result)
        
        result = re.sub(r'\\textbf\{([^}]+)\}', r'**\1**', result)
        result = re.sub(r'\\textit\{([^}]+)\}', r'*\1*', result)
        result = re.sub(r'\\emph\{([^}]+)\}', r'*\1*', result)
        result = re.sub(r'\\underline\{([^}]+)\}', r'<u>\1</u>', result)
        
        result = re.sub(r'\\begin\{itemize\}', '\n', result)
        result = re.sub(r'\\end\{itemize\}', '\n', result)
        result = re.sub(r'\\begin\{enumerate\}', '\n', result)
        result = re.sub(r'\\end\{enumerate\}', '\n', result)
        result = re.sub(r'\\item\s+', '- ', result)
        
        result = re.sub(r'\\cite[pt]?\*?\{([^}]+)\}', r'[\1]', result)
        result = re.sub(r'\\ref\{([^}]+)\}', r'[\1]', result)
        result = re.sub(r'\\label\{([^}]+)\}', r'', result)
        
        result = re.sub(r'\\begin\{abstract\}', '\n**摘要:**\n', result)
        result = re.sub(r'\\end\{abstract\}', '\n', result)
        
        result = re.sub(r'\\title\{([^}]+)\}', '', result)
        result = re.sub(r'\\author\{([^}]+)\}', '', result)
        result = re.sub(r'\\begin\{document\}', '', result)
        result = re.sub(r'\\end\{document\}', '', result)
        
        result = re.sub(r'\\[a-zA-Z]+\*?\s*', '', result)
        result = re.sub(r'[{}]', '', result)
        
        result = re.sub(r'\n{3,}', '\n\n', result)
        
        lines = result.split('\n')
        cleaned_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith('\\'):
                cleaned_lines.append(line)
        result = '\n'.join(cleaned_lines)
        
        return result
    
    def _convert_math_to_markdown(self, content: str) -> str:
        """Convert LaTeX math environments to Markdown math syntax."""
        result = content
        
        for env in self.MATH_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_math_env(match):
                math_content = match.group(1).strip()
                return f'\n$$\n{math_content}\n$$\n'
            
            result = pattern.sub(replace_math_env, result)
        
        result = re.sub(r'\$\$', '\n$$\n', result)
        
        result = re.sub(r'\\\[(.*?)\\\]', r'\n$$\n\1\n$$\n', result, flags=re.DOTALL)
        
        result = re.sub(r'\$([^\$\n]+?)\$', r'$\1$', result)
        
        return result
    
    def _convert_figures_to_markdown(self, content: str) -> str:
        """Convert LaTeX figure environments to Markdown."""
        result = content
        
        for env in self.FIGURE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_figure_env(match):
                figure_content = match.group(1)
                
                caption_match = re.search(
                    r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                    figure_content,
                    re.DOTALL
                )
                caption = caption_match.group(1).strip() if caption_match else 'Figure'
                
                img_match = re.search(
                    r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}',
                    figure_content
                )
                img_path = img_match.group(1) if img_match else 'image.png'
                
                return f'\n![{caption}]({img_path})\n\n**图: {caption}**\n'
            
            result = pattern.sub(replace_figure_env, result)
        
        def replace_includegraphics(match):
            img_path = match.group(1)
            return f'\n![Figure]({img_path})\n'
        
        result = re.sub(
            r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}',
            replace_includegraphics,
            result
        )
        
        return result
    
    def _convert_tables_to_markdown(self, content: str) -> str:
        """Convert LaTeX table environments to Markdown."""
        result = content
        
        for env in self.TABLE_ENVIRONMENTS:
            pattern = re.compile(
                rf'\\begin\{{{re.escape(env)}\}}(.*?)\\end\{{{re.escape(env)}\}}',
                re.DOTALL
            )
            
            def replace_table_env(match):
                table_content = match.group(1)
                
                caption_match = re.search(
                    r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                    table_content,
                    re.DOTALL
                )
                caption = caption_match.group(1).strip() if caption_match else 'Table'
                
                tabular_match = re.search(
                    r'\\begin\{tabular\*?\}\{([^}]+)\}(.*?)\\end\{tabular\*?\}',
                    table_content,
                    re.DOTALL
                )
                
                if tabular_match:
                    col_spec = tabular_match.group(1)
                    tabular_content = tabular_match.group(2)
                    
                    rows = re.split(r'\\\\', tabular_content)
                    md_table = []
                    first_data_row = True
                    
                    for row in rows:
                        row = row.strip()
                        if not row or row.startswith('\\hline') or row.startswith('\\toprule') or row.startswith('\\midrule') or row.startswith('\\bottomrule'):
                            continue
                        
                        cells = re.split(r'&', row)
                        cells = [cell.strip() for cell in cells if cell.strip()]
                        
                        if cells:
                            md_table.append('| ' + ' | '.join(cells) + ' |')
                            
                            if first_data_row:
                                md_table.append('| ' + ' | '.join(['---'] * len(cells)) + ' |')
                                first_data_row = False
                    
                    if md_table:
                        return f'\n**表: {caption}**\n\n' + '\n'.join(md_table) + '\n'
                
                return f'\n**表: {caption}**\n\n[表格内容]\n'
            
            result = pattern.sub(replace_table_env, result)
        
        return result
