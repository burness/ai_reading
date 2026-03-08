import sys
import os
import unittest
import tempfile
import shutil
import fitz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.pdf_service import PDFService


class TestPDFService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.service = PDFService(data_dir=self.temp_dir)
        self.test_pdf_path = self._create_test_pdf()
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def _create_test_pdf(self):
        pdf_path = os.path.join(self.temp_dir, 'test.pdf')
        doc = fitz.open()
        
        page = doc.new_page()
        text = "Test Title\n\nThis is a test paragraph.\n\nAnother paragraph with more text."
        page.insert_text((50, 50), text, fontsize=12)
        
        doc.save(pdf_path)
        doc.close()
        
        return pdf_path
    
    def test_parse_pdf(self):
        result = self.service.parse_pdf(self.test_pdf_path)
        
        self.assertIn('metadata', result)
        self.assertIn('content', result)
        self.assertIn('images', result)
        self.assertIn('total_pages', result)
        self.assertGreater(result['total_pages'], 0)
    
    def test_extract_metadata(self):
        doc = fitz.open(self.test_pdf_path)
        metadata = self.service._extract_metadata(doc)
        doc.close()
        
        self.assertIn('title', metadata)
        self.assertIn('author', metadata)
        self.assertIn('page_count', metadata)
    
    def test_get_page_count(self):
        page_count = self.service.get_page_count(self.test_pdf_path)
        
        self.assertGreater(page_count, 0)
    
    def test_extract_text_only(self):
        text = self.service.extract_text_only(self.test_pdf_path)
        
        self.assertIsInstance(text, str)
        self.assertGreater(len(text), 0)
    
    def test_convert_to_markdown(self):
        output_path, created_files = self.service.convert_to_markdown(self.test_pdf_path)
        
        self.assertTrue(os.path.exists(output_path))
        self.assertIn(output_path, created_files)
        
        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()
            self.assertGreater(len(content), 0)
    
    def test_detect_block_type(self):
        block = {
            'lines': [
                {
                    'spans': [
                        {'size': 20, 'flags': 16, 'text': 'Title'}
                    ]
                }
            ]
        }
        
        block_type = self.service._detect_block_type(block, 'Title')
        self.assertEqual(block_type, 'title')
        
        block['lines'][0]['spans'][0]['size'] = 12
        block['lines'][0]['spans'][0]['flags'] = 0
        block_type = self.service._detect_block_type(block, 'Normal text')
        self.assertEqual(block_type, 'paragraph')
    
    def test_process_math_formulas(self):
        text = "This is $x^2$ inline math and $$y^2$$ display math."
        processed = self.service._process_math_formulas(text)
        
        self.assertIn('$x^2$', processed)
        self.assertIn('$$y^2$$', processed)
    
    def test_process_special_chars(self):
        text = "Test ﬁ and ﬂ characters"
        processed = self.service._process_special_chars(text)
        
        self.assertIn('fi', processed)
        self.assertIn('fl', processed)
    
    def test_extract_images(self):
        image_paths = self.service.extract_images(self.test_pdf_path)
        
        self.assertIsInstance(image_paths, list)
    
    def test_extract_tables(self):
        tables = self.service.extract_tables(self.test_pdf_path)
        
        self.assertIsInstance(tables, list)
    
    def test_convert_table_to_markdown(self):
        table_data = [
            ['Header 1', 'Header 2'],
            ['Row 1 Col 1', 'Row 1 Col 2'],
            ['Row 2 Col 1', 'Row 2 Col 2']
        ]
        
        markdown = self.service._convert_table_to_markdown(table_data)
        
        self.assertIn('Header 1', markdown)
        self.assertIn('Header 2', markdown)
        self.assertIn('|', markdown)
        self.assertIn('---', markdown)


if __name__ == '__main__':
    unittest.main()
