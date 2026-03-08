import arxiv
import asyncio
import os
import re
import logging
from typing import List, Dict, Optional, Callable
from datetime import datetime
from pathlib import Path
import aiohttp
import aiofiles
from dataclasses import dataclass, asdict
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PaperMetadata:
    arxiv_id: str
    title: str
    authors: List[str]
    abstract: str
    published_date: str
    updated_date: str
    categories: List[str]
    pdf_url: str
    entry_url: str
    primary_category: str
    comment: Optional[str] = None
    journal_ref: Optional[str] = None
    doi: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DownloadProgress:
    paper_id: str
    title: str
    status: str
    progress: float
    downloaded_bytes: int
    total_bytes: int
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


class ArxivService:
    def __init__(self, download_dir: Optional[str] = None):
        self.download_dir = download_dir or os.path.join(Config.DATA_DIR, 'papers')
        self.max_papers_per_search = Config.MAX_PAPERS_PER_SEARCH
        self.max_pdf_size_mb = Config.MAX_PDF_SIZE_MB
        os.makedirs(self.download_dir, exist_ok=True)
        
    def search_papers(
        self,
        query: str,
        max_results: Optional[int] = None,
        sort_by: str = "relevance",
        sort_order: str = "descending"
    ) -> List[PaperMetadata]:
        max_results = max_results or self.max_papers_per_search
        
        sort_criteria = {
            "relevance": arxiv.SortCriterion.Relevance,
            "lastUpdatedDate": arxiv.SortCriterion.LastUpdatedDate,
            "submittedDate": arxiv.SortCriterion.SubmittedDate
        }
        
        sort_order_criteria = {
            "ascending": arxiv.SortOrder.Ascending,
            "descending": arxiv.SortOrder.Descending
        }
        
        try:
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=sort_criteria.get(sort_by, arxiv.SortCriterion.Relevance),
                sort_order=sort_order_criteria.get(sort_order, arxiv.SortOrder.Descending)
            )
            
            papers = []
            for result in search.results():
                paper = self._extract_metadata(result)
                papers.append(paper)
            
            logger.info(f"Found {len(papers)} papers for query: {query}")
            return papers
            
        except Exception as e:
            logger.error(f"Error searching papers: {str(e)}")
            raise
    
    def search_by_author(
        self,
        author: str,
        max_results: Optional[int] = None,
        sort_by: str = "lastUpdatedDate",
        sort_order: str = "descending"
    ) -> List[PaperMetadata]:
        query = f"au:{author}"
        return self.search_papers(query, max_results, sort_by, sort_order)
    
    def search_by_title(
        self,
        title: str,
        max_results: Optional[int] = None,
        sort_by: str = "lastUpdatedDate",
        sort_order: str = "descending"
    ) -> List[PaperMetadata]:
        query = f"ti:{title}"
        return self.search_papers(query, max_results, sort_by, sort_order)
    
    def search_by_category(
        self,
        category: str,
        max_results: Optional[int] = None,
        sort_by: str = "lastUpdatedDate",
        sort_order: str = "descending"
    ) -> List[PaperMetadata]:
        query = f"cat:{category}"
        return self.search_papers(query, max_results, sort_by, sort_order)
    
    def search_by_abstract(
        self,
        abstract_keywords: str,
        max_results: Optional[int] = None
    ) -> List[PaperMetadata]:
        query = f"abs:{abstract_keywords}"
        return self.search_papers(query, max_results)
    
    def get_paper_by_id(self, arxiv_id: str) -> Optional[PaperMetadata]:
        try:
            search = arxiv.Search(id_list=[arxiv_id])
            results = list(search.results())
            
            if results:
                return self._extract_metadata(results[0])
            return None
            
        except Exception as e:
            logger.error(f"Error fetching paper {arxiv_id}: {str(e)}")
            raise
    
    def _extract_metadata(self, result: arxiv.Result) -> PaperMetadata:
        arxiv_id = result.entry_id.split('/')[-1]
        
        pdf_url = None
        for link in result.links:
            if link.title == 'pdf':
                pdf_url = link.href
                break
        
        if not pdf_url:
            pdf_url = result.pdf_url
        
        return PaperMetadata(
            arxiv_id=arxiv_id,
            title=result.title,
            authors=[author.name for author in result.authors],
            abstract=result.summary,
            published_date=result.published.strftime("%Y-%m-%d %H:%M:%S"),
            updated_date=result.updated.strftime("%Y-%m-%d %H:%M:%S"),
            categories=result.categories,
            pdf_url=pdf_url,
            entry_url=result.entry_id,
            primary_category=result.primary_category,
            comment=result.comment,
            journal_ref=result.journal_ref,
            doi=result.doi
        )
    
    async def download_paper_async(
        self,
        arxiv_id: str,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> str:
        paper = self.get_paper_by_id(arxiv_id)
        if not paper:
            raise ValueError(f"Paper {arxiv_id} not found")
        
        filename = self._sanitize_filename(f"{arxiv_id}_{paper.title}.pdf")
        filepath = os.path.join(self.download_dir, filename)
        
        if os.path.exists(filepath):
            logger.info(f"Paper already downloaded: {filepath}")
            if progress_callback:
                progress_callback(DownloadProgress(
                    paper_id=arxiv_id,
                    title=paper.title,
                    status="completed",
                    progress=100.0,
                    downloaded_bytes=0,
                    total_bytes=0
                ))
            return filepath
        
        return await self._download_pdf_async(
            paper.pdf_url,
            filepath,
            arxiv_id,
            paper.title,
            progress_callback
        )
    
    async def _download_pdf_async(
        self,
        url: str,
        filepath: str,
        paper_id: str,
        title: str,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> str:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status != 200:
                        raise Exception(f"Failed to download PDF: HTTP {response.status}")
                    
                    total_size = int(response.headers.get('content-length', 0))
                    max_size_bytes = self.max_pdf_size_mb * 1024 * 1024
                    
                    if total_size > max_size_bytes:
                        raise Exception(
                            f"PDF size ({total_size / 1024 / 1024:.2f} MB) exceeds "
                            f"maximum allowed size ({self.max_pdf_size_mb} MB)"
                        )
                    
                    downloaded = 0
                    progress = DownloadProgress(
                        paper_id=paper_id,
                        title=title,
                        status="downloading",
                        progress=0.0,
                        downloaded_bytes=0,
                        total_bytes=total_size
                    )
                    
                    if progress_callback:
                        progress_callback(progress)
                    
                    async with aiofiles.open(filepath, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            await f.write(chunk)
                            downloaded += len(chunk)
                            
                            if total_size > 0:
                                progress_percentage = (downloaded / total_size) * 100
                            else:
                                progress_percentage = 0
                            
                            progress = DownloadProgress(
                                paper_id=paper_id,
                                title=title,
                                status="downloading",
                                progress=progress_percentage,
                                downloaded_bytes=downloaded,
                                total_bytes=total_size
                            )
                            
                            if progress_callback:
                                progress_callback(progress)
                    
                    progress = DownloadProgress(
                        paper_id=paper_id,
                        title=title,
                        status="completed",
                        progress=100.0,
                        downloaded_bytes=downloaded,
                        total_bytes=total_size
                    )
                    
                    if progress_callback:
                        progress_callback(progress)
                    
                    logger.info(f"Successfully downloaded: {filepath}")
                    return filepath
                    
        except Exception as e:
            error_msg = f"Error downloading PDF: {str(e)}"
            logger.error(error_msg)
            
            if progress_callback:
                progress_callback(DownloadProgress(
                    paper_id=paper_id,
                    title=title,
                    status="error",
                    progress=0.0,
                    downloaded_bytes=0,
                    total_bytes=0,
                    error_message=error_msg
                ))
            
            if os.path.exists(filepath):
                os.remove(filepath)
            
            raise
    
    async def download_papers_batch_async(
        self,
        arxiv_ids: List[str],
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> Dict[str, str]:
        results = {}
        
        async def download_with_progress(arxiv_id: str):
            try:
                filepath = await self.download_paper_async(arxiv_id, progress_callback)
                results[arxiv_id] = filepath
            except Exception as e:
                logger.error(f"Failed to download {arxiv_id}: {str(e)}")
                results[arxiv_id] = None
        
        tasks = [download_with_progress(arxiv_id) for arxiv_id in arxiv_ids]
        await asyncio.gather(*tasks)
        
        return results
    
    def download_paper(
        self,
        arxiv_id: str,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> str:
        return asyncio.run(self.download_paper_async(arxiv_id, progress_callback))
    
    def download_papers_batch(
        self,
        arxiv_ids: List[str],
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> Dict[str, str]:
        return asyncio.run(self.download_papers_batch_async(arxiv_ids, progress_callback))
    
    def _sanitize_filename(self, filename: str) -> str:
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = re.sub(r'\s+', '_', filename)
        filename = filename.strip('._')
        
        if len(filename) > 200:
            filename = filename[:200]
        
        return filename
    
    def get_paper_metadata(self, arxiv_id: str) -> Optional[Dict]:
        paper = self.get_paper_by_id(arxiv_id)
        if paper:
            return paper.to_dict()
        return None
    
    def save_paper_metadata(self, arxiv_id: str, metadata: Optional[Dict] = None) -> str:
        if not metadata:
            paper = self.get_paper_by_id(arxiv_id)
            if not paper:
                raise ValueError(f"Paper {arxiv_id} not found")
            metadata = paper.to_dict()
        
        metadata_dir = os.path.join(self.download_dir, 'metadata')
        os.makedirs(metadata_dir, exist_ok=True)
        
        metadata_file = os.path.join(metadata_dir, f"{arxiv_id}_metadata.txt")
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            f.write(f"Title: {metadata['title']}\n")
            f.write(f"arXiv ID: {metadata['arxiv_id']}\n")
            f.write(f"Authors: {', '.join(metadata['authors'])}\n")
            f.write(f"Published: {metadata['published_date']}\n")
            f.write(f"Updated: {metadata['updated_date']}\n")
            f.write(f"Categories: {', '.join(metadata['categories'])}\n")
            f.write(f"Primary Category: {metadata['primary_category']}\n")
            f.write(f"PDF URL: {metadata['pdf_url']}\n")
            f.write(f"Entry URL: {metadata['entry_url']}\n")
            
            if metadata.get('comment'):
                f.write(f"Comment: {metadata['comment']}\n")
            if metadata.get('journal_ref'):
                f.write(f"Journal Reference: {metadata['journal_ref']}\n")
            if metadata.get('doi'):
                f.write(f"DOI: {metadata['doi']}\n")
            
            f.write(f"\nAbstract:\n{metadata['abstract']}\n")
        
        logger.info(f"Saved metadata to: {metadata_file}")
        return metadata_file
    
    def list_downloaded_papers(self) -> List[Dict]:
        papers = []
        processed_arxiv_ids = set()
        
        # Get all arxiv_ids from the database using PaperManager
        from backend.services.paper_manager import PaperManager
        from config import Config
        
        try:
            paper_manager = PaperManager(Config.DATA_DIR, Config.DATABASE_PATH)
            db_papers = paper_manager.list_papers(limit=1000)
            db_arxiv_ids = {paper['arxiv_id'] for paper in db_papers if paper.get('arxiv_id')}
        except Exception as e:
            logger.error(f"Error getting papers from database: {str(e)}")
            db_arxiv_ids = set()
        
        # First, search for PDF files in subdirectories (created by PaperManager)
        for root, dirs, files in os.walk(self.download_dir):
            # Skip the root directory for now, we'll handle it separately
            if root == self.download_dir:
                continue
            
            for filename in files:
                if filename.endswith('.pdf'):
                    filepath = os.path.join(root, filename)
                    # Extract arxiv_id from the path (parent directory of pdf/markdown/images)
                    # Path structure: data/papers/{arxiv_id}/pdf/{arxiv_id}.pdf
                    path_parts = root.split(os.sep)
                    arxiv_id = None
                    
                    # Find arxiv_id from the path
                    for i, part in enumerate(path_parts):
                        if part in ['pdf', 'markdown', 'images'] and i > 0:
                            arxiv_id = path_parts[i - 1]
                            break
                    
                    # If not found from path structure, try from filename
                    if not arxiv_id:
                        arxiv_id = filename.split('_')[0]
                    
                    # Only include papers that are in the database
                    if arxiv_id in db_arxiv_ids:
                        processed_arxiv_ids.add(arxiv_id)
                        stat = os.stat(filepath)
                        papers.append({
                            'arxiv_id': arxiv_id,
                            'filename': filename,
                            'filepath': filepath,
                            'size_mb': stat.st_size / (1024 * 1024),
                            'downloaded_at': datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        })
        
        # Then, check the root directory for PDF files (old downloads)
        for filename in os.listdir(self.download_dir):
            if filename.endswith('.pdf'):
                filepath = os.path.join(self.download_dir, filename)
                arxiv_id = filename.split('_')[0]
                
                # Skip if this arxiv_id is already processed from subdirectories
                if arxiv_id in processed_arxiv_ids:
                    continue
                
                # Only include papers that are in the database
                if arxiv_id in db_arxiv_ids:
                    stat = os.stat(filepath)
                    papers.append({
                        'arxiv_id': arxiv_id,
                        'filename': filename,
                        'filepath': filepath,
                        'size_mb': stat.st_size / (1024 * 1024),
                        'downloaded_at': datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    })
        
        papers.sort(key=lambda x: x['downloaded_at'], reverse=True)
        return papers
    
    def check_latex_source_available(self, arxiv_id: str) -> bool:
        """Check if LaTeX source is available for a paper."""
        try:
            latex_url = self._get_latex_source_url(arxiv_id)
            if not latex_url:
                return False
            
            import requests
            response = requests.head(latex_url, timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error checking LaTeX source for {arxiv_id}: {str(e)}")
            return False
    
    def _get_latex_source_url(self, arxiv_id: str) -> Optional[str]:
        """Get the LaTeX source download URL for an arXiv paper."""
        arxiv_id_clean = arxiv_id.replace('v1', '').replace('v2', '').replace('v3', '')
        return f"https://arxiv.org/e-print/{arxiv_id_clean}"
    
    async def download_latex_source_async(
        self,
        arxiv_id: str,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> str:
        """Download LaTeX source for a paper."""
        latex_url = self._get_latex_source_url(arxiv_id)
        if not latex_url:
            raise ValueError(f"LaTeX source not available for {arxiv_id}")
        
        paper = self.get_paper_by_id(arxiv_id)
        title = paper.title if paper else arxiv_id
        
        latex_dir = os.path.join(self.download_dir, arxiv_id, 'latex')
        os.makedirs(latex_dir, exist_ok=True)
        
        temp_file = os.path.join(latex_dir, f"{arxiv_id}_source.tar.gz")
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(latex_url) as response:
                    if response.status != 200:
                        raise Exception(f"Failed to download LaTeX source: HTTP {response.status}")
                    
                    total_size = int(response.headers.get('content-length', 0))
                    downloaded = 0
                    
                    progress = DownloadProgress(
                        paper_id=arxiv_id,
                        title=title,
                        status="downloading",
                        progress=0.0,
                        downloaded_bytes=0,
                        total_bytes=total_size
                    )
                    
                    if progress_callback:
                        progress_callback(progress)
                    
                    async with aiofiles.open(temp_file, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            await f.write(chunk)
                            downloaded += len(chunk)
                            
                            if total_size > 0:
                                progress_percentage = (downloaded / total_size) * 100
                            else:
                                progress_percentage = 0
                            
                            progress = DownloadProgress(
                                paper_id=arxiv_id,
                                title=title,
                                status="downloading",
                                progress=progress_percentage,
                                downloaded_bytes=downloaded,
                                total_bytes=total_size
                            )
                            
                            if progress_callback:
                                progress_callback(progress)
                    
                    import tarfile
                    with tarfile.open(temp_file, 'r:gz') as tar:
                        tar.extractall(latex_dir)
                    
                    os.remove(temp_file)
                    
                    progress = DownloadProgress(
                        paper_id=arxiv_id,
                        title=title,
                        status="completed",
                        progress=100.0,
                        downloaded_bytes=downloaded,
                        total_bytes=total_size
                    )
                    
                    if progress_callback:
                        progress_callback(progress)
                    
                    logger.info(f"Successfully downloaded and extracted LaTeX source to: {latex_dir}")
                    return latex_dir
                    
        except Exception as e:
            error_msg = f"Error downloading LaTeX source: {str(e)}"
            logger.error(error_msg)
            
            if progress_callback:
                progress_callback(DownloadProgress(
                    paper_id=arxiv_id,
                    title=title,
                    status="error",
                    progress=0.0,
                    downloaded_bytes=0,
                    total_bytes=0,
                    error_message=error_msg
                ))
            
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            raise
    
    def download_latex_source(
        self,
        arxiv_id: str,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None
    ) -> str:
        """Synchronous wrapper for LaTeX source download."""
        return asyncio.run(self.download_latex_source_async(arxiv_id, progress_callback))
