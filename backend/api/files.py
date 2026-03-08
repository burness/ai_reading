from flask import Blueprint, request, jsonify, send_file, send_from_directory
import os
import logging
from werkzeug.utils import secure_filename
from backend.services.pdf_service import PDFService
from config import Config
from backend.api import api_bp

logger = logging.getLogger(__name__)

files_bp = Blueprint('files', __name__)

pdf_service = None

ALLOWED_EXTENSIONS = {'pdf', 'md', 'txt', 'json'}


def get_pdf_service():
    global pdf_service
    if pdf_service is None:
        pdf_service = PDFService(data_dir=Config.DATA_DIR)
    return pdf_service


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@files_bp.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file part in request'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400
        
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': f'File type not allowed. Allowed types: {", ".join(ALLOWED_EXTENSIONS)}'
            }), 400
        
        filename = secure_filename(file.filename)
        upload_dir = os.path.join(Config.DATA_DIR, 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)
        
        return jsonify({
            'success': True,
            'data': {
                'filename': filename,
                'filepath': filepath,
                'size': os.path.getsize(filepath),
                'message': 'File uploaded successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/upload/pdf', methods=['POST'])
def upload_pdf():
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file part in request'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({
                'success': False,
                'error': 'Only PDF files are allowed'
            }), 400
        
        filename = secure_filename(file.filename)
        papers_dir = os.path.join(Config.DATA_DIR, 'papers')
        os.makedirs(papers_dir, exist_ok=True)
        
        filepath = os.path.join(papers_dir, filename)
        file.save(filepath)
        
        return jsonify({
            'success': True,
            'data': {
                'filename': filename,
                'filepath': filepath,
                'size': os.path.getsize(filepath),
                'message': 'PDF uploaded successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error uploading PDF: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/download/<path:filepath>', methods=['GET'])
def download_file(filepath):
    try:
        full_path = os.path.join(Config.DATA_DIR, filepath)
        
        if not os.path.exists(full_path):
            return jsonify({
                'success': False,
                'error': 'File not found'
            }), 404
        
        if not os.path.abspath(full_path).startswith(os.path.abspath(Config.DATA_DIR)):
            return jsonify({
                'success': False,
                'error': 'Access denied'
            }), 403
        
        return send_file(full_path, as_attachment=True)
        
    except Exception as e:
        logger.error(f"Error downloading file: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/download/pdf/<filename>', methods=['GET'])
def download_pdf(filename):
    try:
        papers_dir = os.path.join(Config.DATA_DIR, 'papers')
        filepath = os.path.join(papers_dir, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        return send_file(filepath, as_attachment=True)
        
    except Exception as e:
        logger.error(f"Error downloading PDF: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/parse/pdf', methods=['POST'])
def parse_pdf():
    try:
        data = request.get_json()
        pdf_path = data.get('pdf_path')
        
        if not pdf_path:
            return jsonify({
                'success': False,
                'error': 'PDF path is required'
            }), 400
        
        if not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        service = get_pdf_service()
        parsed_data = service.parse_pdf(pdf_path)
        
        parsed_data['images'] = [
            {
                'filename': img['filename'],
                'relative_path': img['relative_path'],
                'page_number': img['page_number'],
                'size': img['size']
            }
            for img in parsed_data['images']
        ]
        
        return jsonify({
            'success': True,
            'data': parsed_data
        })
        
    except Exception as e:
        logger.error(f"Error parsing PDF: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/convert/pdf-to-markdown', methods=['POST'])
def convert_pdf_to_markdown():
    try:
        data = request.get_json()
        pdf_path = data.get('pdf_path')
        output_path = data.get('output_path')
        include_tables = data.get('include_tables', False)
        
        if not pdf_path:
            return jsonify({
                'success': False,
                'error': 'PDF path is required'
            }), 400
        
        if not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        service = get_pdf_service()
        
        if include_tables:
            markdown_path, created_files = service.convert_to_markdown_with_tables(
                pdf_path=pdf_path,
                output_path=output_path
            )
        else:
            markdown_path, created_files = service.convert_to_markdown(
                pdf_path=pdf_path,
                output_path=output_path
            )
        
        return jsonify({
            'success': True,
            'data': {
                'markdown_path': markdown_path,
                'created_files': created_files,
                'message': 'PDF converted to Markdown successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error converting PDF to Markdown: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/extract/images', methods=['POST'])
def extract_images():
    try:
        data = request.get_json()
        pdf_path = data.get('pdf_path')
        
        if not pdf_path:
            return jsonify({
                'success': False,
                'error': 'PDF path is required'
            }), 400
        
        if not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        service = get_pdf_service()
        image_paths = service.extract_images(pdf_path)
        
        return jsonify({
            'success': True,
            'data': {
                'images': image_paths,
                'count': len(image_paths),
                'message': 'Images extracted successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error extracting images: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/extract/tables', methods=['POST'])
def extract_tables():
    try:
        data = request.get_json()
        pdf_path = data.get('pdf_path')
        
        if not pdf_path:
            return jsonify({
                'success': False,
                'error': 'PDF path is required'
            }), 400
        
        if not os.path.exists(pdf_path):
            return jsonify({
                'success': False,
                'error': 'PDF file not found'
            }), 404
        
        service = get_pdf_service()
        tables = service.extract_tables(pdf_path)
        
        return jsonify({
            'success': True,
            'data': {
                'tables': tables,
                'count': len(tables),
                'message': 'Tables extracted successfully'
            }
        })
        
    except Exception as e:
        logger.error(f"Error extracting tables: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@files_bp.route('/info', methods=['GET'])
def get_file_info():
    try:
        filepath = request.args.get('path')
        
        if not filepath:
            return jsonify({
                'success': False,
                'error': 'File path is required'
            }), 400
        
        full_path = os.path.join(Config.DATA_DIR, filepath)
        
        if not os.path.exists(full_path):
            return jsonify({
                'success': False,
                'error': 'File not found'
            }), 404
        
        stat = os.stat(full_path)
        
        return jsonify({
            'success': True,
            'data': {
                'path': full_path,
                'size': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'created': stat.st_ctime,
                'modified': stat.st_mtime,
                'is_file': os.path.isfile(full_path),
                'is_dir': os.path.isdir(full_path)
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting file info: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


api_bp.register_blueprint(files_bp, url_prefix='/files')
