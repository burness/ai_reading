import sys
import os
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.translation_service import (
    TranslationService, 
    TranslationCache, 
    TranslationProgress
)


class TestTranslationCache(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.cache = TranslationCache(cache_dir=self.temp_dir)
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_set_and_get(self):
        text = "Hello world"
        translation = "你好世界"
        
        self.cache.set(text, 'en', 'zh', translation)
        result = self.cache.get(text, 'en', 'zh')
        
        self.assertEqual(result, translation)
    
    def test_get_nonexistent(self):
        result = self.cache.get("nonexistent", 'en', 'zh')
        self.assertIsNone(result)
    
    def test_clear(self):
        self.cache.set("test", 'en', 'zh', "测试")
        self.cache.clear()
        
        result = self.cache.get("test", 'en', 'zh')
        self.assertIsNone(result)
    
    def test_generate_key(self):
        key1 = self.cache._generate_key("test", 'en', 'zh')
        key2 = self.cache._generate_key("test", 'en', 'zh')
        key3 = self.cache._generate_key("test", 'zh', 'en')
        
        self.assertEqual(key1, key2)
        self.assertNotEqual(key1, key3)


class TestTranslationProgress(unittest.TestCase):
    def test_init(self):
        progress = TranslationProgress(total_segments=10)
        
        self.assertEqual(progress.total_segments, 10)
        self.assertEqual(progress.completed_segments, 0)
        self.assertEqual(progress.current_segment, 0)
    
    def test_update(self):
        progress = TranslationProgress(total_segments=10)
        progress.update(completed=5, current=6)
        
        self.assertEqual(progress.completed_segments, 5)
        self.assertEqual(progress.current_segment, 6)
    
    def test_add_error(self):
        progress = TranslationProgress(total_segments=10)
        progress.add_error("Test error")
        
        self.assertEqual(len(progress.errors), 1)
        self.assertEqual(progress.errors[0]['error'], "Test error")
    
    def test_get_progress(self):
        progress = TranslationProgress(total_segments=10)
        progress.update(completed=5, current=6)
        
        progress_info = progress.get_progress()
        
        self.assertEqual(progress_info['total_segments'], 10)
        self.assertEqual(progress_info['completed_segments'], 5)
        self.assertEqual(progress_info['progress_percent'], 50.0)


class TestTranslationService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    @patch('backend.services.translation_service.TranslationCache')
    @patch('backend.services.translation_service.OpenAI')
    def test_detect_language(self, mock_openai, mock_cache):
        service = TranslationService(api_key='test-key')
        
        english_text = "This is an English text"
        chinese_text = "这是中文文本"
        
        en_lang = service._detect_language(english_text)
        zh_lang = service._detect_language(chinese_text)
        
        self.assertEqual(en_lang, 'en')
        self.assertEqual(zh_lang, 'zh')
    
    def test_split_text_into_segments(self):
        service = TranslationService(api_key='test-key')
        
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        segments = service._split_text_into_segments(text)
        
        self.assertEqual(len(segments), 3)
        self.assertIn('First paragraph', segments[0])
        self.assertIn('Second paragraph', segments[1])
        self.assertIn('Third paragraph', segments[2])
    
    @patch('backend.services.translation_service.TranslationCache')
    @patch('backend.services.translation_service.OpenAI')
    def test_translate_empty_text(self, mock_openai, mock_cache):
        service = TranslationService(api_key='test-key')
        
        result = service.translate("")
        
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], 'Empty text provided')
    
    @patch('backend.services.translation_service.TranslationCache')
    @patch('backend.services.translation_service.OpenAI')
    def test_translate_same_language(self, mock_openai, mock_cache):
        service = TranslationService(api_key='test-key')
        
        result = service.translate("Test text", source_lang='en', target_lang='en')
        
        self.assertTrue(result['success'])
        self.assertEqual(result['translation'], "Test text")
    
    def test_get_supported_languages(self):
        service = TranslationService(api_key='test-key')
        
        languages = service.get_supported_languages()
        
        self.assertEqual(len(languages), 2)
        self.assertIn({'code': 'zh', 'name': 'Chinese', 'native_name': '中文'}, languages)
        self.assertIn({'code': 'en', 'name': 'English', 'native_name': 'English'}, languages)
    
    @patch('backend.services.translation_service.TranslationCache')
    @patch('backend.services.translation_service.OpenAI')
    def test_clear_cache(self, mock_openai, mock_cache):
        mock_cache_instance = MagicMock()
        mock_cache.return_value = mock_cache_instance
        
        service = TranslationService(api_key='test-key')
        result = service.clear_cache()
        
        self.assertTrue(result['success'])
        mock_cache_instance.clear.assert_called_once()


if __name__ == '__main__':
    unittest.main()
