import os
import hashlib
import secrets
from dotenv import load_dotenv
from datetime import datetime, timedelta
from datetime import datetime, timedelta, timezone
import smtplib
from email.message import EmailMessage
from fastapi import BackgroundTasks
# Rate Limiting
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from backend.embedding_service import generate_embeddings
from backend.config import VECTOR_STORE_DIR
from backend.llm_service import generate_answer
from backend.retrieval_service import search_document
from backend.faiss_service import save_vector_store
from backend.chunking import split_document
from pathlib import Path
from uuid import uuid4

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Depends,
    Request
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from backend.document_processor import extract_document_text

from backend.config import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE
)

from backend.database import (
    create_tables,
    get_db,
    User,
    Document,
    ChatHistory,
    PasswordResetToken
)

from backend.auth import (
    hash_password,
    verify_password,
    create_access_token,
    verify_access_token
)
# =====================================================
# EMAIL CONFIGURATION
# =====================================================

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
FRONTEND_RESET_URL = os.getenv(
    "FRONTEND_RESET_URL",
    "http://localhost:8501"
)

# =====================================================
# PASSWORD RESET TOKEN FUNCTIONS
# =====================================================

def generate_reset_token():

    return secrets.token_urlsafe(32)


def hash_reset_token(token: str):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# =====================================================
# EXPIRED PASSWORD RESET TOKEN CLEANUP
# =====================================================

def cleanup_expired_reset_tokens(db: Session):

    current_time = datetime.now(
        timezone.utc
    ).replace(tzinfo=None)

    db.query(PasswordResetToken).filter(
        PasswordResetToken.expires_at <= current_time
    ).delete(synchronize_session=False)

    db.commit()

# =====================================================
# SEND EMAIL FUNCTION
# =====================================================

def send_reset_email(receiver_email: str, reset_link: str):

    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise Exception("Gmail configuration is missing.")

    message = EmailMessage()

    message["Subject"] = "IntelliDoc AI - Password Reset"
    message["From"] = GMAIL_ADDRESS
    message["To"] = receiver_email

    message.set_content(
        f"""
Hello,

We received a request to reset your IntelliDoc AI password.

Click the link below to reset your password:

{reset_link}

This link will expire after 15 minutes.

If you did not request this, please ignore this email.

Regards,
IntelliDoc AI Team
"""
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:

        server.login(
            GMAIL_ADDRESS,
            GMAIL_APP_PASSWORD
        )

        server.send_message(message)
# Initialize FastAPI
app = FastAPI(
    title="IntelliDoc AI",
    description="Intelligent Document Assistant using RAG and Generative AI",
    version="1.0.0"
)
# =====================================================
# RATE LIMITING CONFIGURATION
# =====================================================

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

# Allow frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this in production
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables
create_tables()
# Authentication dependency
security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    user_id = verify_access_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login token"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


from pydantic import BaseModel, EmailStr


class UserRegister(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Forgot password request model
class ForgotPasswordRequest(BaseModel):
    email: str

# Reset password request model
class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str    
# User registration API

@app.post("/auth/register")
@limiter.limit("5/hour")
def register_user(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    if len(user_data.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters"
        )

    new_user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "user_id": new_user.id,
        "email": new_user.email
    }



# User login API
@app.post("/auth/login")
@limiter.limit("5/minute")
def login_user(
    request: Request,
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        user_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(user.id)

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email
    }

# =====================================================
# FORGOT PASSWORD API
# =====================================================

@app.post("/auth/forgot-password")
@limiter.limit("3/hour")
def forgot_password(
    request: Request,
    forgot_request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):

    response = {
        "message": (
            "If this email is registered, "
            "a password reset link will be sent."
        )
    }
    # Remove expired reset tokens
    cleanup_expired_reset_tokens(db)

    user = db.query(User).filter(
        User.email == forgot_request.email
    ).first()

    if not user:
        return response

    # Check the latest reset request
    latest_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id
    ).order_by(
        PasswordResetToken.created_at.desc()
    ).first()

    if latest_token:

        last_request_time = latest_token.created_at

        if last_request_time.tzinfo is None:
            last_request_time = last_request_time.replace(
                tzinfo=timezone.utc
            )

        time_difference = (
            datetime.now(timezone.utc) - last_request_time
        ).total_seconds()

        # 60-second cooldown
        if time_difference < 60:
            return response

    # Generate secure reset token
    reset_token = generate_reset_token()

    # Hash token before database storage
    token_hash = hash_reset_token(reset_token)

    # Set 15-minute expiration
    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=15)
    )

    # Delete previous reset tokens
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id
    ).delete()

    # Save new reset token
    reset_record = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at
    )

    db.add(reset_record)
    db.commit()

    # Create reset link
    reset_link = (
        f"{FRONTEND_RESET_URL}"
        f"/?reset_token={reset_token}"
    )

    # Send reset email
    background_tasks.add_task(
        send_reset_email,
        user.email,
        reset_link
    )

    return response


