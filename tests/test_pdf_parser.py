import pytest
from rag.pdf_parser import PDFParser, pdf_parser
import hashlib

def test_clean_text():
    parser = PDFParser()
    text = "  Hello   World  \n\n  This is a test  \r\n  with extra spaces  "
    cleaned = parser._clean_text(text)
    assert "Hello World" in cleaned
    assert "This is a test" in cleaned
    assert "with extra spaces" in cleaned

def test_file_hash():
    content = b"test content"
    file_hash = hashlib.md5(content).hexdigest()
    assert len(file_hash) == 32
    assert file_hash == hashlib.md5(content).hexdigest()

def test_pdf_parser_singleton():
    assert pdf_parser is not None
    assert isinstance(pdf_parser, PDFParser)