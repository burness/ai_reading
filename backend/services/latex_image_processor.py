"""
LaTeX Image Processor - 处理LaTeX源文件中的图片提取和转换
"""

import os
import re
import shutil
import logging
import subprocess
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ImageInfo:
    """图片信息数据结构"""
    original_path: str
    original_name: str
    converted_path: Optional[str]
    figure_number: int
    subfigure: Optional[str]
    caption: Optional[str]
    label: Optional[str]
    width: Optional[str]
    height: Optional[str]


@dataclass
class FigureInfo:
    """图表环境信息"""
    figure_number: int
    label: Optional[str]
    caption: Optional[str]
    images: List[ImageInfo]
    position: str
    environment: str


class LatexImageProcessor:
    """处理LaTeX源文件中的图片"""
    
    SUPPORTED_FORMATS = ['.png', '.jpg', '.jpeg', '.pdf', '.eps', '.svg', '.gif', '.bmp']
    VECTOR_FORMATS = ['.pdf', '.eps', '.svg']
    
    def __init__(self, dpi: int = 150):
        self.dpi = dpi
        self.image_counter = 0
        self.figure_counter = 0
    
    def process_all_images(
        self,
        latex_dir: str,
        arxiv_id: str,
        figures_data: List[Dict],
        output_base_dir: str = None
    ) -> Dict[str, str]:
        """
        处理所有LaTeX图片
        
        Args:
            latex_dir: LaTeX源文件目录
            arxiv_id: arXiv论文ID
            figures_data: 解析出的figure信息列表
            output_base_dir: 输出基础目录
            
        Returns:
            图片路径映射: {原始路径: 转换后路径}
        """
        if output_base_dir is None:
            from config import Config
            output_base_dir = Config.PAPERS_DIR
        
        # 创建图片输出目录
        images_dir = Path(output_base_dir) / arxiv_id / 'images'
        images_dir.mkdir(parents=True, exist_ok=True)
        
        image_map = {}
        self.figure_counter = 0
        
        # 处理每个figure环境
        for figure_data in figures_data:
            self.figure_counter += 1
            figure_images = self._process_figure(
                latex_dir=latex_dir,
                figure_data=figure_data,
                images_dir=images_dir,
                arxiv_id=arxiv_id,
                figure_number=self.figure_counter
            )
            
            # 更新映射
            for img_info in figure_images:
                if img_info.converted_path:
                    image_map[img_info.original_path] = img_info.converted_path
        
        # 处理独立的 \includegraphics（不在figure环境中）
        standalone_images = self._process_standalone_images(
            latex_dir=latex_dir,
            images_dir=images_dir,
            arxiv_id=arxiv_id,
            existing_map=image_map
        )
        image_map.update(standalone_images)
        
        logger.info(f"Processed {len(image_map)} images for {arxiv_id}")
        return image_map
    
    def _process_figure(
        self,
        latex_dir: str,
        figure_data: Dict,
        images_dir: Path,
        arxiv_id: str,
        figure_number: int
    ) -> List[ImageInfo]:
        """处理单个figure环境"""
        processed_images = []
        subfig_counter = 0
        
        images = figure_data.get('images', [])
        caption = figure_data.get('caption', '')
        label = figure_data.get('label', '')
        
        for img_data in images:
            subfig_counter += 1
            original_path = img_data.get('path', '')
            
            if not original_path:
                continue
            
            # 查找实际文件
            actual_path = self._find_image_file(latex_dir, original_path)
            
            if not actual_path:
                logger.warning(f"Image not found: {original_path}")
                continue
            
            # 生成输出文件名
            if len(images) > 1:
                output_name = f"{arxiv_id}_fig{figure_number}_{chr(96 + subfig_counter)}.png"
                subfig_label = chr(96 + subfig_counter)  # a, b, c...
            else:
                output_name = f"{arxiv_id}_fig{figure_number}.png"
                subfig_label = None
            
            output_path = images_dir / output_name
            
            # 转换图片
            converted_path = self._convert_image(
                input_path=actual_path,
                output_path=output_path
            )
            
            if converted_path:
                rel_path = f"data/papers/{arxiv_id}/images/{output_name}"
                
                img_info = ImageInfo(
                    original_path=original_path,
                    original_name=Path(actual_path).name,
                    converted_path=rel_path,
                    figure_number=figure_number,
                    subfigure=subfig_label,
                    caption=caption if subfig_label is None else None,
                    label=label,
                    width=img_data.get('width'),
                    height=img_data.get('height')
                )
                processed_images.append(img_info)
        
        return processed_images
    
    def _process_standalone_images(
        self,
        latex_dir: str,
        images_dir: Path,
        arxiv_id: str,
        existing_map: Dict[str, str]
    ) -> Dict[str, str]:
        """处理独立的includegraphics命令"""
        standalone_map = {}
        
        # 查找所有图片文件
        latex_path = Path(latex_dir)
        for ext in self.SUPPORTED_FORMATS:
            for img_file in latex_path.rglob(f'*{ext}'):
                rel_path = str(img_file.relative_to(latex_path))
                
                # 跳过已处理的
                if rel_path in existing_map:
                    continue
                
                self.figure_counter += 1
                output_name = f"{arxiv_id}_fig{self.figure_counter}.png"
                output_path = images_dir / output_name
                
                converted_path = self._convert_image(img_file, output_path)
                
                if converted_path:
                    rel_output = f"data/papers/{arxiv_id}/images/{output_name}"
                    standalone_map[rel_path] = rel_output
        
        return standalone_map
    
    def _find_image_file(self, latex_dir: str, image_path: str) -> Optional[str]:
        """查找图片文件的实际路径"""
        latex_path = Path(latex_dir)
        
        # 尝试直接路径
        direct_path = latex_path / image_path
        if direct_path.exists():
            return str(direct_path)
        
        # 尝试添加扩展名
        for ext in self.SUPPORTED_FORMATS:
            path_with_ext = latex_path / f"{image_path}{ext}"
            if path_with_ext.exists():
                return str(path_with_ext)
        
        # 在子目录中搜索
        for ext in self.SUPPORTED_FORMATS:
            matches = list(latex_path.rglob(f"{Path(image_path).name}{ext}"))
            if matches:
                return str(matches[0])
        
        return None
    
    def _convert_image(self, input_path: Path, output_path: Path) -> Optional[str]:
        """转换图片为PNG格式"""
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            # 如果已经是PNG/JPG，直接复制
            if input_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.bmp']:
                shutil.copy(input_path, output_path)
                return str(output_path)
            
            # 转换矢量图
            if input_path.suffix.lower() in ['.pdf', '.eps']:
                return self._convert_vector_to_png(input_path, output_path)
            
            # 转换SVG
            if input_path.suffix.lower() == '.svg':
                return self._convert_svg_to_png(input_path, output_path)
            
            # 其他格式尝试复制
            shutil.copy(input_path, output_path.with_suffix(input_path.suffix))
            return str(output_path.with_suffix(input_path.suffix))
            
        except Exception as e:
            logger.error(f"Failed to convert image {input_path}: {e}")
            return None
    
    def _convert_vector_to_png(self, input_path: Path, output_path: Path) -> Optional[str]:
        """将PDF/EPS转换为PNG"""
        try:
            # 方法1: 使用pdftoppm (poppler-utils)
            try:
                temp_prefix = output_path.with_suffix('')
                subprocess.run([
                    'pdftoppm', '-png', '-r', str(self.dpi),
                    '-singlefile',
                    str(input_path), str(temp_prefix)
                ], check=True, capture_output=True, timeout=30)
                
                # pdftoppm会添加 -1.png 后缀
                generated_file = Path(f"{temp_prefix}-1.png")
                if generated_file.exists():
                    generated_file.rename(output_path)
                    return str(output_path)
                    
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            # 方法2: 使用ImageMagick
            try:
                subprocess.run([
                    'convert', '-density', str(self.dpi),
                    str(input_path), str(output_path)
                ], check=True, capture_output=True, timeout=30)
                return str(output_path)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            # 方法3: 使用PyMuPDF
            try:
                import fitz
                doc = fitz.open(input_path)
                page = doc[0]
                
                # 计算缩放比例
                zoom = self.dpi / 72
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                pix.save(output_path)
                doc.close()
                return str(output_path)
            except Exception as e:
                logger.warning(f"PyMuPDF conversion failed: {e}")
            
            # Fallback: 复制原文件
            shutil.copy(input_path, output_path.with_suffix(input_path.suffix))
            return str(output_path.with_suffix(input_path.suffix))
            
        except Exception as e:
            logger.error(f"Vector conversion failed for {input_path}: {e}")
            return None
    
    def _convert_svg_to_png(self, input_path: Path, output_path: Path) -> Optional[str]:
        """将SVG转换为PNG"""
        try:
            # 方法1: 使用Inkscape
            try:
                subprocess.run([
                    'inkscape', str(input_path),
                    '--export-filename', str(output_path),
                    '--export-dpi', str(self.dpi)
                ], check=True, capture_output=True, timeout=30)
                return str(output_path)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            # 方法2: 使用ImageMagick
            try:
                subprocess.run([
                    'convert', '-density', str(self.dpi),
                    str(input_path), str(output_path)
                ], check=True, capture_output=True, timeout=30)
                return str(output_path)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            # Fallback: 复制原文件
            shutil.copy(input_path, output_path.with_suffix('.svg'))
            return str(output_path.with_suffix('.svg'))
            
        except Exception as e:
            logger.error(f"SVG conversion failed for {input_path}: {e}")
            return None
    
    def extract_figure_captions(self, content: str) -> List[Dict]:
        """提取所有figure环境的标题信息"""
        figures = []
        figure_pattern = re.compile(
            r'\\begin\{(figure|figure\*)\}(.*?)\\end\{\1\}',
            re.DOTALL
        )
        
        for match in figure_pattern.finditer(content):
            env_content = match.group(2)
            
            # 提取caption
            caption_match = re.search(
                r'\\caption(?:\[[^\]]*\])?\{([^}]+)\}',
                env_content,
                re.DOTALL
            )
            caption = caption_match.group(1).strip() if caption_match else None
            
            # 提取label
            label_match = re.search(r'\\label\{([^}]+)\}', env_content)
            label = label_match.group(1) if label_match else None
            
            # 提取所有includegraphics
            images = []
            for img_match in re.finditer(
                r'\\includegraphics\s*(?:\[([^\]]*)\])?\s*\{([^}]+)\}',
                env_content
            ):
                options = img_match.group(1) or ''
                path = img_match.group(2)
                
                width_match = re.search(r'width=([^\s,]+)', options)
                height_match = re.search(r'height=([^\s,]+)', options)
                
                images.append({
                    'path': path,
                    'options': options,
                    'width': width_match.group(1) if width_match else None,
                    'height': height_match.group(1) if height_match else None
                })
            
            figures.append({
                'caption': caption,
                'label': label,
                'images': images,
                'environment': match.group(1)
            })
        
        return figures


