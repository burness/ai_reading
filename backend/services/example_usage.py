import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.services.translation_service import TranslationService


def progress_callback(progress_info):
    print(f"Progress: {progress_info['progress_percent']}% "
          f"({progress_info['completed_segments']}/{progress_info['total_segments']})")


def example_basic_translation():
    print("=" * 60)
    print("Example 1: Basic Translation")
    print("=" * 60)
    
    service = TranslationService()
    
    text = "This is a simple English text that needs to be translated to Chinese."
    result = service.translate(text)
    
    print(f"Original: {text}")
    print(f"Translated: {result['translation']}")
    print(f"Source Language: {result['source_lang']}")
    print(f"Target Language: {result['target_lang']}")
    print()


def example_with_progress():
    print("=" * 60)
    print("Example 2: Translation with Progress Callback")
    print("=" * 60)
    
    service = TranslationService()
    
    long_text = """
    Artificial intelligence (AI) is intelligence demonstrated by machines.
    
    Machine learning is a subset of AI that enables systems to learn from data.
    
    Deep learning uses neural networks with multiple layers to process information.
    """
    
    result = service.translate(long_text, progress_callback=progress_callback)
    
    print(f"\nTranslated text:\n{result['translation']}")
    print(f"Cached segments: {result['cached_segments']}/{result['segments_count']}")
    print()


def example_batch_translation():
    print("=" * 60)
    print("Example 3: Batch Translation")
    print("=" * 60)
    
    service = TranslationService()
    
    texts = [
        "Hello, world!",
        "Machine learning is fascinating.",
        "Natural language processing enables computers to understand human language."
    ]
    
    results = service.translate_batch(texts, progress_callback=progress_callback)
    
    for i, result in enumerate(results):
        print(f"\nText {i+1}:")
        print(f"  Original: {texts[i]}")
        print(f"  Translated: {result['translation']}")
    print()


def example_cache_usage():
    print("=" * 60)
    print("Example 4: Cache Usage")
    print("=" * 60)
    
    service = TranslationService()
    
    text = "This text will be cached after the first translation."
    
    print("First translation (will call API)...")
    result1 = service.translate(text)
    print(f"Translated: {result1['translation']}")
    print(f"Cached segments: {result1['cached_segments']}/{result1['segments_count']}")
    
    print("\nSecond translation (will use cache)...")
    result2 = service.translate(text)
    print(f"Translated: {result2['translation']}")
    print(f"Cached segments: {result2['cached_segments']}/{result2['segments_count']}")
    
    print("\nClearing cache...")
    service.clear_cache()
    print("Cache cleared!")
    print()


def example_chinese_to_english():
    print("=" * 60)
    print("Example 5: Chinese to English Translation")
    print("=" * 60)
    
    service = TranslationService()
    
    text = "人工智能正在改变我们的生活方式。机器学习使计算机能够从数据中学习。"
    result = service.translate(text, source_lang='zh', target_lang='en')
    
    print(f"Original: {text}")
    print(f"Translated: {result['translation']}")
    print()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Translation Service Examples")
    print("=" * 60 + "\n")
    
    try:
        example_basic_translation()
        example_with_progress()
        example_batch_translation()
        example_cache_usage()
        example_chinese_to_english()
        
        print("=" * 60)
        print("All examples completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
