# AI Reading - Web 前端

这是 AI Reading 项目的 Web 前端界面，提供论文搜索、下载、翻译和管理功能。

## 项目结构

```
frontend/
├── static/
│   ├── css/
│   │   └── style.css          # 全局样式文件
│   └── js/
│       ├── api.js             # API 接口封装
│       └── utils.js           # 工具函数库
└── templates/
    ├── index.html             # 论文搜索和下载页面
    ├── translation.html       # 翻译任务管理页面
    ├── library.html           # 论文库浏览和管理页面
    └── settings.html          # 用户配置和设置页面
```

## 功能特性

### 1. 论文搜索与下载 ([index.html](templates/index.html))
- 支持关键词、作者、标题、分类等多种搜索方式
- 可配置搜索结果数量和排序方式
- 查看论文详细信息
- 单篇或批量下载论文 PDF
- 响应式设计，支持移动端访问

### 2. 翻译任务管理 ([translation.html](templates/translation.html))
- 文本翻译功能，支持中英互译
- 批量翻译支持
- 实时翻译进度显示
- 语言自动检测
- 翻译缓存管理
- 翻译统计信息

### 3. 论文库管理 ([library.html](templates/library.html))
- 论文列表浏览和搜索
- 标签云和标签筛选
- 添加、编辑、删除论文
- 论文详情查看
- 分页显示
- 统计信息展示

### 4. 系统设置 ([settings.html](templates/settings.html))
- API 配置（OpenAI API Key、模型选择等）
- 下载设置（目录、自动保存等）
- 翻译设置（默认语言、缓存配置等）
- 界面设置（每页数量、动画效果等）
- 数据导入导出
- 系统状态监控

## 技术栈

- **HTML5**: 页面结构
- **CSS3**: 样式设计（使用 CSS 变量和 Flexbox/Grid 布局）
- **JavaScript (ES6+)**: 交互逻辑
- **Bootstrap 5**: UI 组件库
- **Bootstrap Icons**: 图标库
- **Fetch API**: HTTP 请求

## 使用方法

### 前置要求

1. 确保后端服务已启动并运行在 `http://localhost:5001`
   ```bash
   cd /Users/duanshishi/git_repos/tools/ai_reading
   python backend/app.py
   ```

### 启动前端

#### 方法 1: 使用 Python HTTP 服务器

```bash
cd /Users/duanshishi/git_repos/tools/ai_reading/frontend
python -m http.server 8080
```

然后在浏览器中访问: `http://localhost:8080/templates/index.html`

#### 方法 2: 直接打开文件

直接在浏览器中打开 HTML 文件：
```
/Users/duanshishi/git_repos/tools/ai_reading/frontend/templates/index.html
```

#### 方法 3: 使用 VS Code Live Server

如果使用 VS Code，可以安装 Live Server 扩展，然后右键点击 HTML 文件选择 "Open with Live Server"。

## API 接口

前端通过 Fetch API 调用后端 RESTful API，所有接口定义在 [api.js](static/js/api.js) 中。

基础 URL: `http://localhost:5001/api`

详细 API 文档请参考: [backend/API_DOCUMENTATION.md](../../backend/API_DOCUMENTATION.md)

## 浏览器兼容性

- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## 响应式设计

前端界面完全响应式，支持：
- 桌面端（> 992px）
- 平板端（768px - 992px）
- 移动端（< 768px）

## 本地存储

前端使用 localStorage 存储以下数据：
- 用户设置（API 配置、界面偏好等）
- 翻译缓存

## 开发说明

### 添加新页面

1. 在 `templates/` 目录下创建新的 HTML 文件
2. 引入必要的 CSS 和 JS 文件：
   ```html
   <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
   <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css" rel="stylesheet">
   <link href="../static/css/style.css" rel="stylesheet">
   
   <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
   <script src="../static/js/api.js"></script>
   <script src="../static/js/utils.js"></script>
   ```

### 自定义样式

全局样式定义在 [static/css/style.css](static/css/style.css) 中，使用 CSS 变量方便主题定制：

```css
:root {
    --primary-color: #2563eb;
    --secondary-color: #64748b;
    --success-color: #10b981;
    --danger-color: #ef4444;
    /* ... */
}
```

### API 调用示例

```javascript
// 搜索论文
const response = await API.searchPapers('machine learning', 10);

// 翻译文本
const translation = await API.translateText('Hello world', 'en', 'zh');

// 获取论文列表
const papers = await API.getPapers(100);
```

## 已知问题

1. 跨域问题：如果遇到 CORS 错误，请确保后端已正确配置 CORS
2. 文件路径：直接打开 HTML 文件时，某些浏览器可能限制本地文件访问

## 未来改进

- [ ] 添加暗黑模式支持
- [ ] 实现论文阅读器功能
- [ ] 添加论文标注和笔记功能
- [ ] 支持更多翻译服务
- [ ] 添加用户认证系统
- [ ] 实现论文推荐功能

## 许可证

本项目仅供学习和研究使用。