class LatexTableProcessor:
    """处理LaTeX表格"""
    
    def convert_tables_to_markdown(self, tables_data: List[Dict]) -> List[Dict]:
        """将表格数据转换为Markdown格式"""
        markdown_tables = []
        
        for i, table_data in enumerate(tables_data, 1):
            md_table = self._convert_single_table(table_data, i)
            if md_table:
                markdown_tables.append(md_table)
        
        return markdown_tables
    
    def _convert_single_table(self, table_data: Dict, table_number: int) -> Optional[Dict]:
        """转换单个表格"""
        content = table_data.get('full_content', '')
        caption = table_data.get('caption', '')
        label = table_data.get('label', '')
        
        # 提取tabular内容
        tabular_match = re.search(
            r'\\begin\{tabular\*?\}([^\}]*)\}(.*?)\\end\{tabular\*?\}',
            content,
            re.DOTALL
        )
        
        if not tabular_match:
            return None
        
        column_spec = tabular_match.group(1)
        tabular_content = tabular_match.group(2)
        
        # 解析表格内容
        rows = self._parse_tabular_content(tabular_content)
        
        if not rows:
            return None
        
        # 生成Markdown
        md_lines = []
        
        # 表头
        if rows:
            md_lines.append('| ' + ' | '.join(rows[0]) + ' |')
            md_lines.append('| ' + ' | '.join(['---'] * len(rows[0])) + ' |')
        
        # 数据行
        for row in rows[1:]:
            md_lines.append('| ' + ' | '.join(row) + ' |')
        
        return {
            'number': table_number,
            'caption': caption,
            'label': label,
            'markdown': '\n'.join(md_lines),
            'rows': rows
        }
    
    def _parse_tabular_content(self, content: str) -> List[List[str]]:
        """解析tabular环境内容"""
        rows = []
        
        # 移除LaTeX命令
        content = re.sub(r'\\hline', '', content)
        content = re.sub(r'\\cline\{[^}]+\}', '', content)
        content = re.sub(r'\\multicolumn\{[^}]+\}\{[^}]+\}\{([^}]+)\}', r'\1', content)
        content = re.sub(r'\\multirow\{[^}]+\}\{[^}]+\}\{([^}]+)\}', r'\1', content)
        
        # 分割行
        raw_rows = content.split('\\\\')
        
        for raw_row in raw_rows:
            raw_row = raw_row.strip()
            if not raw_row:
                continue
            
            # 分割列
            cells = [cell.strip() for cell in raw_row.split('&')]
            cells = [self._clean_cell_content(cell) for cell in cells]
            
            if cells and any(cells):
                rows.append(cells)
        
        return rows
    
    def _clean_cell_content(self, cell: str) -> str:
        """清理单元格内容"""
        # 移除LaTeX格式命令
        cell = re.sub(r'\\textbf\{([^}]+)\}', r'**\1**', cell)
        cell = re.sub(r'\\textit\{([^}]+)\}', r'*\1*', cell)
        cell = re.sub(r'\\emph\{([^}]+)\}', r'*\1*', cell)
        
        # 移除剩余LaTeX命令
        cell = re.sub(r'\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?', '', cell)
        
        # 清理空白
        cell = cell.strip()
        
        return cell if cell else ' '
