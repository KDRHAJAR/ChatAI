import os
from pathlib import Path
from typing import List, Dict, Tuple
import logging
from sqlalchemy.orm import Session
import PyPDF2
from docx import Document as DocxDocument
import requests
from bs4 import BeautifulSoup

from app.db.models import Document, DocumentChunk
from app.core.config import settings
from .embedding import embedding_service
from .vector_store import vector_store

logger = logging.getLogger(__name__)

class DocumentProcessingService:
    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    def validate_file(self, filename: str, file_size: int) -> Tuple[bool, str]:
        if file_size > settings.MAX_FILE_SIZE:
            return False, f"File size exceeds maximum allowed size"
        
        file_ext = Path(filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            return False, f"File type {file_ext} not allowed"
        
        return True, "File is valid"
    
    async def save_uploaded_file(self, file, filename: str, user_id: str) -> str:
        user_dir = Path(settings.UPLOAD_DIR) / str(user_id)
        user_dir.mkdir(exist_ok=True)
        
        file_path = user_dir / filename
        counter = 1
        while file_path.exists():
            stem = Path(filename).stem
            suffix = Path(filename).suffix
            file_path = user_dir / f"{stem}_{counter}{suffix}"
            counter += 1
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        return str(file_path)
    
    def extract_text_from_file(self, file_path: str, content_type: str) -> str:
        try:
            file_path_obj = Path(file_path)
            
            if content_type.startswith('text/') or file_path_obj.suffix.lower() in ['.txt', '.md']:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
            
            elif content_type == 'application/pdf' or file_path_obj.suffix.lower() == '.pdf':
                return self._extract_pdf_text(file_path)
            
            elif file_path_obj.suffix.lower() == '.docx':
                return self._extract_docx_text(file_path)
            
            else:
                logger.warning(f"Unsupported file type: {content_type}")
                return ""
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return ""
    
    def _extract_pdf_text(self, file_path: str) -> str:
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            logger.error(f"Error extracting PDF text: {e}")
        return text
    
    def _extract_docx_text(self, file_path: str) -> str:
        text = ""
        try:
            doc = DocxDocument(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            logger.error(f"Error extracting DOCX text: {e}")
        return text
    
    async def extract_text_from_url(self, url: str) -> Tuple[str, str]:
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'}
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            for script in soup(["script", "style"]):
                script.decompose()
            
            title = soup.title.string.strip() if soup.title else "Web Page"
            text = soup.get_text()
            
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return title, text
            
        except Exception as e:
            logger.error(f"Error extracting text from URL {url}: {e}")
            return "Web Page", ""
    
    async def process_document(self, db: Session, document: Document, text_content: str) -> bool:
        try:
            document.embedding_status = "processing"
            document.processed_text = text_content
            db.commit()
            
            chunks = embedding_service.chunk_text(text_content)
            chunk_texts = [chunk["content"] for chunk in chunks]
            embeddings = await embedding_service.generate_embeddings(chunk_texts)
            
            if not embeddings:
                document.embedding_status = "failed"
                db.commit()
                return False
            
            point_ids = vector_store.add_document_chunks(
                chunks=chunks,
                embeddings=embeddings,
                document_id=str(document.id),
                user_id=str(document.owner_id)
            )
            
            for i, (chunk, point_id) in enumerate(zip(chunks, point_ids)):
                chunk_record = DocumentChunk(
                    document_id=document.id,
                    content=chunk["content"],
                    chunk_index=i,
                    start_char=chunk["start_char"],
                    end_char=chunk["end_char"],
                    qdrant_point_id=point_id
                )
                db.add(chunk_record)
            
            document.qdrant_point_ids = ','.join(point_ids)
            document.embedding_status = "completed"
            document.is_processed = True
            db.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing document {document.id}: {e}")
            document.embedding_status = "failed"
            db.commit()
            return False

# Global instance
document_service = DocumentProcessingService()
