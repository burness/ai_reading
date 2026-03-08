from flask import Flask, jsonify, render_template
from flask_cors import CORS
import os
import sys
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    frontend_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend')
    app = Flask(__name__, 
                static_folder=os.path.join(frontend_dir, 'static'),
                static_url_path='/static',
                template_folder=os.path.join(frontend_dir, 'templates'))
    app.config.from_object(config_class)
    
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    Config.init_app()
    
    from backend.api import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    @app.route('/')
    @app.route('/index.html')
    def index():
        return render_template('index.html')
    
    @app.route('/translation.html')
    def translation():
        return render_template('translation.html')
    
    @app.route('/library.html')
    def library():
        return render_template('library.html')
    
    @app.route('/settings.html')
    def settings():
        return render_template('settings.html')
    
    @app.route('/summary.html')
    def summary():
        return render_template('summary.html')
    
    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({
            'success': False,
            'error': 'Resource not found',
            'status_code': 404
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'status_code': 500
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        logger.error(f"Unhandled exception: {str(error)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(error),
            'status_code': 500
        }), 500
    
    @app.route('/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'version': '1.0.0'
        })
    
    @app.route('/translation')
    def translation_no_ext():
        return render_template('translation.html')
    
    @app.route('/library')
    def library_no_ext():
        return render_template('library.html')
    
    @app.route('/settings')
    def settings_no_ext():
        return render_template('settings.html')
    
    @app.route('/summary')
    def summary_no_ext():
        return render_template('summary.html')
    
    logger.info("Flask application initialized successfully")
    
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=True
    )
