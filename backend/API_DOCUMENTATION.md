# AI Reading - Web API 文档

## 概述

AI Reading Web API 提供了一套完整的RESTful接口，用于论文搜索、下载、翻译和管理。

**基础URL**: `http://localhost:5001/api`

**认证**: 当前版本暂无认证要求

**响应格式**: JSON

---

## 通用响应格式

所有API接口都遵循统一的响应格式：

### 成功响应
```json
{
  "success": true,
  "data": {
    // 返回的数据
  }
}
```

### 错误响应
```json
{
  "success": false,
  "error": "错误描述信息"
}
```

---

## 1. 论文搜索与下载 API (`/api/papers`)

### 1.1 搜索论文

**GET** `/api/papers/search`

**查询参数**:
- `query` (string, 必需): 搜索关键词
- `max_results` (int, 可选): 最大返回数量，默认10
- `sort_by` (string, 可选): 排序方式 (relevance/lastUpdatedDate/submittedDate)，默认relevance
- `sort_order` (string, 可选): 排序顺序 (ascending/descending)，默认descending

**示例请求**:
```bash
GET /api/papers/search?query=machine%20learning&max_results=5
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "papers": [
      {
        "arxiv_id": "2301.00001",
        "title": "Paper Title",
        "authors": ["Author 1", "Author 2"],
        "abstract": "Abstract text...",
        "published_date": "2023-01-01 00:00:00",
        "updated_date": "2023-01-02 00:00:00",
        "categories": ["cs.AI", "cs.LG"],
        "pdf_url": "https://arxiv.org/pdf/2301.00001",
        "entry_url": "https://arxiv.org/abs/2301.00001",
        "primary_category": "cs.AI"
      }
    ],
    "count": 1,
    "query": "machine learning"
  }
}
```

### 1.2 按作者搜索

**GET** `/api/papers/search/author`

**查询参数**:
- `author` (string, 必需): 作者姓名
- `max_results` (int, 可选): 最大返回数量，默认10

### 1.3 按标题搜索

**GET** `/api/papers/search/title`

**查询参数**:
- `title` (string, 必需): 标题关键词
- `max_results` (int, 可选): 最大返回数量，默认10

### 1.4 按分类搜索

**GET** `/api/papers/search/category`

**查询参数**:
- `category` (string, 必需): arXiv分类 (如 cs.AI, cs.LG)
- `max_results` (int, 可选): 最大返回数量，默认10

### 1.5 获取论文详情

**GET** `/api/papers/<arxiv_id>`

**路径参数**:
- `arxiv_id`: arXiv论文ID

**示例请求**:
```bash
GET /api/papers/2301.00001
```

### 1.6 下载论文

**POST** `/api/papers/download/<arxiv_id>`

**路径参数**:
- `arxiv_id`: arXiv论文ID

**响应示例**:
```json
{
  "success": true,
  "data": {
    "arxiv_id": "2301.00001",
    "filepath": "/path/to/paper.pdf",
    "message": "Paper downloaded successfully"
  }
}
```

### 1.7 批量下载论文

**POST** `/api/papers/download/batch`

**请求体**:
```json
{
  "arxiv_ids": ["2301.00001", "2301.00002", "2301.00003"]
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "results": {
      "2301.00001": "/path/to/paper1.pdf",
      "2301.00002": "/path/to/paper2.pdf",
      "2301.00003": null
    },
    "total": 3,
    "successful": 2
  }
}
```

### 1.8 获取已下载论文列表

**GET** `/api/papers/downloaded`

### 1.9 获取论文元数据

**GET** `/api/papers/metadata/<arxiv_id>`

### 1.10 保存论文元数据

**POST** `/api/papers/metadata/<arxiv_id>/save`

---

## 2. LaTeX源码 API (`/api/papers/latex`)

### 2.1 检查LaTeX源码可用性

**GET** `/api/papers/latex/check/<arxiv_id>`

**路径参数**:
- `arxiv_id`: arXiv论文ID

**响应示例**:
```json
{
  "success": true,
  "has_latex": true,
  "arxiv_id": "2301.00001"
}
```

### 2.2 下载LaTeX源码

**POST** `/api/papers/latex/download/<arxiv_id>`

**路径参数**:
- `arxiv_id`: arXiv论文ID

**响应示例**:
```json
{
  "success": true,
  "data": {
    "arxiv_id": "2301.00001",
    "latex_path": "/path/to/latex/source",
    "message": "LaTeX source downloaded successfully"
  }
}
```

---

## 3. 翻译 API (`/api/translation`)

### 3.1 翻译文本

**POST** `/api/translation/translate`

