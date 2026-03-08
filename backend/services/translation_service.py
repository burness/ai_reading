import os
import json
import hashlib
import time
import re
from typing import List, Dict, Optional, Callable
from openai import OpenAI
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config import Config


class TranslationCache:
    def __init__(self, cache_dir: str = None):
        self.cache_dir = cache_dir or os.path.join(Config.DATA_DIR, 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)
        self.cache_file = os.path.join(self.cache_dir, 'translation_cache.json')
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
    
    def _generate_key(self, text: str, source_lang: str, target_lang: str) -> str:
        content = f"{source_lang}:{target_lang}:{text}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def get(self, text: str, source_lang: str, target_lang: str) -> Optional[str]:
        key = self._generate_key(text, source_lang, target_lang)
        return self.cache.get(key)
    
    def set(self, text: str, source_lang: str, target_lang: str, translation: str):
        key = self._generate_key(text, source_lang, target_lang)
        self.cache[key] = translation
        self._save_cache()
    
    def clear(self):
        self.cache = {}
        self._save_cache()


class TranslationProgress:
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


class TranslationService:
    MAX_TOKENS_PER_SEGMENT = 3000
    MAX_RETRIES = 3
    RETRY_DELAY = 2

    def __init__(self, api_key: str = None, model: str = None, base_url: str = None):
        self.api_key = api_key or Config.OPENAI_API_KEY
        self.model = model or Config.OPENAI_MODEL
        self.base_url = base_url or Config.OPENAI_BASE_URL

        # Support empty API key for local LLM services (e.g., Ollama)
        # OpenAI client requires a non-empty api_key, use placeholder if empty
        effective_api_key = self.api_key if self.api_key else 'no-key-required'

        client_kwargs = {'api_key': effective_api_key}
        if self.base_url:
            client_kwargs['base_url'] = self.base_url

        self.client = OpenAI(**client_kwargs)
        self.cache = TranslationCache()
        self.progress = None
    
    def _detect_language(self, text: str) -> str:
        chinese_chars = sum(1 for char in text if '\u4e00' <= char <= '\u9fff')
        total_chars = len(text.strip())
        
        if total_chars == 0:
            return 'en'
        
        chinese_ratio = chinese_chars / total_chars
        return 'zh' if chinese_ratio > 0.3 else 'en'
    
    def _split_text_into_segments(self, text: str, max_tokens: int = None) -> List[str]:
        max_tokens = max_tokens or self.MAX_TOKENS_PER_SEGMENT

        # Protect LaTeX formulas and code blocks from being split
        protected_patterns = [
            (r'\$\$[\s\S]*?\$\$', 'DISPLAY_MATH'),      # Display math $$...$$
            (r'\$[^\$\n]+\$', 'INLINE_MATH'),           # Inline math $...$
            (r'\\begin\{[\w]+\}[\s\S]*?\\end\{[\w]+\}', 'LATEX_ENV'),  # LaTeX environments
            (r'```[\s\S]*?```', 'CODE_BLOCK'),          # Code blocks
            (r'`[^`]+`', 'INLINE_CODE'),                # Inline code
        ]

        # Replace protected content with placeholders
        protected_content = {}
        protected_text = text
        for pattern, placeholder_prefix in protected_patterns:
            matches = list(re.finditer(pattern, text))
            for i, match in enumerate(matches):
                placeholder = f"__{placeholder_prefix}_{i}__"
                protected_content[placeholder] = match.group()
                protected_text = protected_text.replace(match.group(), placeholder, 1)

        paragraphs = protected_text.split('\n\n')
        segments = []
        current_segment = ""

        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue

            estimated_tokens = len(current_segment + paragraph) // 4

            if estimated_tokens > max_tokens and current_segment:
                segments.append(current_segment.strip())
                current_segment = paragraph
            else:
                if current_segment:
                    current_segment += "\n\n" + paragraph
                else:
                    current_segment = paragraph

        if current_segment.strip():
            segments.append(current_segment.strip())

        # Restore protected content in segments
        restored_segments = []
        for segment in segments:
            restored_segment = segment
            for placeholder, content in protected_content.items():
                restored_segment = restored_segment.replace(placeholder, content)
            restored_segments.append(restored_segment)

        return restored_segments
    
    def _translate_segment(self, text: str, source_lang: str, target_lang: str) -> str:
        lang_map = {
            'zh': 'Chinese',
            'en': 'English'
        }

        source = lang_map.get(source_lang, source_lang)
        target = lang_map.get(target_lang, target_lang)

        # Enhanced prompt for academic paper translation
        system_prompt = """You are a professional academic paper translator. Follow these rules:
1. Translate the text accurately while preserving the academic tone
2. Keep all LaTeX formulas unchanged (e.g., $...$, $$...$$, \\begin{equation}...\\end{equation})
3. Keep all Markdown formatting unchanged (e.g., **bold**, *italic*, # headings, - lists)
4. Keep all image references unchanged (e.g., ![alt](path))
5. Keep all URLs and links unchanged
6. Keep all code blocks unchanged
7. Keep all citations and references unchanged (e.g., [1], (Author, Year))
8. Provide ONLY the translation, no explanations or notes"""

        prompt = f"Translate the following text from {source} to {target}:\n\n{text}"

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=4000
                )

                return response.choices[0].message.content.strip()

            except Exception as e:
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                else:
                    raise Exception(f"Translation failed after {self.MAX_RETRIES} attempts: {str(e)}")

        return ""
    
    def translate(
        self,
        text: str,
        source_lang: str = None,
        target_lang: str = None,
        progress_callback: Callable[[Dict], None] = None
    ) -> Dict:
        if not text or not text.strip():
            return {
                'success': False,
                'error': 'Empty text provided',
                'translation': '',
                'segments_count': 0
            }
        
        if source_lang is None:
            source_lang = self._detect_language(text)
        
        if target_lang is None:
            target_lang = 'zh' if source_lang == 'en' else 'en'
        
        if source_lang == target_lang:
            return {
                'success': True,
                'translation': text,
                'source_lang': source_lang,
                'target_lang': target_lang,
                'segments_count': 1,
                'cached_segments': 1
            }
        
        segments = self._split_text_into_segments(text)
        
        self.progress = TranslationProgress(total_segments=len(segments))
        
        translated_segments = []
        cached_count = 0
        
        for i, segment in enumerate(segments):
            self.progress.update(current=i + 1)
            
            if progress_callback:
                progress_info = self.progress.get_progress()
                progress_callback(progress_info)
            
            cached_translation = self.cache.get(segment, source_lang, target_lang)
            
            if cached_translation:
                translated_segments.append(cached_translation)
                cached_count += 1
            else:
                try:
                    translation = self._translate_segment(segment, source_lang, target_lang)
                    translated_segments.append(translation)
                    self.cache.set(segment, source_lang, target_lang, translation)
                except Exception as e:
                    self.progress.add_error(str(e))
                    translated_segments.append(f"[Translation Error: {str(e)}]")
            
            self.progress.update(completed=i + 1)
        
        final_translation = '\n\n'.join(translated_segments)
        
        result = {
            'success': len(self.progress.errors) == 0,
            'translation': final_translation,
            'source_lang': source_lang,
            'target_lang': target_lang,
            'segments_count': len(segments),
            'cached_segments': cached_count,
            'progress': self.progress.get_progress(),
            'errors': self.progress.errors if self.progress.errors else None
        }
        
        if progress_callback:
            progress_callback(self.progress.get_progress())
        
        return result
    
    def translate_batch(
        self,
        texts: List[str],
        source_lang: str = None,
        target_lang: str = None,
        progress_callback: Callable[[Dict], None] = None
    ) -> List[Dict]:
        results = []
        total_texts = len(texts)
        
        for i, text in enumerate(texts):
            def batch_progress_callback(progress_info):
                if progress_callback:
                    progress_info['batch_index'] = i
                    progress_info['batch_total'] = total_texts
                    progress_callback(progress_info)
            
            result = self.translate(text, source_lang, target_lang, batch_progress_callback)
            results.append(result)
        
        return results
    
    def get_supported_languages(self) -> List[Dict]:
        return [
            {'code': 'zh', 'name': 'Chinese', 'native_name': '中文'},
            {'code': 'en', 'name': 'English', 'native_name': 'English'}
        ]
    
    def clear_cache(self):
        self.cache.clear()
        return {'success': True, 'message': 'Cache cleared successfully'}
