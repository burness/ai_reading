# Backend Services

This directory contains the core business logic services for the AI Reading application.

## Services Overview

### 1. ArXiv Service (`arxiv_service.py`)
Handles all interactions with the arXiv repository.

**Key Features:**
- Search papers by keyword, author, title, or category
- Download PDF files
- **Download LaTeX source code** (new)
- Extract and manage paper metadata
- Batch download support

**Main Classes:**
- `ArxivService`: Main service class for arXiv operations

### 2. PDF Service (`pdf_service.py`)
Handles PDF parsing and conversion.

**Key Features:**
- PDF text extraction with structure preservation
- Image extraction from PDF pages
- Table detection and extraction
- PDF to Markdown conversion
- Metadata extraction

**Main Classes:**
- `PDFService`: Main service class for PDF operations

### 3. LaTeX Service (`latex_service.py`)
Handles LaTeX source parsing and translation.

**Key Features:**
- Parse LaTeX source files
- Extract text segments while preserving formulas
- Extract figures and tables
- **Translate LaTeX with image processing** (new)
- Generate Markdown with embedded images

**Main Classes:**
- `LatexService`: Main service class for LaTeX operations
- `LaTeXParser`: Parse LaTeX structure

**New Methods:**
- `translate_with_images()`: Complete LaTeX translation with image processing
- `process_images()`: Process LaTeX images
- `to_markdown_with_images()`: Generate Markdown with embedded images

### 4. LaTeX Image Processor (`latex_image_processor.py`)
**NEW** - Handles LaTeX image extraction and conversion.

**Key Features:**
- Extract images from LaTeX source
- **Convert vector graphics to PNG** (PDF/EPS/SVG → PNG at 150 DPI)
- Support multiple formats: PNG, JPG, GIF, BMP, PDF, EPS, SVG
- Handle subfigures (fig1_a, fig1_b, etc.)
- Generate consistent naming: `{arxiv_id}_fig{n}_{subfig}.png`

**Main Classes:**
- `LatexImageProcessor`: Process LaTeX images
  - `process_all_images()`: Process all images in LaTeX source
  - `_process_figure()`: Process a single figure environment
  - `_process_standalone_images()`: Process standalone \includegraphics
  - `_convert_to_png()`: Convert vector graphics to PNG
  - `_copy_image()`: Copy raster images

- `LatexTableProcessor`: Process LaTeX tables
  - `convert_tables_to_markdown()`: Convert LaTeX tables to Markdown

**Supported Image Formats:**

| Format | Type | Processing |
|--------|------|------------|
| PNG | Raster | Direct copy |
| JPG/JPEG | Raster | Direct copy |
| GIF | Raster | Direct copy |
| BMP | Raster | Direct copy |
| PDF | Vector | Convert to PNG (150 DPI) |
| EPS | Vector | Convert to PNG (150 DPI) |
| SVG | Vector | Convert to PNG (150 DPI) |

**Image Naming Convention:**
- Single figure: `{arxiv_id}_fig1.png`
- Subfigures: `{arxiv_id}_fig2_a.png`, `{arxiv_id}_fig2_b.png`

**Dependencies:**
- poppler-utils (pdftoppm) - for PDF conversion
- ImageMagick - for EPS conversion
- Inkscape - for SVG conversion

**Installation:**
```bash
# macOS
brew install poppler imagemagick inkscape

# Ubuntu/Debian
sudo apt-get install poppler-utils imagemagick inkscape
```

### 5. Translation Service (`translation_service.py`)
Handles AI-powered translation.

**Key Features:**
- OpenAI API integration
- **Local LLM support** (API Key can be empty)
- Text segmentation for long documents
- Translation caching
- Progress tracking
- Language detection

**Main Classes:**
- `TranslationService`: Main service class for translation

**Configuration:**
```python
# OpenAI
TranslationService(api_key="sk-...", model="gpt-4")

# Local LLM (e.g., Ollama)
TranslationService(api_key="", base_url="http://localhost:11434/v1", model="llama2")
```

### 6. Paper Manager (`paper_manager.py`)
Handles local paper storage and management.

**Key Features:**
- SQLite database operations
- Paper CRUD operations
- Tag management
- Search and filter
- Metadata management

**Main Classes:**
- `PaperManager`: Main service class for paper management

## Usage Examples

### Download Paper with LaTeX

```python
from backend.services.arxiv_service import ArxivService

arxiv_service = ArxivService()

# Download PDF
arxiv_service.download_paper("2301.00001")

# Download LaTeX source
arxiv_service.download_latex_source("2301.00001")
```

### Translate LaTeX with Images

```python
from backend.services.latex_service import LatexService
from backend.services.translation_service import TranslationService

# Setup services
latex_service = LatexService()
translation_service = TranslationService(
    api_key="your-api-key",
    model="gpt-4"
)

# Translate with image processing
result = latex_service.translate_with_images(
    latex_path="/data/papers/2301.00001/latex",
    arxiv_id="2301.00001",
    source_lang="en",
    target_lang="zh",
    translation_service=translation_service
)

# Access results
print(result['markdown_content'])  # Markdown with embedded images
print(result['image_map'])         # Image path mapping
print(result['stats'])             # Translation statistics
```

### Process Images Only

```python
from backend.services.latex_image_processor import LatexImageProcessor

processor = LatexImageProcessor(dpi=150)

# Process all images
image_map = processor.process_all_images(
    latex_dir="/data/papers/2301.00001/latex",
    arxiv_id="2301.00001",
    figures_data=[...]  # From LaTeX parser
)

# image_map: {"figures/original.png": "data/papers/2301.00001/images/2301.00001_fig1.png"}
```

## Service Dependencies

```
arxiv_service
    └── (no dependencies)

pdf_service
    └── (no dependencies)

latex_image_processor
    └── (no dependencies)

latex_service
    ├── latex_image_processor
    └── translation_service

translation_service
    └── (no dependencies)

paper_manager
    └── (no dependencies)
```

## Error Handling

All services use consistent error handling:

```python
try:
    result = service.some_operation()
except Exception as e:
    logger.error(f"Operation failed: {e}")
    # Handle error appropriately
```

## Logging

All services use Python's logging module:

```python
import logging

logger = logging.getLogger(__name__)
logger.info("Information message")
logger.error("Error message")
```

Logs are written to `logs/` directory.