**请求体**:
```json
{
  "text": "This is a text to translate.",
  "source_lang": "en",
  "target_lang": "zh"
}
```

**参数说明**:
- `text` (string, 必需): 要翻译的文本
- `source_lang` (string, 可选): 源语言代码 (zh/en)，不提供则自动检测
- `target_lang` (string, 可选): 目标语言代码，不提供则自动选择

**响应示例**:
```json
{
  "success": true,
  "data": {
    "translation": "这是要翻译的文本。",
    "source_lang": "en",
    "target_lang": "zh",
    "segments_count": 1,
    "cached_segments": 0,
    "progress": {
      "total_segments": 1,
      "completed_segments": 1,
      "progress_percent": 100.0,
      "elapsed_time": 2.5,
      "estimated_remaining_time": 0.0
    }
  }
}
```

### 3.2 批量翻译

**POST** `/api/translation/translate/batch`

**请求体**:
```json
{
  "texts": [
    "First text to translate.",
    "Second text to translate."
  ],
  "source_lang": "en",
  "target_lang": "zh"
}
```

### 3.3 获取支持的语言

**GET** `/api/translation/languages`

**响应示例**:
```json
{
  "success": true,
  "data": {
    "languages": [
      {"code": "zh", "name": "Chinese", "native_name": "中文"},
      {"code": "en", "name": "English", "native_name": "English"}
    ]
  }
}
```

### 3.4 清除翻译缓存

**POST** `/api/translation/cache/clear`

### 3.5 检测语言

**POST** `/api/translation/detect-language`

**请求体**:
```json
{
  "text": "这是一段中文文本。"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "detected_language": "zh",
    "text_sample": "这是一段中文文本。"
  }
}
```

### 3.6 翻译论文（PDF）

**POST** `/api/translation/translate-paper/<arxiv_id>`

**路径参数**:
- `arxiv_id`: arXiv论文ID

**请求体**:
```json
{
  "source_lang": "en",
  "target_lang": "zh",
  "api_key": "optional-api-key",
  "model": "gpt-4",
  "base_url": "https://api.openai.com/v1"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "arxiv_id": "2301.00001",
    "translation": "翻译后的文本...",
    "source_lang": "en",
    "target_lang": "zh",
    "segments_count": 10,
    "cached_segments": 2,
    "progress": {
      "total_segments": 10,
      "completed_segments": 10,
      "progress_percent": 100.0,
      "elapsed_time": 25.5,
      "estimated_remaining_time": 0.0
    },
    "markdown_path": "/path/to/translated.md",
    "metadata": {
      "title": "Paper Title",
      "author": "Author Name"
    }
  }
}
```

### 3.7 翻译LaTeX源码（推荐）

**POST** `/api/translation/translate-latex/<path:latex_path>`

**路径参数**:
- `latex_path`: LaTeX源文件目录路径（相对于根目录）

**请求体**:
```json
{
  "source_lang": "en",
  "target_lang": "zh",
  "api_key": "optional-api-key",
  "model": "gpt-4",
  "base_url": "https://api.openai.com/v1"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "latex_path": "/data/papers/2301.00001/latex",
    "arxiv_id": "2301.00001",
    "metadata": {
      "title": "Paper Title",
      "author": "Author Name",
      "abstract": "Abstract text..."
    },
    "images": ["figures/fig1.png", "figures/fig2.pdf"],
    "image_map": {
      "figures/fig1.png": "data/papers/2301.00001/images/2301.00001_fig1.png",
      "figures/fig2.pdf": "data/papers/2301.00001/images/2301.00001_fig2.png"
    },
    "figures": [
      {
        "environment": "figure",
        "caption": "Figure caption",
        "label": "fig:example",
        "images": [{"path": "figures/fig1.png", "width": "0.8\\textwidth"}]
      }
    ],
    "tables": [
      {
        "number": 1,
        "caption": "Table caption",
        "label": "tab:example",
        "markdown": "| Col1 | Col2 |\n| --- | --- |\n| Data1 | Data2 |"
      }
    ],
    "translated_segments": [
      {
        "id": 0,
        "original": "Original text",
        "translated": "翻译后的文本"
      }
    ],
    "markdown_content": "# Paper Title\n\n**作者:** Author Name\n\n...",
    "md_path": "/path/to/translated.md",
    "stats": {
      "total_segments": 25,
      "translated_segments": 25,
      "total_images": 5,
      "total_figures": 3,
      "total_tables": 2
    }
  }
}
```

### 3.8 解析LaTeX文件

**GET** `/api/translation/parse-latex/<path:latex_path>`

**路径参数**:
- `latex_path`: LaTeX源文件目录路径

