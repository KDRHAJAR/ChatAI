from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import asyncio

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.db.models import User, Document
from app.services.document import document_service
from app.schemas.user import User as UserSchema

router = APIRouter()

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    # Validate file
    is_valid, error_message = document_service.validate_file(file.filename, file.size)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_message)
    
    try:
        # Save file
        file_path = await document_service.save_uploaded_file(file, file.filename, str(current_user.id))
        
        # Create document record
        document = Document(
            title=title or file.filename,
            filename=file.filename,
            file_path=file_path,
            content_type=file.content_type or "application/octet-stream",
            file_size=file.size,
            owner_id=current_user.id,
            embedding_status="pending"
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Extract text and process
        text_content = document_service.extract_text_from_file(file_path, file.content_type)
        if text_content.strip():
            document.raw_text = text_content
            db.commit()
            
            # Process document async
            asyncio.create_task(
                document_service.process_document(db, document, text_content)
            )
        
        return {
            "id": str(document.id),
            "title": document.title,
            "filename": document.filename,
            "status": document.embedding_status,
            "message": "Document uploaded successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@router.get("/")
def list_documents(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    documents = db.query(Document).filter(Document.owner_id == current_user.id).all()
    
    return {
        "documents": [
            {
                "id": str(doc.id),
                "title": doc.title,
                "filename": doc.filename,
                "status": doc.embedding_status,
                "created_at": doc.created_at.isoformat()
            }
            for doc in documents
        ]
    }

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}