# =====================================================
# RESET PASSWORD API
# =====================================================

@app.post("/auth/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
        # Remove expired reset tokens
    cleanup_expired_reset_tokens(db)

    # Check new password length
    if len(request.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters"
        )

    # Hash the received reset token
    token_hash = hash_reset_token(request.token)

    # Find the reset token in database
    reset_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash
    ).first()

    if not reset_record:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset link"
        )

    # Check token expiration
    expiry_time = reset_record.expires_at

    # MySQL may return a timezone-naive datetime
    if expiry_time.tzinfo is None:
        expiry_time = expiry_time.replace(
            tzinfo=timezone.utc
        )

    if expiry_time <= datetime.now(timezone.utc):
        db.delete(reset_record)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset link"
        )

    # Find the user
    user = db.query(User).filter(
        User.id == reset_record.user_id
    ).first()

    if not user:
        db.delete(reset_record)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset link"
        )

    # Update password using existing Argon2 hashing
    user.hashed_password = hash_password(
        request.new_password
    )

    # Invalidate all reset tokens for this user
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id
    ).delete()

    db.commit()

    return {
        "message": "Password reset successfully. Please log in with your new password."
    }

# Home route
@app.get("/")
def home():
    return {
        "message": "Welcome to IntelliDoc AI Backend",
        "status": "Running"
    }


# Health check
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "IntelliDoc AI"
    }


# Upload document
@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    original_filename = Path(file.filename or "").name

    if not original_filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    file_extension = Path(original_filename).suffix.lower()

    # Check file format
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are allowed"
        )

    # Read uploaded file
    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Check file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be below 20 MB"
        )

    # Generate unique filename
    stored_filename = f"{uuid4().hex}{file_extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        # Save document
        file_path.write_bytes(content)

        # Save document information in database
        new_document = Document(
            user_id=current_user.id,
            filename=original_filename,
            stored_filename=stored_filename,
            file_path=str(file_path),
            file_type=file_extension,
            file_size=len(content),
            status="uploaded"
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return {
            "message": "Document uploaded successfully",
            "document_id": new_document.id,
            "filename": new_document.filename,
            "file_type": new_document.file_type,
            "file_size": new_document.file_size,
            "status": new_document.status
        }

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Could not save document"
        )

    finally:
        await file.close()


# Get all uploaded documents

# Get documents belonging to the logged-in user
@app.get("/documents")
def get_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).order_by(
        Document.uploaded_at.desc()
    ).all()

    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "file_size": doc.file_size,
            "status": doc.status,
            "uploaded_at": doc.uploaded_at
        }
        for doc in documents
    ]


# Delete document


@app.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = Path(document.file_path)

    faiss_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.faiss"
    )

    metadata_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.json"
    )

    try:
        deleted_chats = (
            db.query(ChatHistory)
            .filter(ChatHistory.document_id == document_id)
            .delete(synchronize_session=False)
        )

        db.delete(document)
        db.commit()

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Database deletion failed: {str(error)}"
        )

    files_to_delete = [
        file_path,
        faiss_path,
        metadata_path
    ]

    cleanup_warnings = []

    for path in files_to_delete:
        try:
            if path.exists():
                path.unlink()
        except OSError as error:
            cleanup_warnings.append(
                f"Could not delete {path.name}: {str(error)}"
            )

    return {
        "message": "Document deleted successfully",
        "document_id": document_id,
        "deleted_chat_records": deleted_chats,
        "deleted_files": [
            path.name
            for path in files_to_delete
            if not path.exists()
        ],
        "cleanup_warnings": cleanup_warnings
    }


@app.post("/documents/{document_id}/process")
def process_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        pages = extract_document_text(
            document.file_path,
            document.file_type
        )

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this document"
            )

        total_characters = sum(
            len(page["text"]) for page in pages
        )

        document.status = "processed"
        db.commit()

        return {
            "message": "Document processed successfully",
            "document_id": document.id,
            "filename": document.filename,
            "total_pages_extracted": len(pages),
            "total_characters": total_characters,
            "status": document.status
        }

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

