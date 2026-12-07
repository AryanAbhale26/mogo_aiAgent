"""Split extracted text into overlapping chunks, each remembering its page."""

from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ingestion.extract import PageText


@dataclass
class Chunk:
    index: int
    text: str
    page_number: int | None


def split_pages(pages: list[PageText], chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks: list[Chunk] = []
    for page in pages:  # split page by page so every chunk has one page number
        for text in splitter.split_text(page.text):
            if text.strip():
                chunks.append(Chunk(len(chunks), text.strip(), page.page_number))
    return chunks
