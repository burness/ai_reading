import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.paper_manager import PaperManager
from config import Config

def main():
    print("论文管理模块使用示例")
    print("=" * 50)
    
    manager = PaperManager(Config.DATA_DIR, Config.DATABASE_PATH)
    
    print("\n1. 创建新论文...")
    paper = manager.create_paper(
        title="GPT-4 Technical Report",
        authors=["OpenAI"],
        abstract="We report the development of GPT-4, a large-scale, multimodal model which can accept image and text inputs and produce text outputs.",
        arxiv_id="2303.08774",
        tags=["gpt", "llm", "multimodal"]
    )
    print(f"创建成功: {paper['title']}")
    print(f"论文ID: {paper['id']}")
    print(f"存储路径: {paper['pdf_path']}")
    
    print("\n2. 搜索论文...")
    results = manager.search_papers(query="GPT")
    print(f"找到 {len(results)} 篇相关论文")
    for r in results:
        print(f"  - {r['title']}")
    
    print("\n3. 按标签筛选...")
    tag_results = manager.filter_by_tags(["llm"])
    print(f"找到 {len(tag_results)} 篇带'llm'标签的论文")
    
    print("\n4. 获取所有标签...")
    all_tags = manager.get_all_tags()
    print(f"所有标签: {all_tags}")

if __name__ == "__main__":
    main()
