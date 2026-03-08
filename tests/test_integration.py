import sys
import os
import unittest
import tempfile
import shutil
import json
from unittest.mock import Mock, patch, MagicMock
import fitz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.arxiv_service import ArxivService
from backend.services.pdf_service import PDFService
from backend.services.translation_service import TranslationService
from backend.services.paper_manager import PaperManager
from backend.services.database import Database


class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, 'test.db')
        
        self.arxiv_service = ArxivService(download_dir=os.path.join(self.temp_dir, 'papers'))
        self.pdf_service = PDFService(data_dir=self.temp_dir)
        self.paper_manager = PaperManager(self.temp_dir, self.db_path)
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    @patch('arxiv.Search')
    def test_full_paper_workflow(self, mock_search):
        mock_result = Mock()
        mock_result.entry_id = 'http://arxiv.org/abs/1234.5678v1'
        mock_result.title = 'Integration Test Paper'
        mock_result.authors = [Mock(name='Test Author')]
        mock_result.summary = 'Test abstract for integration testing'
        mock_result.published = Mock()
        mock_result.published.strftime = Mock(return_value='2023-01-01 00:00:00')
        mock_result.updated = Mock()
        mock_result.updated.strftime = Mock(return_value='2023-01-02 00:00:00')
        mock_result.categories = ['cs.AI']
        mock_result.primary_category = 'cs.AI'
        mock_result.links = [Mock(title='pdf', href='http://arxiv.org/pdf/1234.5678v1')]
        mock_result.comment = None
        mock_result.journal_ref = None
        mock_result.doi = None
        
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = [mock_result]
        mock_search.return_value = mock_search_instance
        
        papers = self.arxiv_service.search_papers('test query')
        self.assertEqual(len(papers), 1)
        
        paper_metadata = papers[0].to_dict()
        
        db_paper = self.paper_manager.create_paper(
            title=paper_metadata['title'],
            authors=paper_metadata['authors'],
            abstract=paper_metadata['abstract'],
            arxiv_id=paper_metadata['arxiv_id'],
            tags=['test', 'integration']
        )
        
        self.assertIsNotNone(db_paper)
        self.assertEqual(db_paper['title'], 'Integration Test Paper')
        
        retrieved = self.paper_manager.get_paper_by_arxiv_id('1234.5678v1')
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved['id'], db_paper['id'])
    
    def test_pdf_to_markdown_workflow(self):
        pdf_path = os.path.join(self.temp_dir, 'test.pdf')
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 50), "Test Title\n\nTest content for PDF conversion.", fontsize=12)
        doc.save(pdf_path)
        doc.close()
        
        markdown_path, created_files = self.pdf_service.convert_to_markdown(pdf_path)
        
        self.assertTrue(os.path.exists(markdown_path))
        
        with open(markdown_path, 'r', encoding='utf-8') as f:
            content = f.read()
            self.assertIn('Test', content)
        
        paper = self.paper_manager.create_paper(
            title="PDF Test Paper",
            arxiv_id="test.001"
        )
        
        self.assertIsNotNone(paper)
    
    @patch('backend.services.translation_service.OpenAI')
    @patch('backend.services.translation_service.TranslationCache')
    def test_translation_workflow(self, mock_cache, mock_openai):
        mock_cache_instance = MagicMock()
        mock_cache.return_value = mock_cache_instance
        
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "这是测试翻译"
        mock_client.chat.completions.create.return_value = mock_response
        
        service = TranslationService(api_key='test-key')
        
        text = "This is a test translation."
        result = service.translate(text, source_lang='en', target_lang='zh')
        
        self.assertIsNotNone(result)
        self.assertIn('translation', result)
    
    def test_database_operations(self):
        paper1 = self.paper_manager.create_paper(
            title="Paper 1",
            authors=["Author A"],
            arxiv_id="1111.1111",
            tags=["tag1", "tag2"]
        )
        
        paper2 = self.paper_manager.create_paper(
            title="Paper 2",
            authors=["Author B"],
            arxiv_id="2222.2222",
            tags=["tag2", "tag3"]
        )
        
        all_papers = self.paper_manager.list_papers()
        self.assertEqual(len(all_papers), 2)
        
        search_results = self.paper_manager.search_papers(query="Paper")
        self.assertEqual(len(search_results), 2)
        
        tag_results = self.paper_manager.filter_by_tags(["tag2"])
        self.assertEqual(len(tag_results), 2)
        
        all_tags = self.paper_manager.get_all_tags()
        self.assertEqual(len(all_tags), 3)
        
        updated = self.paper_manager.update_paper(
            paper1['id'],
            title="Updated Paper 1",
            tags=["tag1", "tag2", "tag4"]
        )
        self.assertEqual(updated['title'], "Updated Paper 1")
        
        deleted = self.paper_manager.delete_paper(paper2['id'])
        self.assertTrue(deleted)
        
        remaining = self.paper_manager.list_papers()
        self.assertEqual(len(remaining), 1)


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, 'test.db')
        self.paper_manager = PaperManager(self.temp_dir, self.db_path)
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_paper_lifecycle(self):
        paper = self.paper_manager.create_paper(
            title="End-to-End Test Paper",
            authors=["Test Author 1", "Test Author 2"],
            abstract="This is an abstract for end-to-end testing.",
            arxiv_id="e2e.test.001",
            tags=["e2e", "test", "lifecycle"]
        )
        
        self.assertIsNotNone(paper['id'])
        self.assertEqual(paper['title'], "End-to-End Test Paper")
        self.assertEqual(len(paper['authors']), 2)
        self.assertEqual(len(paper['tags']), 3)
        
        retrieved = self.paper_manager.get_paper(paper['id'])
        self.assertEqual(retrieved['arxiv_id'], "e2e.test.001")
        
        updated = self.paper_manager.update_paper(
            paper['id'],
            title="Updated E2E Paper",
            abstract="Updated abstract",
            tags=["e2e", "test", "updated"]
        )
        self.assertEqual(updated['title'], "Updated E2E Paper")
        self.assertIn("updated", updated['tags'])
        
        search_results = self.paper_manager.search_papers(query="E2E")
        self.assertEqual(len(search_results), 1)
        
        tag_results = self.paper_manager.filter_by_tags(["updated"])
        self.assertEqual(len(tag_results), 1)
        
        deleted = self.paper_manager.delete_paper(paper['id'])
        self.assertTrue(deleted)
        
        not_found = self.paper_manager.get_paper(paper['id'])
        self.assertIsNone(not_found)
    
    def test_multiple_papers_management(self):
        papers = []
        for i in range(5):
            paper = self.paper_manager.create_paper(
                title=f"Test Paper {i+1}",
                authors=[f"Author {i+1}"],
                arxiv_id=f"test.{i+1:04d}",
                tags=[f"tag{i%2}", f"tag{i%3}"]
            )
            papers.append(paper)
        
        all_papers = self.paper_manager.list_papers()
        self.assertEqual(len(all_papers), 5)
        
        search_results = self.paper_manager.search_papers(title="Paper")
        self.assertEqual(len(search_results), 5)
        
        tag_results = self.paper_manager.filter_by_tags(["tag0"])
        self.assertGreater(len(tag_results), 0)
        
        all_tags = self.paper_manager.get_all_tags()
        unique_tags = set(all_tags)
        self.assertGreater(len(unique_tags), 0)
        
        for paper in papers[:2]:
            self.paper_manager.delete_paper(paper['id'])
        
        remaining = self.paper_manager.list_papers()
        self.assertEqual(len(remaining), 3)


if __name__ == '__main__':
    unittest.main()
