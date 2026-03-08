from flask import Blueprint, request, jsonify
import logging
import os
from backend.services.summary_service import SummaryService
from backend.services.pdf_service import PDFService
from backend.services.arxiv_service import ArxivService
from backend.api import api_bp
from config import Config

logger = logging.getLogger(__name__)

summary_bp = Blueprint('summary', __name__)

summary_service = None
pdf_service = None
arxiv_service = None


def get_summary_service():
    global summary_service
    if summary_service is None:
        summary_service = SummaryService()
    return summary_service


def get_pdf_service():
    global pdf_service
    if pdf_service is None:
        pdf_service = PDFService()
    return pdf_service


def get_arxiv_service():
    global arxiv_service
    if arxiv_service is None:
        arxiv_service = ArxivService()
    return arxiv_service


@summary_bp.route('/generate', methods=['POST'])
def generate_summary():
    try:
        data = request.get_json()
        text = data.get('text', '')
        summary_type = data.get('summary_type', 'comprehensive')
        language = data.get('language', 'zh')
        
        logger.info(f"Generate summary request - language: {language}, summary_type: {summary_type}")
        
        if not text:
            return jsonify({
                'success': False,
                'error': 'Text is required'
            }), 400
        
        service = get_summary_service()
        result = service.generate_summary(
            text=text,
            summary_type=summary_type,
            language=language
        )
        
        return jsonify({
            'success': result['success'],
            'data': {
                'summary': result['summary'],
                'summary_type': result.get('summary_type'),
                'segments_count': result.get('segments_count'),
                'cached': result.get('cached'),
                'progress': result.get('progress'),
                'errors': result.get('errors')
            }
        })
        
    except Exception as e:
        logger.error(f"Error generating summary: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@summary_bp.route('/summary-types', methods=['GET'])
def get_supported_summary_types():
    try:
        service = get_summary_service()
        summary_types = service.get_supported_summary_types()
        
        return jsonify({
            'success': True,
            'data': {
                'summary_types': summary_types
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting supported summary types: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@summary_bp.route('/cache/clear', methods=['POST'])
def clear_cache():
    try:
        service = get_summary_service()
        result = service.clear_cache()
        
        return jsonify({
            'success': result['success'],
            'message': result['message']
        })
        
    except Exception as e:
        logger.error(f"Error clearing cache: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@summary_bp.route('/summarize-paper/<arxiv_id>', methods=['POST'])
def summarize_paper(arxiv_id):
    try:
        data = request.get_json() or {}
        summary_type = data.get('summary_type', 'comprehensive')
        language = data.get('language', 'zh')

        logger.info(f"Summarize paper request - arxiv_id: {arxiv_id}, language: {language}, summary_type: {summary_type}")

        # Get API configuration from request (frontend settings)
        api_key = data.get('api_key')
        model = data.get('model')
        base_url = data.get('base_url')

        arxiv_svc = get_arxiv_service()
        pdf_svc = get_pdf_service()
        # Pass API configuration to summary service
        summary_svc = SummaryService(
            api_key=api_key,
            model=model,
            base_url=base_url
        )
        
        papers_dir = os.path.join(Config.DATA_DIR, 'papers')
        pdf_filename = f"{arxiv_id}.pdf"
        pdf_path = None
        
        for filename in os.listdir(papers_dir):
            if filename.startswith(arxiv_id) and filename.endswith('.pdf'):
                pdf_path = os.path.join(papers_dir, filename)
                break
        
        if not pdf_path or not os.path.exists(pdf_path):
            logger.info(f"PDF not found for {arxiv_id}, downloading...")
            
            def progress_callback(progress):
                logger.info(f"Download progress: {progress.to_dict()}")
            
            pdf_path = arxiv_svc.download_paper(arxiv_id, progress_callback)
        
        logger.info(f"Parsing PDF: {pdf_path}")
        parsed_pdf = pdf_svc.parse_pdf(pdf_path)

        text_content = []
        for page in parsed_pdf['content']:
            for block in page['blocks']:
                # Include all text-based block types (not just 'text')
                block_type = block.get('type', '')
                if block_type in ['text', 'paragraph', 'heading', 'title', 'list_item', 'numbered_list']:
                    text_content.append(block.get('text', ''))
        
        full_text = '\n\n'.join(text_content)
        
        if not full_text.strip():
            return jsonify({
                'success': False,
                'error': 'No text content found in PDF'
            }), 400
        
        logger.info(f"Starting summary generation for {arxiv_id} with language: {language}")
        
        def summary_progress_callback(progress_info):
            logger.info(f"Summary progress: {progress_info}")
        
        summary_result = summary_svc.generate_summary(
            text=full_text,
            summary_type=summary_type,
            language=language,
            progress_callback=summary_progress_callback
        )
        
        if not summary_result['success']:
            return jsonify({
                'success': False,
                'error': 'Summary generation failed',
                'details': summary_result.get('errors')
            }), 500
        
        summaries_dir = os.path.join(Config.DATA_DIR, 'summaries')
        os.makedirs(summaries_dir, exist_ok=True)
        
        md_filename = f"{arxiv_id}_summary_{summary_type}.md"
        md_path = os.path.join(summaries_dir, md_filename)
        
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"# Summary: {parsed_pdf['metadata'].get('title', arxiv_id)}\n\n")
            f.write(f"**Original arXiv ID:** {arxiv_id}\n\n")
            f.write(f"**Summary Type:** {summary_type}\n\n")
            f.write(f"**Language:** {language}\n\n")
            f.write("---\n\n")
            f.write(summary_result['summary'])
        
        logger.info(f"Summary saved to: {md_path}")
        
        return jsonify({
            'success': True,
            'data': {
                'arxiv_id': arxiv_id,
                'summary': summary_result['summary'],
                'summary_type': summary_result['summary_type'],
                'segments_count': summary_result['segments_count'],
                'cached': summary_result.get('cached'),
                'progress': summary_result.get('progress', {'progress_percent': 100}),
                'markdown_path': md_path,
                'metadata': parsed_pdf['metadata'],
                'language': language
            }
        })
        
    except Exception as e:
        logger.error(f"Error summarizing paper {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


api_bp.register_blueprint(summary_bp, url_prefix='/summary')
