import sys
import os
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.arxiv_service import ArxivService, PaperMetadata, DownloadProgress


class TestArxivService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.service = ArxivService(download_dir=self.temp_dir)
    
    def tearDown(self):
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    @patch('arxiv.Search')
    def test_search_papers(self, mock_search):
        mock_result = Mock()
        mock_result.entry_id = 'http://arxiv.org/abs/1234.5678v1'
        mock_result.title = 'Test Paper'
        mock_result.authors = [Mock(name='Author One'), Mock(name='Author Two')]
        mock_result.summary = 'Test abstract'
        mock_result.published = Mock()
        mock_result.published.strftime = Mock(return_value='2023-01-01 00:00:00')
        mock_result.updated = Mock()
        mock_result.updated.strftime = Mock(return_value='2023-01-02 00:00:00')
        mock_result.categories = ['cs.AI', 'cs.LG']
        mock_result.primary_category = 'cs.AI'
        mock_result.links = [Mock(title='pdf', href='http://arxiv.org/pdf/1234.5678v1')]
        mock_result.comment = None
        mock_result.journal_ref = None
        mock_result.doi = None
        
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = [mock_result]
        mock_search.return_value = mock_search_instance
        
        papers = self.service.search_papers('test query', max_results=5)
        
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0].title, 'Test Paper')
        self.assertEqual(papers[0].arxiv_id, '1234.5678v1')
    
    @patch('arxiv.Search')
    def test_get_paper_by_id(self, mock_search):
        mock_result = Mock()
        mock_result.entry_id = 'http://arxiv.org/abs/1234.5678v1'
        mock_result.title = 'Test Paper'
        mock_result.authors = []
        mock_result.summary = 'Test abstract'
        mock_result.published = Mock()
        mock_result.published.strftime = Mock(return_value='2023-01-01 00:00:00')
        mock_result.updated = Mock()
        mock_result.updated.strftime = Mock(return_value='2023-01-02 00:00:00')
        mock_result.categories = ['cs.AI']
        mock_result.primary_category = 'cs.AI'
        mock_result.links = []
        mock_result.comment = None
        mock_result.journal_ref = None
        mock_result.doi = None
        
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = [mock_result]
        mock_search.return_value = mock_search_instance
        
        paper = self.service.get_paper_by_id('1234.5678v1')
        
        self.assertIsNotNone(paper)
        self.assertEqual(paper.arxiv_id, '1234.5678v1')
    
    def test_sanitize_filename(self):
        filename = 'test<>:"/\\|?*file.pdf'
        sanitized = self.service._sanitize_filename(filename)
        
        self.assertNotIn('<', sanitized)
        self.assertNotIn('>', sanitized)
        self.assertNotIn(':', sanitized)
        self.assertNotIn('"', sanitized)
        self.assertNotIn('/', sanitized)
        self.assertNotIn('\\', sanitized)
        self.assertNotIn('|', sanitized)
        self.assertNotIn('?', sanitized)
        self.assertNotIn('*', sanitized)
    
    def test_paper_metadata_to_dict(self):
        metadata = PaperMetadata(
            arxiv_id='1234.5678',
            title='Test Paper',
            authors=['Author One'],
            abstract='Test abstract',
            published_date='2023-01-01 00:00:00',
            updated_date='2023-01-02 00:00:00',
            categories=['cs.AI'],
            pdf_url='http://arxiv.org/pdf/1234.5678',
            entry_url='http://arxiv.org/abs/1234.5678',
            primary_category='cs.AI'
        )
        
        result = metadata.to_dict()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['arxiv_id'], '1234.5678')
        self.assertEqual(result['title'], 'Test Paper')
    
    def test_download_progress_to_dict(self):
        progress = DownloadProgress(
            paper_id='1234.5678',
            title='Test Paper',
            status='downloading',
            progress=50.0,
            downloaded_bytes=1024,
            total_bytes=2048
        )
        
        result = progress.to_dict()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['progress'], 50.0)
        self.assertEqual(result['status'], 'downloading')
    
    @patch('arxiv.Search')
    def test_search_by_author(self, mock_search):
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = []
        mock_search.return_value = mock_search_instance
        
        self.service.search_by_author('test author')
        
        mock_search.assert_called_once()
        call_args = mock_search.call_args
        self.assertIn('au:test author', call_args[1]['query'])
    
    @patch('arxiv.Search')
    def test_search_by_title(self, mock_search):
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = []
        mock_search.return_value = mock_search_instance
        
        self.service.search_by_title('test title')
        
        mock_search.assert_called_once()
        call_args = mock_search.call_args
        self.assertIn('ti:test title', call_args[1]['query'])
    
    @patch('arxiv.Search')
    def test_search_by_category(self, mock_search):
        mock_search_instance = Mock()
        mock_search_instance.results.return_value = []
        mock_search.return_value = mock_search_instance
        
        self.service.search_by_category('cs.AI')
        
        mock_search.assert_called_once()
        call_args = mock_search.call_args
        self.assertIn('cat:cs.AI', call_args[1]['query'])


if __name__ == '__main__':
    unittest.main()
