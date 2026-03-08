from flask import Blueprint, request, jsonify, send_file
import logging
import os
from backend.services.paper_manager import PaperManager
from backend.services.database import Database
from config import Config
from backend.api import api_bp

logger = logging.getLogger(__name__)

management_bp = Blueprint('management', __name__)

paper_manager = None


def get_paper_manager():
    global paper_manager
    if paper_manager is None:
        paper_manager = PaperManager(
            data_dir=Config.DATA_DIR,
            db_path=Config.DATABASE_PATH
        )
    return paper_manager


@management_bp.route('/papers', methods=['POST'])
def create_paper():
    try:
        data = request.get_json()
        title = data.get('title')
        authors = data.get('authors')
        abstract = data.get('abstract')
        arxiv_id = data.get('arxiv_id')
        tags = data.get('tags')
        
        if not title:
            return jsonify({
                'success': False,
                'error': 'Title is required'
            }), 400
        
        manager = get_paper_manager()
        paper = manager.create_paper(
            title=title,
            authors=authors,
            abstract=abstract,
            arxiv_id=arxiv_id,
            tags=tags
        )
        
        return jsonify({
            'success': True,
            'data': paper,
            'message': 'Paper created successfully'
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating paper: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers', methods=['GET'])
def list_papers():
    try:
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        manager = get_paper_manager()
        papers = manager.list_papers(limit=limit, offset=offset)
        
        return jsonify({
            'success': True,
            'data': {
                'papers': papers,
                'count': len(papers),
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"Error listing papers: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/<int:paper_id>', methods=['GET'])
def get_paper(paper_id):
    try:
        manager = get_paper_manager()
        paper = manager.get_paper(paper_id)
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper {paper_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': paper
        })
        
    except Exception as e:
        logger.error(f"Error getting paper {paper_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/<int:paper_id>', methods=['PUT'])
def update_paper(paper_id):
    try:
        data = request.get_json()
        title = data.get('title')
        authors = data.get('authors')
        abstract = data.get('abstract')
        tags = data.get('tags')
        
        manager = get_paper_manager()
        paper = manager.update_paper(
            paper_id=paper_id,
            title=title,
            authors=authors,
            abstract=abstract,
            tags=tags
        )
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper {paper_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': paper,
            'message': 'Paper updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Error updating paper {paper_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/<int:paper_id>', methods=['DELETE'])
def delete_paper(paper_id):
    try:
        manager = get_paper_manager()
        success = manager.delete_paper(paper_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': f'Paper {paper_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'message': f'Paper {paper_id} deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Error deleting paper {paper_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/search', methods=['GET'])
def search_papers():
    try:
        query = request.args.get('query')
        title = request.args.get('title')
        author = request.args.get('author')
        tags = request.args.getlist('tags')
        limit = request.args.get('limit', 100, type=int)
        
        manager = get_paper_manager()
        papers = manager.search_papers(
            query=query,
            title=title,
            author=author,
            tags=tags if tags else None,
            limit=limit
        )
        
        return jsonify({
            'success': True,
            'data': {
                'papers': papers,
                'count': len(papers),
                'filters': {
                    'query': query,
                    'title': title,
                    'author': author,
                    'tags': tags
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error searching papers: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/tags', methods=['GET'])
def get_all_tags():
    try:
        manager = get_paper_manager()
        tags = manager.get_all_tags()
        
        return jsonify({
            'success': True,
            'data': {
                'tags': tags,
                'count': len(tags)
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting tags: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/filter/tags', methods=['GET'])
def filter_by_tags():
    try:
        tags = request.args.getlist('tags')
        limit = request.args.get('limit', 100, type=int)
        
        if not tags:
            return jsonify({
                'success': False,
                'error': 'At least one tag is required'
            }), 400
        
        manager = get_paper_manager()
        papers = manager.filter_by_tags(tags=tags, limit=limit)
        
        return jsonify({
            'success': True,
            'data': {
                'papers': papers,
                'count': len(papers),
                'tags': tags
            }
        })
        
    except Exception as e:
        logger.error(f"Error filtering by tags: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/arxiv/<arxiv_id>', methods=['GET'])
def get_paper_by_arxiv_id(arxiv_id):
    try:
        manager = get_paper_manager()
        paper = manager.get_paper_by_arxiv_id(arxiv_id)
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper with arXiv ID {arxiv_id} not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': paper
        })
        
    except Exception as e:
        logger.error(f"Error getting paper by arXiv ID {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/<int:paper_id>/pdf', methods=['GET'])
def get_paper_pdf(paper_id):
    try:
        manager = get_paper_manager()
        paper = manager.get_paper(paper_id)
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper {paper_id} not found'
            }), 404
        
        pdf_path = paper.get('pdf_path')
        
        # If PDF doesn't exist in the expected path, try to find it in the root directory
        if not pdf_path or not os.path.exists(pdf_path):
            arxiv_id = paper.get('arxiv_id')
            if arxiv_id:
                # Try to find PDF in the root papers directory
                papers_dir = Config.PAPERS_DIR
                for filename in os.listdir(papers_dir):
                    if filename.startswith(arxiv_id) and filename.endswith('.pdf'):
                        pdf_path = os.path.join(papers_dir, filename)
                        break
        
        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=False,
            download_name=f"{paper.get('title', 'paper')}.pdf"
        )
        
    except Exception as e:
        logger.error(f"Error getting PDF for paper {paper_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@management_bp.route('/papers/<int:paper_id>/pdf/download', methods=['GET'])
def download_paper_pdf(paper_id):
    try:
        manager = get_paper_manager()
        paper = manager.get_paper(paper_id)
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper {paper_id} not found'
            }), 404
        
        pdf_path = paper.get('pdf_path')
        
        # If PDF doesn't exist in the expected path, try to find it in the root directory
        if not pdf_path or not os.path.exists(pdf_path):
            arxiv_id = paper.get('arxiv_id')
            if arxiv_id:
                # Try to find PDF in the root papers directory
                papers_dir = Config.PAPERS_DIR
                for filename in os.listdir(papers_dir):
                    if filename.startswith(arxiv_id) and filename.endswith('.pdf'):
                        pdf_path = os.path.join(papers_dir, filename)
                        break
        
        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"{paper.get('title', 'paper')}.pdf"
        )
        
    except Exception as e:
        logger.error(f"Error downloading PDF for paper {paper_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


api_bp.register_blueprint(management_bp, url_prefix='/management')
