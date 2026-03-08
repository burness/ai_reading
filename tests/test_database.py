import sys
import os
import unittest
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.database import Database
from backend.services.paper_manager import PaperManager


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, 'test.db')
        self.db = Database(self.db_path)
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_init_db(self):
        self.assertTrue(os.path.exists(self.db_path))
    
    def test_execute(self):
        self.db.execute(
            "INSERT INTO papers (title) VALUES (?)",
            ('Test Paper',)
        )
        
        result = self.db.fetchone("SELECT * FROM papers WHERE title = ?", ('Test Paper',))
        
        self.assertIsNotNone(result)
        self.assertEqual(result['title'], 'Test Paper')
    
    def test_fetchone(self):
        self.db.execute(
            "INSERT INTO papers (title) VALUES (?)",
            ('Test Paper 1',)
        )
        
        result = self.db.fetchone("SELECT * FROM papers WHERE title = ?", ('Test Paper 1',))
        
        self.assertIsNotNone(result)
        self.assertIsInstance(result, dict)
    
    def test_fetchall(self):
        self.db.execute("INSERT INTO papers (title) VALUES (?)", ('Paper 1',))
        self.db.execute("INSERT INTO papers (title) VALUES (?)", ('Paper 2',))
        
        results = self.db.fetchall("SELECT * FROM papers ORDER BY id")
        
        self.assertEqual(len(results), 2)
        self.assertIsInstance(results[0], dict)
        self.assertIsInstance(results[1], dict)


class TestPaperManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, 'test.db')
        self.manager = PaperManager(self.temp_dir, self.db_path)
    
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_create_paper(self):
        paper = self.manager.create_paper(
            title="Test Paper",
            authors=["Author One", "Author Two"],
            abstract="Test abstract",
            arxiv_id="1234.5678",
            tags=["test", "paper"]
        )
        
        self.assertIsNotNone(paper)
        self.assertEqual(paper['title'], "Test Paper")
        self.assertEqual(len(paper['authors']), 2)
        self.assertIn("test", paper['tags'])
    
    def test_get_paper(self):
        created = self.manager.create_paper(
            title="Test Paper",
            arxiv_id="1234.5678"
        )
        
        retrieved = self.manager.get_paper(created['id'])
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved['title'], "Test Paper")
    
    def test_get_paper_by_arxiv_id(self):
        self.manager.create_paper(
            title="Test Paper",
            arxiv_id="1234.5678"
        )
        
        paper = self.manager.get_paper_by_arxiv_id("1234.5678")
        
        self.assertIsNotNone(paper)
        self.assertEqual(paper['arxiv_id'], "1234.5678")
    
    def test_list_papers(self):
        self.manager.create_paper(title="Paper 1", arxiv_id="1111.1111")
        self.manager.create_paper(title="Paper 2", arxiv_id="2222.2222")
        
        papers = self.manager.list_papers()
        
        self.assertEqual(len(papers), 2)
    
    def test_update_paper(self):
        paper = self.manager.create_paper(
            title="Original Title",
            arxiv_id="1234.5678"
        )
        
        updated = self.manager.update_paper(
            paper['id'],
            title="Updated Title",
            tags=["new", "tags"]
        )
        
        self.assertEqual(updated['title'], "Updated Title")
        self.assertIn("new", updated['tags'])
    
    def test_delete_paper(self):
        paper = self.manager.create_paper(
            title="Test Paper",
            arxiv_id="1234.5678"
        )
        
        deleted = self.manager.delete_paper(paper['id'])
        
        self.assertTrue(deleted)
        
        retrieved = self.manager.get_paper(paper['id'])
        self.assertIsNone(retrieved)
    
    def test_search_papers_by_query(self):
        self.manager.create_paper(
            title="Machine Learning Paper",
            abstract="About machine learning",
            arxiv_id="1111.1111"
        )
        self.manager.create_paper(
            title="Deep Learning Paper",
            abstract="About deep learning",
            arxiv_id="2222.2222"
        )
        
        results = self.manager.search_papers(query="Learning")
        
        self.assertEqual(len(results), 2)
    
    def test_search_papers_by_title(self):
        self.manager.create_paper(
            title="Machine Learning Paper",
            arxiv_id="1111.1111"
        )
        self.manager.create_paper(
            title="Deep Learning Paper",
            arxiv_id="2222.2222"
        )
        
        results = self.manager.search_papers(title="Machine")
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['title'], "Machine Learning Paper")
    
    def test_search_papers_by_author(self):
        self.manager.create_paper(
            title="Paper 1",
            authors=["John Doe", "Jane Smith"],
            arxiv_id="1111.1111"
        )
        self.manager.create_paper(
            title="Paper 2",
            authors=["Bob Johnson"],
            arxiv_id="2222.2222"
        )
        
        results = self.manager.search_papers(author="John")
        
        self.assertEqual(len(results), 1)
    
    def test_filter_by_tags(self):
        self.manager.create_paper(
            title="Paper 1",
            arxiv_id="1111.1111",
            tags=["machine-learning", "neural-network"]
        )
        self.manager.create_paper(
            title="Paper 2",
            arxiv_id="2222.2222",
            tags=["deep-learning", "neural-network"]
        )
        
        results = self.manager.filter_by_tags(["neural-network"])
        
        self.assertEqual(len(results), 2)
    
    def test_get_all_tags(self):
        self.manager.create_paper(
            title="Paper 1",
            arxiv_id="1111.1111",
            tags=["tag1", "tag2"]
        )
        self.manager.create_paper(
            title="Paper 2",
            arxiv_id="2222.2222",
            tags=["tag2", "tag3"]
        )
        
        tags = self.manager.get_all_tags()
        
        self.assertEqual(len(tags), 3)
        self.assertIn("tag1", tags)
        self.assertIn("tag2", tags)
        self.assertIn("tag3", tags)


if __name__ == '__main__':
    unittest.main()
