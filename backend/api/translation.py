from flask import Blueprint, request, jsonify
import logging
import os
from backend.services.translation_service import TranslationService
from backend.services.pdf_service import PDFService
from backend.services.arxiv_service import ArxivService
from backend.services.latex_service import LatexService
from backend.api import api_bp
from config import Config

logger = logging.getLogger(__name__)

translation_bp = Blueprint('translation', __name__)

translation_service = None
pdf_service = None
arxiv_service = None


def get_translation_service():
    global translation_service
    if translation_service is None:
        translation_service = TranslationService()
    return translation_service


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


@translation_bp.route('/translate', methods=['POST'])
def translate_text():
    try:
        data = request.get_json()
        text = data.get('text', '')
        source_lang = data.get('source_lang')
        target_lang = data.get('target_lang')
        
        if not text:
            return jsonify({
                'success': False,
                'error': 'Text is required'
            }), 400
        
        service = get_translation_service()
        result = service.translate(
            text=text,
            source_lang=source_lang,
            target_lang=target_lang
        )
        
        return jsonify({
            'success': result['success'],
            'data': {
                'translation': result['translation'],
                'source_lang': result.get('source_lang'),
                'target_lang': result.get('target_lang'),
                'segments_count': result.get('segments_count'),
                'cached_segments': result.get('cached_segments'),
                'progress': result.get('progress'),
                'errors': result.get('errors')
            }
        })
        
    except Exception as e:
        logger.error(f"Error translating text: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/translate/batch', methods=['POST'])
def translate_batch():
    try:
        data = request.get_json()
        texts = data.get('texts', [])
        source_lang = data.get('source_lang')
        target_lang = data.get('target_lang')
        
        if not texts:
            return jsonify({
                'success': False,
                'error': 'Texts list is required'
            }), 400
        
        service = get_translation_service()
        results = service.translate_batch(
            texts=texts,
            source_lang=source_lang,
            target_lang=target_lang
        )
        
        return jsonify({
            'success': True,
            'data': {
                'results': results,
                'total': len(texts)
            }
        })
        
    except Exception as e:
        logger.error(f"Error in batch translation: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/languages', methods=['GET'])
def get_supported_languages():
    try:
        service = get_translation_service()
        languages = service.get_supported_languages()
        
        return jsonify({
            'success': True,
            'data': {
                'languages': languages
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting supported languages: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/cache/clear', methods=['POST'])
def clear_cache():
    try:
        service = get_translation_service()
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


@translation_bp.route('/detect-language', methods=['POST'])
def detect_language():
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({
                'success': False,
                'error': 'Text is required'
            }), 400
        
        service = get_translation_service()
        detected_lang = service._detect_language(text)
        
        return jsonify({
            'success': True,
            'data': {
                'detected_language': detected_lang,
                'text_sample': text[:100] if len(text) > 100 else text
            }
        })
        
    except Exception as e:
        logger.error(f"Error detecting language: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/translate-paper/<arxiv_id>', methods=['POST'])
def translate_paper(arxiv_id):
    try:
        data = request.get_json() or {}
        source_lang = data.get('source_lang', 'en')
        target_lang = data.get('target_lang', 'zh')

        # Get API configuration from request (frontend settings)
        api_key = data.get('api_key')
        model = data.get('model')
        base_url = data.get('base_url')

        arxiv_svc = get_arxiv_service()
        pdf_svc = get_pdf_service()
        # Pass API configuration to translation service
        translation_svc = TranslationService(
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
        
        logger.info(f"Starting translation for {arxiv_id}")
        
        def translation_progress_callback(progress_info):
            logger.info(f"Translation progress: {progress_info}")
        
        translation_result = translation_svc.translate(
            text=full_text,
            source_lang=source_lang,
            target_lang=target_lang,
            progress_callback=translation_progress_callback
        )
        
        if not translation_result['success']:
            return jsonify({
                'success': False,
                'error': 'Translation failed',
                'details': translation_result.get('errors')
            }), 500
        
        translations_dir = os.path.join(Config.DATA_DIR, 'translations')
        os.makedirs(translations_dir, exist_ok=True)
        
        md_filename = f"{arxiv_id}_translated.md"
        md_path = os.path.join(translations_dir, md_filename)
        
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"# {parsed_pdf['metadata'].get('title', arxiv_id)}\n\n")
            f.write(f"**Original arXiv ID:** {arxiv_id}\n\n")
            f.write(f"**Translation:** {source_lang} → {target_lang}\n\n")
            f.write("---\n\n")
            f.write(translation_result['translation'])
        
        logger.info(f"Translation saved to: {md_path}")
        
        return jsonify({
            'success': True,
            'data': {
                'arxiv_id': arxiv_id,
                'translation': translation_result['translation'],
                'source_lang': translation_result['source_lang'],
                'target_lang': translation_result['target_lang'],
                'segments_count': translation_result['segments_count'],
                'cached_segments': translation_result['cached_segments'],
                'progress': translation_result['progress'],
                'markdown_path': md_path,
                'metadata': parsed_pdf['metadata']
            }
        })
        
    except Exception as e:
        logger.error(f"Error translating paper {arxiv_id}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/translate-latex/<path:latex_path>', methods=['POST'])
def translate_latex(latex_path):
    try:
        data = request.get_json() or {}
        source_lang = data.get('source_lang', 'en')
        target_lang = data.get('target_lang', 'zh')
        api_key = data.get('api_key')
        model = data.get('model')
        base_url = data.get('base_url')

        # Ensure the path starts with /
        if not latex_path.startswith('/'):
            latex_path = '/' + latex_path
        
        logger.info(f"Translating LaTeX from path: {latex_path}")
        
        latex_service = LatexService()
        
        # 提取arxiv_id
        arxiv_id = Path(latex_path).name
        logger.info(f"Extracted arxiv_id: {arxiv_id}")

        # 设置翻译服务
        if api_key or base_url:
            from backend.services.translation_service import TranslationService
            translation_service = TranslationService(
                api_key=api_key if api_key else None,
                model=model,
                base_url=base_url
            )
        else:
            translation_service = latex_service.translation_service
            if translation_service is None:
                from backend.services.translation_service import TranslationService
                translation_service = TranslationService()
        
        # 使用新的translate_with_images方法
        logger.info(f"Starting enhanced LaTeX translation with images for {arxiv_id}")
        result = latex_service.translate_with_images(
            latex_path=latex_path,
            arxiv_id=arxiv_id,
            source_lang=source_lang,
            target_lang=target_lang,
            translation_service=translation_service
        )
        
        if not result.get('success'):
            return jsonify({
                'success': False,
                'error': 'Translation failed'
            }), 500

        return jsonify({
            'success': True,
            'data': {
                'latex_path': latex_path,
                'arxiv_id': arxiv_id,
                'metadata': result.get('metadata', {}),
                'images': list(result.get('image_map', {}).keys()),
                'image_map': result.get('image_map', {}),
                'figures': result.get('figures', []),
                'tables': result.get('tables', []),
                'translated_segments': result.get('translated_segments', []),
                'markdown_content': result.get('markdown_content', ''),
                'md_path': result.get('markdown_path', ''),
                'stats': result.get('stats', {})
            }
        })

    except Exception as e:
        logger.error(f"Error translating LaTeX {latex_path}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@translation_bp.route('/parse-latex/<path:latex_path>', methods=['GET'])
def parse_latex(latex_path):
    try:
        # Ensure the path starts with /
        if not latex_path.startswith('/'):
            latex_path = '/' + latex_path
        
        logger.info(f"Parsing LaTeX from path: {latex_path}")
        
        latex_service = LatexService()
        parsed = latex_service.parse_latex_file(latex_path)
        
        return jsonify({
            'success': True,
            'data': {
                'latex_path': latex_path,
                'metadata': parsed.get('metadata', {}),
                'images': parsed.get('images', []),
                'figures': parsed.get('figures', []),
                'tables': parsed.get('tables', []),
                'text_segments': parsed.get('text_segments', []),
                'stats': {
                    'total_segments': len(parsed.get('text_segments', [])),
                    'total_images': len(parsed.get('images', [])),
                    'total_figures': len(parsed.get('figures', [])),
                    'total_tables': len(parsed.get('tables', []))
                }
            }
        })
    
    except Exception as e:
        logger.error(f"Error parsing LaTeX {latex_path}: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


api_bp.register_blueprint(translation_bp, url_prefix='/translation')