**响应示例**:
```json
{
  "success": true,
  "data": {
    "latex_path": "/data/papers/2301.00001/latex",
    "metadata": {
      "title": "Paper Title",
      "author": "Author Name",
      "abstract": "Abstract text..."
    },
    "images": [{"path": "figures/fig1.png", "options": "width=0.8\\textwidth"}],
    "figures": [
      {
        "environment": "figure",
        "caption": "Figure caption",
        "label": "fig:example",
        "images": [{"path": "figures/fig1.png"}]
      }
    ],
    "tables": [
      {
        "environment": "table",
        "caption": "Table caption",
        "label": "tab:example"
      }
    ],
    "text_segments": [
      {
        "id": 0,
        "original": "Text content",
        "text": "Text content",
        "type": "paragraph"
      }
    ],
    "stats": {
      "total_segments": 25,
      "total_images": 5,
      "total_figures": 3,
      "total_tables": 2
    }
  }
}
```

---

## 4. 论文管理 API (`/api/management`)

### 4.1 创建论文记录

**POST** `/api/management/papers`

**请求体**:
```json
{
  "title": "Paper Title",
  "authors": ["Author 1", "Author 2"],
  "abstract": "Abstract text...",
  "arxiv_id": "2301.00001",
  "tags": ["machine-learning", "deep-learning"]
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "id": 1,
    "title": "Paper Title",
    "authors": ["Author 1", "Author 2"],
    "abstract": "Abstract text...",
    "arxiv_id": "2301.00001",
    "tags": ["machine-learning", "deep-learning"],
    "created_at": "2023-01-01T00:00:00",
    "updated_at": "2023-01-01T00:00:00"
  },
  "message": "Paper created successfully"
}
```

### 4.2 获取论文列表

**GET** `/api/management/papers`

**查询参数**:
- `limit` (int, 可选): 返回数量限制，默认100
- `offset` (int, 可选): 偏移量，默认0

### 4.3 获取论文详情

**GET** `/api/management/papers/<paper_id>`

**路径参数**:
- `paper_id`: 论文记录ID

### 4.4 更新论文记录

**PUT** `/api/management/papers/<paper_id>`

**请求体**:
```json
{
  "title": "Updated Title",
  "tags": ["new-tag"]
}
```

### 4.5 删除论文记录

**DELETE** `/api/management/papers/<paper_id>`

### 4.6 搜索论文

**GET** `/api/management/papers/search`

**查询参数**:
- `query` (string, 可选): 通用搜索关键词
- `title` (string, 可选): 标题关键词
- `author` (string, 可选): 作者关键词
- `tags` (array, 可选): 标签列表
- `limit` (int, 可选): 返回数量限制

**示例请求**:
```bash
GET /api/management/papers/search?query=machine%20learning&tags=ai&tags=deep-learning
```

### 4.7 获取所有标签

**GET** `/api/management/papers/tags`

### 4.8 按标签筛选

**GET** `/api/management/papers/filter/tags`

**查询参数**:
- `tags` (array, 必需): 标签列表
- `limit` (int, 可选): 返回数量限制

**示例请求**:
```bash
GET /api/management/papers/filter/tags?tags=machine-learning&tags=deep-learning
```

### 4.9 通过arXiv ID获取论文

**GET** `/api/management/papers/arxiv/<arxiv_id>`

---

## 5. 文件管理 API (`/api/files`)

### 5.1 上传文件

**POST** `/api/files/upload`

**请求格式**: multipart/form-data

**表单字段**:
- `file`: 文件对象

**支持的文件类型**: pdf, md, txt, json

**示例请求**:
```bash
curl -X POST -F "file=@document.pdf" http://localhost:5001/api/files/upload
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "filename": "document.pdf",
    "filepath": "/path/to/uploads/document.pdf",
    "size": 1234567,
    "message": "File uploaded successfully"
  }
}
```

### 5.2 上传PDF文件

**POST** `/api/files/upload/pdf`

**请求格式**: multipart/form-data

**表单字段**:
- `file`: PDF文件对象

### 5.3 下载文件

**GET** `/api/files/download/<filepath>`

**路径参数**:
- `filepath`: 相对于data目录的文件路径

**示例请求**:
```bash
GET /api/files/download/papers/document.pdf
```

### 5.4 下载PDF文件

**GET** `/api/files/download/pdf/<filename>`

**路径参数**:
- `filename`: PDF文件名

### 5.5 解析PDF

**POST** `/api/files/parse/pdf`

