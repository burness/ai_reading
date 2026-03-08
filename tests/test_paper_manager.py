import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.paper_manager import PaperManager
import tempfile

def test_paper_manager():
    print("开始测试论文管理模块...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'papers.db')
        manager = PaperManager(temp_dir, db_path)
        
        print("\n1. 测试创建论文...")
        paper1 = manager.create_paper(
            title="Attention Is All You Need",
            authors=["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"],
            abstract="The dominant sequence transduction models are based on complex recurrent or convolutional neural networks that include an encoder and a decoder. The best performing models also connect the encoder and decoder through an attention mechanism. We propose a new simple network architecture, the Transformer, based solely on attention mechanisms, dispensing with recurrence and convolutions entirely.",
            arxiv_id="1706.03762",
            tags=["transformer", "attention", "nlp"]
        )
        print(f"✓ 创建论文成功: ID={paper1['id']}, 标题={paper1['title']}")
        
        paper2 = manager.create_paper(
            title="BERT: Pre-training of Deep Bidirectional Transformers",
            authors=["Jacob Devlin", "Ming-Wei Chang", "Kenton Lee"],
            abstract="We introduce a new language representation model called BERT, which stands for Bidirectional Encoder Representations from Transformers. Unlike recent language representation models, BERT is designed to pre-train deep bidirectional representations from unlabeled text.",
            arxiv_id="1810.04805",
            tags=["bert", "transformer", "pre-training"]
        )
        print(f"✓ 创建论文成功: ID={paper2['id']}, 标题={paper2['title']}")
        
        print("\n2. 测试获取论文...")
        retrieved_paper = manager.get_paper(paper1['id'])
        assert retrieved_paper['title'] == "Attention Is All You Need"
        print(f"✓ 获取论文成功: {retrieved_paper['title']}")
        
        print("\n3. 测试通过arxiv_id获取论文...")
        paper_by_arxiv = manager.get_paper_by_arxiv_id("1706.03762")
        assert paper_by_arxiv['id'] == paper1['id']
        print(f"✓ 通过arxiv_id获取论文成功")
        
        print("\n4. 测试列出所有论文...")
        all_papers = manager.list_papers()
        assert len(all_papers) == 2
        print(f"✓ 列出论文成功: 共{len(all_papers)}篇")
        
        print("\n5. 测试更新论文...")
        updated_paper = manager.update_paper(
            paper1['id'],
            title="Attention Is All You Need (Updated)",
            tags=["transformer", "attention", "nlp", "deep-learning"]
        )
        assert updated_paper['title'] == "Attention Is All You Need (Updated)"
        assert len(updated_paper['tags']) == 4
        print(f"✓ 更新论文成功")
        
        print("\n6. 测试搜索功能...")
        results = manager.search_papers(query="Transformer")
        print(f"  搜索'Transformer'找到{len(results)}篇论文")
        for r in results:
            print(f"  - {r['title']}")
        
        results = manager.search_papers(title="BERT")
        print(f"  搜索标题'BERT'找到{len(results)}篇论文")
        for r in results:
            print(f"  - {r['title']}")
        
        results = manager.search_papers(author="Vaswani")
        print(f"  搜索作者'Vaswani'找到{len(results)}篇论文")
        for r in results:
            print(f"  - {r['title']}")
        
        print("\n7. 测试标签筛选...")
        tag_results = manager.filter_by_tags(["transformer"])
        print(f"  筛选标签'transformer'找到{len(tag_results)}篇论文")
        for r in tag_results:
            print(f"  - {r['title']}")
        
        print("\n8. 测试获取所有标签...")
        all_tags = manager.get_all_tags()
        print(f"✓ 所有标签: {all_tags}")
        
        print("\n9. 测试删除论文...")
        deleted = manager.delete_paper(paper2['id'])
        assert deleted == True
        remaining_papers = manager.list_papers()
        assert len(remaining_papers) == 1
        print(f"✓ 删除论文成功，剩余{len(remaining_papers)}篇")
        
        print("\n✅ 所有测试通过！")
        
        print("\n创建的文件路径:")
        print(f"- 数据库文件: {db_path}")
        print(f"- 论文目录: {temp_dir}/papers")

if __name__ == "__main__":
    test_paper_manager()