@app.post("/documents/{document_id}/chunk")
def chunk_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        # Extract document text
        pages = extract_document_text(
            document.file_path,
            document.file_type
        )

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text found"
            )

        # Divide text into chunks
        chunks = split_document(pages)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text chunks generated"
            )

        return {
            "message": "Document chunked successfully",
            "document_id": document.id,
            "filename": document.filename,
            "total_chunks": len(chunks),
            "chunks": chunks
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Chunking failed: {str(error)}"
        )

@app.post("/documents/{document_id}/index")
def index_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        # Step 1: Extract document text
        pages = extract_document_text(
            document.file_path,
            document.file_type
        )

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text found"
            )

        # Step 2: Create chunks
        chunks = split_document(pages)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No chunks generated"
            )

        # Step 3: Generate embeddings
        embeddings = generate_embeddings(chunks)

        # Step 4: Save vectors in FAISS
        result = save_vector_store(
            document.id,
            chunks,
            embeddings
        )

        # Step 5: Update document status
        document.status = "indexed"
        db.commit()

        return {
            "message": "Document indexed successfully",
            "document_id": document.id,
            "filename": document.filename,
            "total_chunks": len(chunks),
            "total_vectors": result["total_vectors"],
            "vector_dimensions": result["vector_dimensions"],
            "status": document.status
        }

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Indexing failed: {str(error)}"
        )

@app.get("/documents/{document_id}/search")
def search_document_api(
    document_id: int,
    question: str,
    top_k: int = 3,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if not question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if top_k < 1 or top_k > 10:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 10"
        )

    try:
        results = search_document(
            document_id=document_id,
            question=question,
            top_k=top_k
        )

        return {
            "message": "Search completed successfully",
            "document_id": document.id,
            "filename": document.filename,
            "question": question,
            "total_results": len(results),
            "results": results
        }

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(error)}"
        )

# Ask questions about an indexed document using RAG

@app.post("/documents/{document_id}/ask")
def ask_document(
    document_id: int,
    question: str,
    top_k: int = 3,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if not question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if top_k < 1 or top_k > 10:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 10"
        )

    try:
        results = search_document(
            document_id=document_id,
            question=question,
            top_k=top_k
        )

        if not results:
            raise HTTPException(
                status_code=404,
                detail="No relevant document content found"
            )

        context = "\n\n".join(
            f"[Page: {result['page']}, Chunk: {result['chunk_id']}]\n"
            f"{result['text']}"
            for result in results
        )

        answer = generate_answer(
            question=question,
            context=context
            
        )

        # Save question and answer in MySQL
        chat_record = ChatHistory(
            document_id=document_id,
            question=question,
            answer=answer
        )

        db.add(chat_record)
        db.commit()
        db.refresh(chat_record)

        return {
            "message": "Answer generated and chat history saved successfully",
            "chat_id": chat_record.id,
            "document_id": document.id,
            "filename": document.filename,
            "question": question,
            "answer": answer,
            "total_sources": len(results),
            "sources": results
        }

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Question answering failed: {str(error)}"
        )

@app.get("/documents/{document_id}/chat-history")
def get_chat_history(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether document exists
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Retrieve chat history for this document
    history = (
        db.query(ChatHistory)
        .filter(ChatHistory.document_id == document_id)
        .order_by(ChatHistory.created_at.asc(), ChatHistory.id.asc())
        .all()
    )

    return {
        "document_id": document_id,
        "filename": document.filename,
        "total_chats": len(history),
        "chat_history": [
            {
                "chat_id": chat.id,
                "question": chat.question,
                "answer": chat.answer,
                "created_at": chat.created_at.isoformat()
                if chat.created_at else None
            }
            for chat in history
        ]
    }

@app.delete("/documents/{document_id}/chat-history")
def clear_chat_history(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether document exists
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Delete chat history for this document
    deleted_count = (
        db.query(ChatHistory)
        .filter(ChatHistory.document_id == document_id)
        .delete(synchronize_session=False)
    )

    db.commit()

    return {
        "message": "Chat history cleared successfully",
        "document_id": document_id,
        "deleted_chats": deleted_count
    }

# Preview an uploaded document
@app.get("/documents/{document_id}/preview")
def preview_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        pages = extract_document_text(
            document.file_path,
            document.file_type
        )

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this document"
            )

        return {
            "message": "Document preview loaded successfully",
            "document_id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "total_pages": len(pages),
            "pages": pages
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document preview failed: {str(error)}"
        )
# Download original uploaded document
@app.get("/documents/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = Path(document.file_path)

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Original document file not found"
        )

    return FileResponse(
        path=str(file_path),
        filename=document.filename,
        media_type="application/octet-stream"
    )


    
