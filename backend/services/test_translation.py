import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.services.translation_service import TranslationService, TranslationCache, TranslationProgress


def test_cache():
    print("Testing TranslationCache...")
    cache = TranslationCache()
    
    cache.set("Hello", "en", "zh", "你好")
    result = cache.get("Hello", "en", "zh")
    assert result == "你好", f"Expected '你好', got '{result}'"
    print("✓ Cache set and get works")
    
    cache.clear()
    result = cache.get("Hello", "en", "zh")
    assert result is None, f"Expected None after clear, got '{result}'"
    print("✓ Cache clear works")


def test_progress():
    print("\nTesting TranslationProgress...")
    progress = TranslationProgress(total_segments=10)
    
    progress.update(completed=5, current=6)
    progress_info = progress.get_progress()
    
    assert progress_info['total_segments'] == 10
    assert progress_info['completed_segments'] == 5
    assert progress_info['current_segment'] == 6
    assert progress_info['progress_percent'] == 50.0
    print("✓ Progress tracking works")
    
    progress.add_error("Test error")
    assert len(progress.errors) == 1
    print("✓ Error tracking works")


def test_language_detection():
    print("\nTesting language detection...")
    service = TranslationService(api_key="test-key")
    
    zh_text = "这是一段中文文本"
    en_text = "This is an English text"
    
    assert service._detect_language(zh_text) == 'zh'
    assert service._detect_language(en_text) == 'en'
    print("✓ Language detection works")


def test_text_segmentation():
    print("\nTesting text segmentation...")
    service = TranslationService(api_key="test-key")
    
    long_text = "This is paragraph 1.\n\n" * 100
    segments = service._split_text_into_segments(long_text, max_tokens=500)
    
    assert len(segments) > 1, "Long text should be split into multiple segments"
    print(f"✓ Text segmentation works (split into {len(segments)} segments)")


def test_service_initialization():
    print("\nTesting TranslationService initialization...")
    service = TranslationService(api_key="test-key")
    
    assert service.client is not None
    assert service.cache is not None
    print("✓ Service initialization works")


if __name__ == "__main__":
    print("=" * 60)
    print("Running Translation Service Tests")
    print("=" * 60)
    
    try:
        test_cache()
        test_progress()
        test_language_detection()
        test_text_segmentation()
        test_service_initialization()
        
        print("\n" + "=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
