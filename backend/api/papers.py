from flask import Blueprint, request, jsonify
import asyncio
import logging
from backend.services.arxiv_service import ArxivService
from backend.services.paper_manager import PaperManager
from backend.api import api_bp
from config import Config

logger = logging.getLogger(__name__)

papers_bp = Blueprint('papers', __name__)

arxiv_service = None
paper_manager = None


def get_arxiv_service():
    global arxiv_service
    if arxiv_service is None:
        arxiv_service = ArxivService()
    return arxiv_service


def get_paper_manager():
    global paper_manager
    if paper_manager is None:
        paper_manager = PaperManager(Config.DATA_DIR, Config.DB_PATH)
    return paper_manager


@papers_bp.route('/search', methods=['GET'])
def search_papers():
    try:
        query = request.args.get('query', '')
        max_results = request.args.get('max_results', 10, type=int)
        sort_by = request.args.get('sort_by', 'relevance')
        sort_order = request.args.get('sort_order', 'descending')
        
        if not query:
            return jsonify({
                'success': False,
                'error': 'Query parameter is required'
            }), 400
        
        service = get_arxiv_service()
        papers = service.search_papers(
            query=query,
            max_results=max_results,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return jsonify({
            'success': True,
            'data': {
                'papers': [paper.to_dict() for paper in papers],
                'count': len(papers),
                'query': query
            }
        })
        
    except Exception as e:
        logger.error(f"Error searching papers: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/search/author', methods=['GET'])
def search_by_author():
    try:
        author = request.args.get('author', '')
        max_results = request.args.get('max_results', 10, type=int)
        
        if not author:
            return jsonify({
                'success': False,
                'error': 'Author parameter is required'
            }), 400
        
        service = get_arxiv_service()
        papers = service.search_by_author(author, max_results)
        
        return jsonify({
            'success': True,
            'data': {
                'papers': [paper.to_dict() for paper in papers],
                'count': len(papers),
                'author': author
            }
        })
        
    except Exception as e:
        logger.error(f"Error searching by author: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/search/title', methods=['GET'])
def search_by_title():
    try:
        title = request.args.get('title', '')
        max_results = request.args.get('max_results', 10, type=int)
        
        if not title:
            return jsonify({
                'success': False,
                'error': 'Title parameter is required'
            }), 400
        
        service = get_arxiv_service()
        papers = service.search_by_title(title, max_results)
        
        return jsonify({
            'success': True,
            'data': {
                'papers': [paper.to_dict() for paper in papers],
                'count': len(papers),
                'title': title
            }
        })
        
    except Exception as e:
        logger.error(f"Error searching by title: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/search/category', methods=['GET'])
def search_by_category():
    try:
        category = request.args.get('category', '')
        max_results = request.args.get('max_results', 10, type=int)
        
        if not category:
            return jsonify({
                'success': False,
                'error': 'Category parameter is required'
            }), 400
        
        service = get_arxiv_service()
        papers = service.search_by_category(category, max_results)
        
        return jsonify({
            'success': True,
            'data': {
                'papers': [paper.to_dict() for paper in papers],
                'count': len(papers),
                'category': category
            }
        })
        
    except Exception as e:
        logger.error(f"Error searching by category: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/<arxiv_id>', methods=['GET'])
def get_paper(arxiv_id):
    try:
        service = get_arxiv_service()
        paper = service.get_paper_by_id(arxiv_id)
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper {arxiv_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': paper.to_dict()
        })
        
    except Exception as e:
        logger.error(f"Error getting paper {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/download/<arxiv_id>', methods=['POST'])
def download_paper(arxiv_id):
    try:
        arxiv_svc = get_arxiv_service()
        paper_mgr = get_paper_manager()
        
        def progress_callback(progress):
            logger.info(f"Download progress: {progress.to_dict()}")
        
        filepath = arxiv_svc.download_paper(arxiv_id, progress_callback)
        
        existing_paper = paper_mgr.get_paper_by_arxiv_id(arxiv_id)
        if existing_paper:
            logger.info(f"Paper {arxiv_id} already exists in library with ID {existing_paper['id']}")
            return jsonify({
                'success': True,
                'data': {
                    'arxiv_id': arxiv_id,
                    'filepath': filepath,
                    'paper_id': existing_paper['id'],
                    'message': 'Paper downloaded successfully and already in library'
                }
            })
        
        metadata = arxiv_svc.get_paper_metadata(arxiv_id)
        
        if metadata:
            paper = paper_mgr.create_paper(
                title=metadata.get('title', f'Paper {arxiv_id}'),
                authors=metadata.get('authors', []),
                abstract=metadata.get('abstract', ''),
                arxiv_id=arxiv_id,
                tags=metadata.get('categories', [])
            )
            logger.info(f"Added paper {arxiv_id} to library with ID {paper['id']}")
        else:
            paper = paper_mgr.create_paper(
                title=f'Paper {arxiv_id}',
                arxiv_id=arxiv_id
            )
            logger.info(f"Added paper {arxiv_id} to library with ID {paper['id']} (minimal metadata)")
        
        # Move downloaded PDF to the correct subdirectory
        import shutil
        import os
        old_filepath = filepath
        new_filepath = paper['pdf_path']
        
        if os.path.exists(old_filepath) and not os.path.exists(new_filepath):
            os.makedirs(os.path.dirname(new_filepath), exist_ok=True)
            shutil.move(old_filepath, new_filepath)
            logger.info(f"Moved PDF from {old_filepath} to {new_filepath}")
        
        return jsonify({
            'success': True,
            'data': {
                'arxiv_id': arxiv_id,
                'filepath': new_filepath,
                'paper_id': paper['id'],
                'message': 'Paper downloaded and added to library successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error downloading paper {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/download/batch', methods=['POST'])
def download_papers_batch():
    try:
        data = request.get_json()
        arxiv_ids = data.get('arxiv_ids', [])
        
        if not arxiv_ids:
            return jsonify({
                'success': False,
                'error': 'arxiv_ids list is required'
            }), 400
        
        arxiv_svc = get_arxiv_service()
        paper_mgr = get_paper_manager()
        
        def progress_callback(progress):
            logger.info(f"Batch download progress: {progress.to_dict()}")
        
        results = arxiv_svc.download_papers_batch(arxiv_ids, progress_callback)
        
        added_count = 0
        import shutil
        import os
        for arxiv_id, filepath in results.items():
            if filepath:
                existing_paper = paper_mgr.get_paper_by_arxiv_id(arxiv_id)
                if not existing_paper:
                    metadata = arxiv_svc.get_paper_metadata(arxiv_id)
                    if metadata:
                        paper = paper_mgr.create_paper(
                            title=metadata.get('title', f'Paper {arxiv_id}'),
                            authors=metadata.get('authors', []),
                            abstract=metadata.get('abstract', ''),
                            arxiv_id=arxiv_id,
                            tags=metadata.get('categories', [])
                        )
                    else:
                        paper = paper_mgr.create_paper(
                            title=f'Paper {arxiv_id}',
                            arxiv_id=arxiv_id
                        )
                    added_count += 1
                    
                    # Move downloaded PDF to the correct subdirectory
                    old_filepath = filepath
                    new_filepath = paper['pdf_path']
                    
                    if os.path.exists(old_filepath) and not os.path.exists(new_filepath):
                        os.makedirs(os.path.dirname(new_filepath), exist_ok=True)
                        shutil.move(old_filepath, new_filepath)
                        logger.info(f"Moved PDF from {old_filepath} to {new_filepath}")
                        results[arxiv_id] = new_filepath
        
        return jsonify({
            'success': True,
            'data': {
                'results': results,
                'total': len(arxiv_ids),
                'successful': sum(1 for v in results.values() if v is not None),
                'added_to_library': added_count
            }
        })
        
    except Exception as e:
        logger.error(f"Error in batch download: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/downloaded', methods=['GET'])
def list_downloaded_papers():
    try:
        service = get_arxiv_service()
        papers = service.list_downloaded_papers()
        
        return jsonify({
            'success': True,
            'data': {
                'papers': papers,
                'count': len(papers)
            }
        })
        
    except Exception as e:
        logger.error(f"Error listing downloaded papers: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/metadata/<arxiv_id>', methods=['GET'])
def get_paper_metadata(arxiv_id):
    try:
        service = get_arxiv_service()
        metadata = service.get_paper_metadata(arxiv_id)
        
        if not metadata:
            return jsonify({
                'success': False,
                'error': f'Paper {arxiv_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': metadata
        })
        
    except Exception as e:
        logger.error(f"Error getting metadata for {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/metadata/<arxiv_id>/save', methods=['POST'])
def save_paper_metadata(arxiv_id):
    try:
        service = get_arxiv_service()
        metadata_file = service.save_paper_metadata(arxiv_id)
        
        return jsonify({
            'success': True,
            'data': {
                'arxiv_id': arxiv_id,
                'metadata_file': metadata_file,
                'message': 'Metadata saved successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error saving metadata for {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/latex/check/<arxiv_id>', methods=['GET'])
def check_latex_source(arxiv_id):
    """Check if LaTeX source is available for a paper."""
    try:
        logger.info(f"Checking LaTeX source availability for {arxiv_id}")
        service = get_arxiv_service()
        has_latex = service.check_latex_source_available(arxiv_id)
        logger.info(f"LaTeX source available for {arxiv_id}: {has_latex}")
        
        return jsonify({
            'success': True,
            'has_latex': has_latex,
            'arxiv_id': arxiv_id
        })
        
    except Exception as e:
        logger.error(f"Error checking LaTeX source for {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@papers_bp.route('/latex/download/<arxiv_id>', methods=['POST'])
def download_latex_source(arxiv_id):
    """Download LaTeX source for a paper."""
    try:
        logger.info(f"Downloading LaTeX source for {arxiv_id}")
        service = get_arxiv_service()
        
        latex_dir = service.download_latex_source(arxiv_id)
        logger.info(f"LaTeX source downloaded to {latex_dir} for {arxiv_id}")
        
        return jsonify({
            'success': True,
            'arxiv_id': arxiv_id,
            'latex_path': latex_dir,
            'message': 'LaTeX source downloaded successfully'
        })
        
    except Exception as e:
        logger.error(f"Error downloading LaTeX source for {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


api_bp.register_blueprint(papers_bp, url_prefix='/papers')
