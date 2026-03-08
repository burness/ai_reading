import os
import shutil
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from backend.services.database import Database


class PaperManager:
    def __init__(self, data_dir: str, db_path: str):
        self.data_dir = data_dir
        self.papers_dir = os.path.join(data_dir, 'papers')
        self.db = Database(db_path)
        os.makedirs(self.papers_dir, exist_ok=True)
    
    def create_paper(self, 
                     title: str,
                     authors: Optional[List[str]] = None,
                     abstract: Optional[str] = None,
                     arxiv_id: Optional[str] = None,
                     tags: Optional[List[str]] = None) -> Dict[str, Any]:
        paper_dir_name = arxiv_id if arxiv_id else f"paper_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        paper_dir = os.path.join(self.papers_dir, paper_dir_name)
        os.makedirs(paper_dir, exist_ok=True)
        
        pdf_dir = os.path.join(paper_dir, 'pdf')
        markdown_dir = os.path.join(paper_dir, 'markdown')
        images_dir = os.path.join(paper_dir, 'images')
        os.makedirs(pdf_dir, exist_ok=True)
        os.makedirs(markdown_dir, exist_ok=True)
        os.makedirs(images_dir, exist_ok=True)
        
        pdf_path = os.path.join(pdf_dir, f"{paper_dir_name}.pdf")
        markdown_path = os.path.join(markdown_dir, f"{paper_dir_name}.md")
        
        authors_str = json.dumps(authors, ensure_ascii=False) if authors else None
        tags_str = json.dumps(tags, ensure_ascii=False) if tags else None
        
        query = '''
            INSERT INTO papers (title, authors, abstract, arxiv_id, pdf_path, markdown_path, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        cursor = self.db.execute(query, (title, authors_str, abstract, arxiv_id, pdf_path, markdown_path, tags_str))
        paper_id = cursor.lastrowid
        
        if tags:
            self._add_tags(paper_id, tags)
        
        return self.get_paper(paper_id)
    
    def get_paper(self, paper_id: int) -> Optional[Dict[str, Any]]:
        query = 'SELECT * FROM papers WHERE id = ?'
        paper = self.db.fetchone(query, (paper_id,))
        
        if paper:
            return self._format_paper(paper)
        return None
    
    def get_paper_by_arxiv_id(self, arxiv_id: str) -> Optional[Dict[str, Any]]:
        query = 'SELECT * FROM papers WHERE arxiv_id = ?'
        paper = self.db.fetchone(query, (arxiv_id,))
        
        if paper:
            return self._format_paper(paper)
        return None
    
    def list_papers(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        query = 'SELECT * FROM papers ORDER BY created_at DESC LIMIT ? OFFSET ?'
        papers = self.db.fetchall(query, (limit, offset))
        return [self._format_paper(paper) for paper in papers]
    
    def update_paper(self, 
                     paper_id: int,
                     title: Optional[str] = None,
                     authors: Optional[List[str]] = None,
                     abstract: Optional[str] = None,
                     tags: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        updates = []
        params = []
        
        if title is not None:
            updates.append('title = ?')
            params.append(title)
        
        if authors is not None:
            updates.append('authors = ?')
            params.append(json.dumps(authors, ensure_ascii=False))
        
        if abstract is not None:
            updates.append('abstract = ?')
            params.append(abstract)
        
        if tags is not None:
            updates.append('tags = ?')
            params.append(json.dumps(tags, ensure_ascii=False))
        
        if updates:
            updates.append('updated_at = ?')
            params.append(datetime.now().isoformat())
            params.append(paper_id)
            
            query = f"UPDATE papers SET {', '.join(updates)} WHERE id = ?"
            self.db.execute(query, tuple(params))
            
            if tags is not None:
                self._update_tags(paper_id, tags)
        
        return self.get_paper(paper_id)
    
    def delete_paper(self, paper_id: int) -> bool:
        paper = self.get_paper(paper_id)
        if not paper:
            return False
        
        paper_dir = os.path.dirname(paper['pdf_path']) if paper.get('pdf_path') else None
        if paper_dir and os.path.exists(paper_dir):
            shutil.rmtree(paper_dir)
        
        query = 'DELETE FROM papers WHERE id = ?'
        self.db.execute(query, (paper_id,))
        
        return True
    
    def search_papers(self, 
                      query: Optional[str] = None,
                      title: Optional[str] = None,
                      author: Optional[str] = None,
                      tags: Optional[List[str]] = None,
                      limit: int = 100) -> List[Dict[str, Any]]:
        sql = 'SELECT DISTINCT p.* FROM papers p'
        params = []
        conditions = []
        
        if tags:
            sql += ' LEFT JOIN paper_tags pt ON p.id = pt.paper_id'
        
        if query:
            conditions.append('(p.title LIKE ? OR p.abstract LIKE ? OR p.authors LIKE ?)')
            search_term = f'%{query}%'
            params.extend([search_term, search_term, search_term])
        
        if title:
            conditions.append('p.title LIKE ?')
            params.append(f'%{title}%')
        
        if author:
            conditions.append('p.authors LIKE ?')
            params.append(f'%{author}%')
        
        if tags:
            placeholders = ','.join(['?' for _ in tags])
            conditions.append(f'pt.tag IN ({placeholders})')
            params.extend(tags)
        
        if conditions:
            sql += ' WHERE ' + ' AND '.join(conditions)
        
        sql += ' ORDER BY p.created_at DESC LIMIT ?'
        params.append(limit)
        
        papers = self.db.fetchall(sql, tuple(params))
        return [self._format_paper(paper) for paper in papers]
    
    def filter_by_tags(self, tags: List[str], limit: int = 100) -> List[Dict[str, Any]]:
        return self.search_papers(tags=tags, limit=limit)
    
    def get_all_tags(self) -> List[str]:
        query = 'SELECT DISTINCT tag FROM paper_tags ORDER BY tag'
        results = self.db.fetchall(query)
        return [result['tag'] for result in results]
    
    def _add_tags(self, paper_id: int, tags: List[str]):
        for tag in tags:
            try:
                query = 'INSERT INTO paper_tags (paper_id, tag) VALUES (?, ?)'
                self.db.execute(query, (paper_id, tag))
            except:
                pass
    
    def _update_tags(self, paper_id: int, tags: List[str]):
        query = 'DELETE FROM paper_tags WHERE paper_id = ?'
        self.db.execute(query, (paper_id,))
        self._add_tags(paper_id, tags)
    
    def _format_paper(self, paper: Dict[str, Any]) -> Dict[str, Any]:
        result = dict(paper)
        
        if result.get('authors'):
            try:
                result['authors'] = json.loads(result['authors'])
            except:
                pass
        
        if result.get('tags'):
            try:
                result['tags'] = json.loads(result['tags'])
            except:
                pass
        
        return result
