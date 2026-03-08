import os
import json
import hashlib
import time
import logging
from typing import Dict, List, Optional, Callable
import openai

logger = logging.getLogger(__name__)


class SummaryCache:
    """Simple file-based cache for summaries"""
    
    def __init__(self, cache_file: str = None):
        if cache_file is None:
            data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data')
            os.makedirs(data_dir, exist_ok=True)
            cache_file = os.path.join(data_dir, 'summary_cache.json')
        self.cache_file = cache_file
        self.cache = self._load_cache()
    
    def _load_cache(self) -> Dict:
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}
    
    def _save_cache(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save cache: {e}")
    
    def _generate_key(self, text: str, summary_type: str, language: str = 'zh') -> str:
        content = f"{summary_type}:{language}:{text[:1000]}"  # Use first 1000 chars for cache key, include language
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def get(self, text: str, summary_type: str, language: str = 'zh') -> Optional[str]:
        key = self._generate_key(text, summary_type, language)
        return self.cache.get(key)
    
    def set(self, text: str, summary_type: str, summary: str, language: str = 'zh'):
        key = self._generate_key(text, summary_type, language)
        self.cache[key] = summary
        self._save_cache()
    
    def clear(self):
        self.cache = {}
        self._save_cache()


class SummaryProgress:
    def __init__(self, total_segments: int = 0):
        self.total_segments = total_segments
        self.completed_segments = 0
        self.current_segment = 0
        self.start_time = time.time()
        self.errors = []
    
    def update(self, completed: int = None, current: int = None):
        if completed is not None:
            self.completed_segments = completed
        if current is not None:
            self.current_segment = current
    
    def add_error(self, error: str):
        self.errors.append({
            'segment': self.current_segment,
            'error': error,
            'timestamp': time.time()
        })
    
    def get_progress(self) -> Dict:
        elapsed_time = time.time() - self.start_time
        progress_percent = (self.completed_segments / self.total_segments * 100) if self.total_segments > 0 else 0
        
        avg_time_per_segment = elapsed_time / self.completed_segments if self.completed_segments > 0 else 0
        remaining_segments = self.total_segments - self.completed_segments
        estimated_remaining_time = avg_time_per_segment * remaining_segments
        
        return {
            'total_segments': self.total_segments,
            'completed_segments': self.completed_segments,
            'current_segment': self.current_segment,
            'progress_percent': round(progress_percent, 2),
            'elapsed_time': round(elapsed_time, 2),
            'estimated_remaining_time': round(estimated_remaining_time, 2),
            'errors_count': len(self.errors)
        }


class SummaryService:
    MAX_TOKENS_PER_SEGMENT = 3000
    MAX_RETRIES = 3
    RETRY_DELAY = 2

    def __init__(self, api_key: str = None, model: str = None, base_url: str = None):
        self.api_key = api_key
        self.model = model or 'gpt-3.5-turbo'
        self.base_url = base_url
        
        # Initialize OpenAI client
        client_kwargs = {'api_key': self.api_key}
        if self.base_url:
            client_kwargs['base_url'] = self.base_url
        
        self.client = openai.OpenAI(**client_kwargs)
        self.cache = SummaryCache()
        self.progress = SummaryProgress()

    def _split_text_into_segments(self, text: str) -> List[str]:
        """Split text into manageable segments for processing"""
        # Simple splitting by paragraphs first
        paragraphs = text.split('\n\n')
        
        segments = []
        current_segment = []
        current_length = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            para_length = len(para)
            
            # If adding this paragraph would exceed the limit, start a new segment
            if current_length + para_length > self.MAX_TOKENS_PER_SEGMENT and current_segment:
                segments.append('\n\n'.join(current_segment))
                current_segment = [para]
                current_length = para_length
            else:
                current_segment.append(para)
                current_length += para_length
        
        # Don't forget the last segment
        if current_segment:
            segments.append('\n\n'.join(current_segment))
        
        # If no segments were created (e.g., very short text), create one segment
        if not segments and text.strip():
            segments = [text.strip()]
        
        return segments

    def _preprocess_text(self, text: str) -> str:
        """Preprocess text before summarization"""
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove very short lines (likely headers/footers)
        lines = text.split('\n')
        filtered_lines = [line for line in lines if len(line.strip()) > 10]
        
        return '\n'.join(filtered_lines)

    def _postprocess_summary(self, summary: str) -> str:
        """Postprocess the generated summary"""
        # Clean up the summary
        summary = summary.strip()
        
        # Remove any markdown code block markers if present
        if summary.startswith('```') and summary.endswith('```'):
            lines = summary.split('\n')
            if len(lines) > 2:
                summary = '\n'.join(lines[1:-1])
        
        return summary

    def _protect_content(self, text: str) -> tuple:
        """Protect special content like math formulas, code blocks, etc."""
        protected_segments = []
        
        # Protect LaTeX math expressions
        import re
        
        # Protect inline math: $...$
        def protect_inline_math(match):
            protected_segments.append(match.group(0))
            return f"<<PROTECTED_{len(protected_segments)-1}>>"
        
        # Protect display math: $$...$$
        def protect_display_math(match):
            protected_segments.append(match.group(0))
            return f"<<PROTECTED_{len(protected_segments)-1}>>"
        
        # Protect code blocks
        def protect_code_block(match):
            protected_segments.append(match.group(0))
            return f"<<PROTECTED_{len(protected_segments)-1}>>"
        
        # Apply protections
        text = re.sub(r'\$\$[^$]+\$\$', protect_display_math, text)
        text = re.sub(r'\$[^$]+\$', protect_inline_math, text)
        text = re.sub(r'```[\s\S]*?```', protect_code_block, text)
        
        return text, protected_segments

    def _restore_content(self, text: str, protected_segments: List[str]) -> str:
        """Restore protected content after processing"""
        import re
        
        def restore_segment(match):
            index = int(match.group(1))
            if 0 <= index < len(protected_segments):
                return protected_segments[index]
            return match.group(0)
        
        return re.sub(r'<<PROTECTED_(\d+)>>', restore_segment, text)

    def _generate_summary(self, text: str, summary_type: str = 'comprehensive', language: str = 'zh') -> str:
        logger.info(f"_generate_summary called with language: {language}, summary_type: {summary_type}")
        
        # Define summary prompts based on type and language
        prompts = {
            'comprehensive': {
                'en': """You are an expert in academic paper summarization. Create a comprehensive summary of the following research paper. Include:
1. Main research question and motivation
2. Key methods and approaches
3. Important findings and results
4. Conclusion and implications
5. Significance of the work

Make the summary thorough but concise, highlighting the most important points of the paper.""",
                'zh': """请使用中文回答。你是学术论文总结专家。请为以下研究论文创建一个全面的中文总结，包括：
1. 主要研究问题和动机
2. 关键方法和途径
3. 重要发现和结果
4. 结论和影响
5. 工作的意义

注意：必须使用中文输出总结内容。使总结全面但简洁，突出论文的最重要要点。"""
            },
            'abstract': {
                'en': """You are an expert in academic writing. Create a concise abstract for the following research paper. The abstract should:
1. State the problem being addressed
2. Describe the methodology used
3. Summarize the key findings
4. Mention the significance of the work

Keep it to 150-200 words, following standard academic abstract format.""",
                'zh': """请使用中文回答。你是学术写作专家。请为以下研究论文创建一个简洁的中文摘要，摘要应包括：
1. 说明所解决的问题
2. 描述使用的方法
3. 总结关键发现
4. 提及工作的意义

注意：必须使用中文输出摘要内容。保持在150-200字，遵循标准学术摘要格式。"""
            },
            'executive': {
                'en': """You are a research analyst. Create an executive summary of the following paper for non-technical stakeholders. Focus on:
1. The problem and its importance
2. What was done and why
3. The main results in plain language
4. How this work impacts the field or industry
5. Potential applications or next steps

Keep it accessible and free of technical jargon.""",
                'zh': """请使用中文回答。你是研究分析师。请为非技术利益相关者创建以下论文的中文执行摘要，重点关注：
1. 问题及其重要性
2. 做了什么及其原因
3. 用通俗语言表达的主要结果
4. 这项工作如何影响该领域或行业
5. 潜在应用或后续步骤

注意：必须使用中文输出摘要内容。保持通俗易懂，避免技术术语。"""
            },
            'technical': {
                'en': """You are a technical reviewer. Create a detailed technical summary of the following paper. Include:
1. Technical problem formulation
2. Methodology and algorithms in detail
3. Experimental setup and evaluation metrics
4. Technical results and analysis
5. Limitations and technical challenges
6. Technical innovations and contributions

Assume the reader has technical expertise in the field.""",
                'zh': """请使用中文回答。你是技术评审员。请创建以下论文的详细中文技术总结，包括：
1. 技术问题的表述
2. 详细的方法和算法
3. 实验设置和评估指标
4. 技术结果和分析
5. 局限性和技术挑战
6. 技术创新和贡献

注意：必须使用中文输出总结内容。假设读者在该领域具有技术专业知识。"""
            }
        }

        system_prompt = prompts.get(summary_type, prompts['comprehensive']).get(language, prompts['comprehensive']['zh'])
        logger.info(f"Selected system_prompt language: {language}, prompt preview: {system_prompt[:100]}...")

        prompt = f"Summarize the following paper:\n\n{text}" if language == 'en' else f"请用中文总结以下论文：\n\n{text}"
        logger.info(f"User prompt language: {language}, prompt preview: {prompt[:100]}...")

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=2000
                )

                return response.choices[0].message.content.strip()

            except Exception as e:
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                else:
                    raise Exception(f"Summary generation failed after {self.MAX_RETRIES} attempts: {str(e)}")

        return ""
    
    def generate_summary(
        self,
        text: str,
        summary_type: str = 'comprehensive',
        language: str = 'zh',
        progress_callback: Callable[[Dict], None] = None
    ) -> Dict:
        logger.info(f"generate_summary called with language: {language}, summary_type: {summary_type}")
        
        if not text or not text.strip():
            return {
                'success': False,
                'error': 'Empty text provided',
                'summary': '',
                'segments_count': 0
            }
        
        # Check cache first (now includes language)
        cached_summary = self.cache.get(text, summary_type, language)
        if cached_summary:
            logger.info(f"Cache hit for language: {language}")
            return {
                'success': True,
                'summary': cached_summary,
                'summary_type': summary_type,
                'segments_count': 1,
                'cached': True,
                'language': language
            }
        
        segments = self._split_text_into_segments(text)
        
        self.progress = SummaryProgress(total_segments=len(segments))
        
        # For summarization, we need the full context, so we'll use the first segment
        # or combine segments if needed (but be mindful of token limits)
        
        # For longer papers, we'll use the first few segments that fit within token limits
        max_input_tokens = 15000  # Adjust based on model capacity
        combined_text = ""
        for segment in segments:
            if len(combined_text) + len(segment) < max_input_tokens:
                combined_text += "\n\n" + segment
            else:
                break
        
        if not combined_text:
            combined_text = text[:max_input_tokens]
        
        self.progress.update(current=1)
        
        if progress_callback:
            progress_info = self.progress.get_progress()
            progress_callback(progress_info)
        
        try:
            summary = self._generate_summary(combined_text, summary_type, language)
            self.cache.set(text, summary_type, summary, language)
        except Exception as e:
            self.progress.add_error(str(e))
            summary = f"[Summary Error: {str(e)}]"
        
        self.progress.update(completed=1)
        
        result = {
            'success': len(self.progress.errors) == 0,
            'summary': summary,
            'summary_type': summary_type,
            'segments_count': 1,
            'progress': self.progress.get_progress(),
            'errors': self.progress.errors if self.progress.errors else None,
            'language': language
        }
        
        if progress_callback:
            progress_callback(self.progress.get_progress())
        
        return result
    
    def get_supported_summary_types(self) -> List[Dict]:
        return [
            {'value': 'comprehensive', 'label': 'Comprehensive Summary', 'description': 'Detailed summary covering all key aspects'},
            {'value': 'abstract', 'label': 'Abstract', 'description': 'Concise 150-200 word abstract'},
            {'value': 'executive', 'label': 'Executive Summary', 'description': 'Non-technical summary for stakeholders'},
            {'value': 'technical', 'label': 'Technical Summary', 'description': 'Detailed technical analysis'}
        ]
    
    def clear_cache(self):
        self.cache.clear()
        return {'success': True, 'message': 'Cache cleared successfully'}
