import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.services.arxiv_service import ArxivService
from backend.services.pdf_service import PDFService
from backend.services.translation_service import TranslationService
from backend.services.paper_manager import PaperManager


class TestArxivService:
    def test_search_papers(self):
        service = ArxivService()
        papers = service.search_papers("machine learning", max_results=5)
        assert len(papers) <= 5
        if len(papers) > 0:
            assert hasattr(papers[0], 'title')
            assert hasattr(papers[0], 'authors')

    def test_get_paper_metadata(self):
        service = ArxivService()
        metadata = service.get_paper_metadata("1706.03762")
        assert metadata is not None
        assert metadata.title is not None
        assert metadata.arxiv_id == "1706.03762"


class TestPDFService:
    def test_parse_pdf(self):
        service = PDFService()
        assert service is not None

    def test_extract_images(self):
        service = PDFService()
        assert hasattr(service, 'extract_images')


class TestTranslationService:
    def test_detect_language(self):
        service = TranslationService()
        assert service._detect_language("Hello, world!") == "en"
        assert service._detect_language("你好，世界！") == "zh"

    def test_split_text(self):
        service = TranslationService()
        text = "This is a test. " * 100
        segments = service._split_text_into_segments(text, max_tokens=100)
        assert len(segments) > 1


class TestPaperManager:
    def test_create_paper(self):
        manager = PaperManager()
        paper_data = {
            'title': 'Test Paper',
            'authors': ['Test Author'],
            'abstract': 'Test abstract',
            'arxiv_id': 'test.12345'
        }
        paper = manager.create_paper(paper_data)
        assert paper is not None
        assert paper['title'] == 'Test Paper'

    def test_list_papers(self):
        manager = PaperManager()
        papers = manager.list_papers()
        assert isinstance(papers, list)

    def test_search_papers(self):
        manager = PaperManager()
        results = manager.search_papers("test")
        assert isinstance(results, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
