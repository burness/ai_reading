# AI Reading - AI辅助论文学习工具

一个基于AI的论文学习和总结工具，帮助研究人员和学生高效地获取和学习arXiv论文。

## 功能特性

- **论文搜索与下载**: 从arXiv搜索并下载学术论文，支持多种搜索条件
- **智能论文总结**: 使用AI生成高质量的论文摘要，支持多种总结类型
- **论文库管理**: 本地存储和管理论文，支持标签分类和搜索
- **Web界面**: 直观的Web界面，支持所有功能的可视化操作

## 技术栈

- **后端**: Python, Flask
- **前端**: HTML, CSS, JavaScript, Bootstrap
- **AI集成**: OpenAI API, 支持本地LLM
- **数据库**: SQLite
- **PDF处理**: PyMuPDF

## 安装

1. 克隆仓库：
```bash
git clone https://github.com/burness/ai_reading.git
cd ai_reading
```

2. 创建虚拟环境：
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

4. 配置环境变量：
创建 `.env` 文件并配置：
```
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1  # 或本地LLM地址
```

## 使用

1. 启动服务：
```bash
python3 backend/app.py
```

2. 打开浏览器访问：
```
http://localhost:5001
```

## 功能说明

### 论文搜索与下载
- 支持按关键词、作者、标题、分类搜索
- 批量下载论文
- 自动提取论文元数据

### 论文总结
- 支持多种总结类型：
  - 综合总结：详细覆盖所有关键方面
  - 摘要：简洁的150-200字摘要
  - 执行摘要：面向非技术人员的总结
  - 技术总结：详细的技术分析
- 支持中英文输出
- 自动渲染数学公式

### 论文库管理
- 本地存储论文PDF
- 标签分类系统
- 快速搜索和筛选

## 作者

**Burness Duan**
- GitHub: [@burness](https://github.com/burness)
- Email: burness1990@gmail.com
- 职位: Distributed ML System Developer

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 致谢

感谢所有开源项目的贡献者，特别是：
- [arXiv](https://arxiv.org/) - 提供论文API
- [OpenAI](https://openai.com/) - 提供AI能力
- [Bootstrap](https://getbootstrap.com/) - 前端框架
- [KaTeX](https://katex.org/) - 数学公式渲染
