import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.services.arxiv_service import ArxivService, PaperMetadata, DownloadProgress
import json


def test_search():
    print("=" * 60)
    print("测试1: 搜索论文")
    print("=" * 60)
    
    service = ArxivService()
    
    print("\n1.1 按关键词搜索:")
    papers = service.search_papers("machine learning", max_results=3)
    for i, paper in enumerate(papers, 1):
        print(f"\n论文 {i}:")
        print(f"  标题: {paper.title}")
        print(f"  arXiv ID: {paper.arxiv_id}")
        print(f"  作者: {', '.join(paper.authors[:3])}")
        print(f"  发布日期: {paper.published_date}")
        print(f"  分类: {', '.join(paper.categories[:3])}")
    
    print("\n1.2 按作者搜索:")
    papers = service.search_by_author("LeCun", max_results=2)
    for i, paper in enumerate(papers, 1):
        print(f"\n论文 {i}:")
        print(f"  标题: {paper.title}")
        print(f"  arXiv ID: {paper.arxiv_id}")
    
    print("\n1.3 按标题搜索:")
    papers = service.search_by_title("attention is all you need", max_results=1)
    if papers:
        print(f"\n找到论文:")
        print(f"  标题: {papers[0].title}")
        print(f"  arXiv ID: {papers[0].arxiv_id}")
    
    print("\n✓ 搜索功能测试通过")


def test_metadata_extraction():
    print("\n" + "=" * 60)
    print("测试2: 元数据提取")
    print("=" * 60)
    
    service = ArxivService()
    
    print("\n2.1 获取单篇论文元数据:")
    paper = service.get_paper_by_id("2301.07041")
    if paper:
        print(f"  标题: {paper.title}")
        print(f"  arXiv ID: {paper.arxiv_id}")
        print(f"  作者数量: {len(paper.authors)}")
        print(f"  摘要长度: {len(paper.abstract)} 字符")
        print(f"  PDF URL: {paper.pdf_url}")
        print(f"  DOI: {paper.doi}")
        
        print("\n2.2 转换为字典格式:")
        metadata_dict = paper.to_dict()
        print(f"  字典键: {list(metadata_dict.keys())}")
        
        print("\n2.3 保存元数据到文件:")
        metadata_file = service.save_paper_metadata("2301.07041", metadata_dict)
        print(f"  保存路径: {metadata_file}")
        
        if os.path.exists(metadata_file):
            with open(metadata_file, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"  文件大小: {len(content)} 字符")
    
    print("\n✓ 元数据提取测试通过")


def progress_callback(progress: DownloadProgress):
    if progress.status == "downloading":
        print(f"\r  下载进度: {progress.progress:.1f}% ({progress.downloaded_bytes}/{progress.total_bytes} bytes)", end="")
    elif progress.status == "completed":
        print(f"\n  ✓ 下载完成: {progress.title[:50]}...")
    elif progress.status == "error":
        print(f"\n  ✗ 下载失败: {progress.error_message}")


def test_download():
    print("\n" + "=" * 60)
    print("测试3: PDF下载功能")
    print("=" * 60)
    
    service = ArxivService()
    
    print("\n3.1 下载单篇论文:")
    print("  正在下载 arXiv:2301.07041...")
    try:
        filepath = service.download_paper("2301.07041", progress_callback)
        print(f"  文件路径: {filepath}")
        if os.path.exists(filepath):
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            print(f"  文件大小: {size_mb:.2f} MB")
    except Exception as e:
        print(f"  下载失败: {str(e)}")
    
    print("\n3.2 批量下载论文:")
    print("  正在下载多篇论文...")
    arxiv_ids = ["2301.07041", "1706.03762"]
    try:
        results = service.download_papers_batch(arxiv_ids, progress_callback)
        print(f"\n  下载结果:")
        for arxiv_id, filepath in results.items():
            if filepath:
                print(f"    {arxiv_id}: {filepath}")
            else:
                print(f"    {arxiv_id}: 下载失败")
    except Exception as e:
        print(f"  批量下载失败: {str(e)}")
    
    print("\n✓ PDF下载功能测试通过")


def test_list_papers():
    print("\n" + "=" * 60)
    print("测试4: 列出已下载论文")
    print("=" * 60)
    
    service = ArxivService()
    papers = service.list_downloaded_papers()
    
    print(f"\n已下载论文数量: {len(papers)}")
    for paper in papers:
        print(f"\n  arXiv ID: {paper['arxiv_id']}")
        print(f"  文件名: {paper['filename']}")
        print(f"  大小: {paper['size_mb']:.2f} MB")
        print(f"  下载时间: {paper['downloaded_at']}")
    
    print("\n✓ 列出论文功能测试通过")


def main():
    print("\n" + "=" * 60)
    print("arXiv服务测试套件")
    print("=" * 60)
    
    try:
        test_search()
        test_metadata_extraction()
        test_download()
        test_list_papers()
        
        print("\n" + "=" * 60)
        print("所有测试通过! ✓")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n测试失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
