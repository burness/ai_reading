import os
import re
import fitz
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import hashlib


class PDFService:
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            from config import Config
            self.data_dir = Config.DATA_DIR
        else:
            self.data_dir = data_dir
        
        self.images_dir = os.path.join(self.data_dir, 'images')
        os.makedirs(self.images_dir, exist_ok=True)
    
    def parse_pdf(self, pdf_path: str) -> Dict:
        doc = fitz.open(pdf_path)
        
        metadata = self._extract_metadata(doc)
        content = []
        images_info = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_content = self._parse_page(page, page_num, images_info)
            content.append(page_content)
        
        doc.close()
        
        return {
            'metadata': metadata,
            'content': content,
            'images': images_info,
            'total_pages': len(content)
        }
    
    def _extract_metadata(self, doc: fitz.Document) -> Dict:
        metadata = doc.metadata
        return {
            'title': metadata.get('title', ''),
            'author': metadata.get('author', ''),
            'subject': metadata.get('subject', ''),
            'keywords': metadata.get('keywords', ''),
            'creator': metadata.get('creator', ''),
            'producer': metadata.get('producer', ''),
            'creation_date': metadata.get('creationDate', ''),
            'modification_date': metadata.get('modDate', ''),
            'page_count': len(doc)
        }
    
    def _parse_page(self, page: fitz.Page, page_num: int, images_info: List) -> Dict:
        text_dict = page.get_text("dict")
        
        blocks = []
        for block in text_dict.get('blocks', []):
            if block.get('type') == 0:
                block_content = self._parse_text_block(block)
                if block_content:
                    blocks.append(block_content)
            elif block.get('type') == 1:
                image_info = self._extract_image(page, block, page_num, images_info)
                if image_info:
                    blocks.append({
                        'type': 'image',
                        'image_path': image_info['relative_path']
                    })
        
        return {
            'page_number': page_num + 1,
            'blocks': blocks
        }
    
    def _parse_text_block(self, block: Dict) -> Optional[Dict]:
        lines = block.get('lines', [])
        if not lines:
            return None
        
        text_parts = []
        for line in lines:
            line_text = ''
            for span in line.get('spans', []):
                text = span.get('text', '')
                font_size = span.get('size', 12)
                font_flags = span.get('flags', 0)
                
                is_bold = font_flags & 16
                is_italic = font_flags & 2
                
                if is_bold and is_italic:
                    text = f'***{text}***'
                elif is_bold:
                    text = f'**{text}**'
                elif is_italic:
                    text = f'*{text}*'
                
                line_text += text
            text_parts.append(line_text)
        
        full_text = ' '.join(text_parts)
        
        if not full_text.strip():
            return None
        
        block_type = self._detect_block_type(block, full_text)
        
        return {
            'type': block_type,
            'text': full_text,
            'font_size': lines[0]['spans'][0].get('size', 12) if lines and lines[0].get('spans') else 12
        }
    
    def _detect_block_type(self, block: Dict, text: str) -> str:
        lines = block.get('lines', [])
        if not lines:
            return 'paragraph'
        
        first_span = lines[0]['spans'][0] if lines[0].get('spans') else None
        if not first_span:
            return 'paragraph'
        
        font_size = first_span.get('size', 12)
        font_flags = first_span.get('flags', 0)
        is_bold = font_flags & 16
        
        if font_size >= 18:
            return 'title'
        elif font_size >= 14 and is_bold:
            return 'heading'
        elif text.strip().startswith(('*', '-', '•', '·', '○', '●')):
            return 'list_item'
        elif re.match(r'^\d+\.', text.strip()):
            return 'numbered_list'
        else:
            return 'paragraph'
    
    def _extract_image(self, page: fitz.Page, block: Dict, page_num: int, images_info: List) -> Optional[Dict]:
        try:
            xref = block.get('image')
            if not xref:
                return None
            
            base_image = page.parent.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            
            if image_ext.lower() not in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                image_ext = 'png'
            
            image_hash = hashlib.md5(image_bytes).hexdigest()[:12]
            image_filename = f"page{page_num + 1}_{image_hash}.{image_ext}"
            image_path = os.path.join(self.images_dir, image_filename)
            
            with open(image_path, 'wb') as img_file:
                img_file.write(image_bytes)
            
            relative_path = os.path.join('data', 'images', image_filename)
            
            image_info = {
                'filename': image_filename,
                'absolute_path': image_path,
                'relative_path': relative_path,
                'page_number': page_num + 1,
                'size': len(image_bytes)
            }
            
            images_info.append(image_info)
            return image_info
            
        except Exception as e:
            print(f"Error extracting image: {e}")
            return None
    
    def convert_to_markdown(self, pdf_path: str, output_path: str = None) -> Tuple[str, List[str]]:
        parsed_data = self.parse_pdf(pdf_path)
        
        markdown_lines = []
        created_files = []
        
        title = parsed_data['metadata'].get('title', '')
        if title:
            markdown_lines.append(f"# {title}\n")
        
        author = parsed_data['metadata'].get('author', '')
        if author:
            markdown_lines.append(f"**作者:** {author}\n")
        
        markdown_lines.append("\n---\n")
        
        for page in parsed_data['content']:
            markdown_lines.append(f"\n## 第 {page['page_number']} 页\n")
            
            for block in page['blocks']:
                if block['type'] == 'title':
                    markdown_lines.append(f"\n### {block['text']}\n")
                elif block['type'] == 'heading':
                    markdown_lines.append(f"\n#### {block['text']}\n")
                elif block['type'] == 'list_item':
                    markdown_lines.append(f"- {block['text']}\n")
                elif block['type'] == 'numbered_list':
                    markdown_lines.append(f"{block['text']}\n")
                elif block['type'] == 'image':
                    markdown_lines.append(f"\n![Image]({block['image_path']})\n")
                else:
                    processed_text = self._process_text_formatting(block['text'])
                    markdown_lines.append(f"\n{processed_text}\n")
        
        markdown_content = '\n'.join(markdown_lines)
        
        if output_path is None:
            pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
            output_path = os.path.join(self.data_dir, f"{pdf_name}.md")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        created_files.append(output_path)
        created_files.extend([img['absolute_path'] for img in parsed_data['images']])
        
        return output_path, created_files
    
    def _process_text_formatting(self, text: str) -> str:
        text = self._process_math_formulas(text)
        text = self._process_special_chars(text)
        return text
    
    def _process_math_formulas(self, text: str) -> str:
        display_math_pattern = r'\$\$(.*?)\$\$'
        text = re.sub(display_math_pattern, r'$$\1$$', text, flags=re.DOTALL)
        
        inline_math_pattern = r'\$(?!\s)(.*?)(?<!\s)\$'
        text = re.sub(inline_math_pattern, r'$\1$', text)
        
        latex_pattern = r'\\begin\{(equation|align|gather)\}(.*?)\\end\{\1\}'
        text = re.sub(latex_pattern, r'$$\2$$', text, flags=re.DOTALL)
        
        return text
    
    def _process_special_chars(self, text: str) -> str:
        text = text.replace('ﬁ', 'fi')
        text = text.replace('ﬂ', 'fl')
        text = text.replace('ﬀ', 'ff')
        text = text.replace('ﬃ', 'ffi')
        text = text.replace('ﬄ', 'ffl')
        
        return text
    
    def extract_images(self, pdf_path: str) -> List[str]:
        doc = fitz.open(pdf_path)
        image_paths = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]
                    
                    if image_ext.lower() not in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                        image_ext = 'png'
                    
                    image_hash = hashlib.md5(image_bytes).hexdigest()[:12]
                    image_filename = f"page{page_num + 1}_img{img_index + 1}_{image_hash}.{image_ext}"
                    image_path = os.path.join(self.images_dir, image_filename)
                    
                    with open(image_path, 'wb') as img_file:
                        img_file.write(image_bytes)
                    
                    image_paths.append(image_path)
                    
                except Exception as e:
                    print(f"Error extracting image {img_index} from page {page_num + 1}: {e}")
        
        doc.close()
        return image_paths
    
    def extract_tables(self, pdf_path: str) -> List[Dict]:
        doc = fitz.open(pdf_path)
        tables = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            tables_on_page = page.find_tables()
            
            for table_index, table in enumerate(tables_on_page):
                try:
                    table_data = table.extract()
                    
                    if table_data and len(table_data) > 0:
                        markdown_table = self._convert_table_to_markdown(table_data)
                        tables.append({
                            'page_number': page_num + 1,
                            'table_index': table_index + 1,
                            'data': table_data,
                            'markdown': markdown_table
                        })
                except Exception as e:
                    print(f"Error extracting table {table_index} from page {page_num + 1}: {e}")
        
        doc.close()
        return tables
    
    def _convert_table_to_markdown(self, table_data: List[List[str]]) -> str:
        if not table_data:
            return ''
        
        markdown_lines = []
        
        header = table_data[0]
        markdown_lines.append('| ' + ' | '.join(str(cell) if cell else ' ' for cell in header) + ' |')
        markdown_lines.append('| ' + ' | '.join(['---'] * len(header)) + ' |')
        
        for row in table_data[1:]:
            markdown_lines.append('| ' + ' | '.join(str(cell) if cell else ' ' for cell in row) + ' |')
        
        return '\n'.join(markdown_lines)
    
    def convert_to_markdown_with_tables(self, pdf_path: str, output_path: str = None) -> Tuple[str, List[str]]:
        parsed_data = self.parse_pdf(pdf_path)
        tables = self.extract_tables(pdf_path)
        
        markdown_lines = []
        created_files = []
        
        title = parsed_data['metadata'].get('title', '')
        if title:
            markdown_lines.append(f"# {title}\n")
        
        author = parsed_data['metadata'].get('author', '')
        if author:
            markdown_lines.append(f"**作者:** {author}\n")
        
        markdown_lines.append("\n---\n")
        
        table_dict = {}
        for table in tables:
            page_num = table['page_number']
            if page_num not in table_dict:
                table_dict[page_num] = []
            table_dict[page_num].append(table)
        
        for page in parsed_data['content']:
            markdown_lines.append(f"\n## 第 {page['page_number']} 页\n")
            
            for block in page['blocks']:
                if block['type'] == 'title':
                    markdown_lines.append(f"\n### {block['text']}\n")
                elif block['type'] == 'heading':
                    markdown_lines.append(f"\n#### {block['text']}\n")
                elif block['type'] == 'list_item':
                    markdown_lines.append(f"- {block['text']}\n")
                elif block['type'] == 'numbered_list':
                    markdown_lines.append(f"{block['text']}\n")
                elif block['type'] == 'image':
                    markdown_lines.append(f"\n![Image]({block['image_path']})\n")
                else:
                    processed_text = self._process_text_formatting(block['text'])
                    markdown_lines.append(f"\n{processed_text}\n")
            
            if page['page_number'] in table_dict:
                for table in table_dict[page['page_number']]:
                    markdown_lines.append(f"\n**表格 {table['table_index']}:**\n")
                    markdown_lines.append(table['markdown'] + '\n')
        
        markdown_content = '\n'.join(markdown_lines)
        
        if output_path is None:
            pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
            output_path = os.path.join(self.data_dir, f"{pdf_name}.md")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        created_files.append(output_path)
        created_files.extend([img['absolute_path'] for img in parsed_data['images']])
        
        return output_path, created_files
    
    def get_page_count(self, pdf_path: str) -> int:
        doc = fitz.open(pdf_path)
        page_count = len(doc)
        doc.close()
        return page_count
    
    def extract_text_only(self, pdf_path: str) -> str:
        doc = fitz.open(pdf_path)
        text_content = []
        
        for page in doc:
            text_content.append(page.get_text())
        
        doc.close()
        return '\n'.join(text_content)