**请求体**:
```json
{
  "pdf_path": "/path/to/document.pdf"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "metadata": {
      "title": "Document Title",
      "author": "Author Name",
      "page_count": 10
    },
    "content": [
      {
        "page_number": 1,
        "blocks": [
          {
            "type": "title",
            "text": "Document Title",
            "font_size": 18
          }
        ]
      }
    ],
    "images": [
      {
        "filename": "page1_abc123.png",
        "relative_path": "data/images/page1_abc123.png",
        "page_number": 1,
        "size": 12345
      }
    ],
    "total_pages": 10
  }
}
```

### 5.6 PDF转Markdown

**POST** `/api/files/convert/pdf-to-markdown`

**请求体**:
```json
{
  "pdf_path": "/path/to/document.pdf",
  "output_path": "/path/to/output.md",
  "include_tables": true
}
```

**参数说明**:
- `pdf_path` (string, 必需): PDF文件路径
- `output_path` (string, 可选): 输出Markdown文件路径
- `include_tables` (boolean, 可选): 是否包含表格提取，默认false

**响应示例**:
```json
{
  "success": true,
  "data": {
    "markdown_path": "/path/to/output.md",
    "created_files": [
      "/path/to/output.md",
      "/path/to/image1.png",
      "/path/to/image2.png"
    ],
    "message": "PDF converted to Markdown successfully"
  }
}
```

### 5.7 提取图片

**POST** `/api/files/extract/images`

**请求体**:
```json
{
  "pdf_path": "/path/to/document.pdf"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "images": [
      "/path/to/image1.png",
      "/path/to/image2.png"
    ],
    "count": 2,
    "message": "Images extracted successfully"
  }
}
```

### 5.8 提取表格

**POST** `/api/files/extract/tables`

**请求体**:
```json
{
  "pdf_path": "/path/to/document.pdf"
}
```

**响应示例**:
```json
{
  "success": true,
  "data": {
    "tables": [
      {
        "page_number": 1,
        "table_index": 1,
        "data": [
          ["Header 1", "Header 2"],
          ["Row 1 Col 1", "Row 1 Col 2"]
        ],
        "markdown": "| Header 1 | Header 2 |\n| --- | --- |\n| Row 1 Col 1 | Row 1 Col 2 |"
      }
    ],
    "count": 1,
    "message": "Tables extracted successfully"
  }
}
```

### 5.9 获取文件信息

**GET** `/api/files/info`

**查询参数**:
- `path` (string, 必需): 相对于data目录的文件路径

**响应示例**:
```json
{
  "success": true,
  "data": {
    "path": "/full/path/to/file.pdf",
    "size": 1234567,
    "size_mb": 1.18,
    "created": 1672531200.0,
    "modified": 1672617600.0,
    "is_file": true,
    "is_dir": false
  }
}
```

---

## 6. 健康检查

**GET** `/health`

**响应示例**:
```json
{
  "status": "healthy",
  "version": "1.1.0"
}
```

---

## 错误代码

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 201 | 资源创建成功 |
| 400 | 请求参数错误 |
| 403 | 访问被拒绝 |
| 404 | 资源未找到 |
| 500 | 服务器内部错误 |

---

## 启动服务器

```bash
cd /Users/duanshishi/git_repos/tools/ai_reading
python backend/app.py
```

服务器将在 `http://localhost:5001` 启动。

---

## CORS配置

API已配置CORS，允许跨域请求。所有 `/api/*` 路由都支持以下来源：
- 所有域名 (`*`)
- HTTP方法: GET, POST, PUT, DELETE, OPTIONS
- 允许的头部: Content-Type, Authorization

---

## 图片处理说明

### 支持的图片格式

| 格式 | 处理方式 | 输出格式 |
|------|----------|----------|
| PNG | 直接复制 | PNG |
| JPG/JPEG | 直接复制 | JPG |
| GIF | 直接复制 | GIF |
| BMP | 直接复制 | BMP |
| PDF | 转换为PNG (150 DPI) | PNG |
| EPS | 转换为PNG (150 DPI) | PNG |
| SVG | 转换为PNG (150 DPI) | PNG |

### 图片命名规范

- 单图：`{arxiv_id}_fig{n}.png`
- 子图：`{arxiv_id}_fig{n}_{a,b,c...}.png`

### 图片存储路径

```
data/papers/{arxiv_id}/images/
├── {arxiv_id}_fig1.png
├── {arxiv_id}_fig2_a.png
└── ...
```

---

## 注意事项

1. 所有文件路径参数应使用相对于data目录的路径
2. 上传文件大小受服务器配置限制
3. 翻译服务需要配置OpenAI API密钥或使用本地LLM
4. PDF解析服务依赖PyMuPDF库
5. LaTeX图片处理可选依赖：poppler-utils, ImageMagick, Inkscape
6. 建议在生产环境中添加认证和速率限制
