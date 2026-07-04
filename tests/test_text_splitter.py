import pytest
from rag.text_splitter import TextSplitter, text_splitter

def test_split_text_basic():
    text = "This is a test. This is another test. " * 100
    splitter = TextSplitter(chunk_size=100, chunk_overlap=10)
    
    chunks = splitter.split_text(text)
    
    assert len(chunks) > 0
    for chunk in chunks:
        assert len(chunk) <= 100

def test_split_text_short():
    text = "Short text."
    splitter = TextSplitter(chunk_size=100, chunk_overlap=10)
    
    chunks = splitter.split_text(text)
    
    assert len(chunks) == 1
    assert chunks[0] == text

def test_split_text_with_overlap():
    text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five. " * 5
    splitter = TextSplitter(chunk_size=50, chunk_overlap=10)
    
    chunks = splitter.split_text(text)
    
    assert len(chunks) > 1

def test_split_pages():
    pages = [
        {"page_number": 1, "text": "Page 1 text. " * 20},
        {"page_number": 2, "text": "Page 2 text. " * 20}
    ]
    
    splitter = TextSplitter(chunk_size=50, chunk_overlap=5)
    all_chunks = splitter.split_pages(pages)
    
    assert len(all_chunks) > 0
    for chunk in all_chunks:
        assert "page_number" in chunk
        assert "text" in chunk
        assert "chunk_id" in chunk
        assert len(chunk["text"]) <= 50

def test_text_splitter_singleton():
    assert text_splitter is not None
    assert isinstance(text_splitter, TextSplitter)