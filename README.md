# 📚 IntelliDoc AI

### Intelligent Document Assistant – RAG-Based AI System

IntelliDoc AI is an AI-powered document assistant that allows users to upload documents, ask questions, and receive intelligent answers based on their uploaded content.

It uses **Retrieval-Augmented Generation (RAG)** to retrieve relevant information from documents and generate context-aware responses using a Large Language Model (LLM).

---

## 🚀 Features

* 🔐 Secure User Registration and Login
* 🔑 Forgot Password with Email Reset
* 📄 PDF, DOCX and TXT Document Upload
* ⚙️ Automatic Document Processing
* 🤖 AI-Powered Question Answering
* 🧠 Retrieval-Augmented Generation (RAG)
* 🎤 Voice-Based Question Input
* 🔊 AI Voice Answer Output
* 💬 Chat History Management
* 👁️ Document Preview and Download
* 🗑️ Document Deletion
* 🌙 Dark Mode and Light Mode
* 📊 Analytics Dashboard
* 🛡️ JWT Authentication and API Rate Limiting

---

## 📸 Application Screenshots

> **How to add photos:** Save your screenshots in the `<span>screenshots</span>` folder and use the filenames shown below. Replace the example paths if you choose different filenames.

### 1. Login and Registration

![1797684515018](image/README/1797684515018.png) 

### 2. Dashboard

![1797684563932](image/README/1797684563932.png)

### 3. Document Management

![1797684593198](image/README/1797684593198.png)

### 4. AI Assistant

![1797684611748](image/README/1797684611748.png)

### 6. Analytics Dashboard

![1797684731290](image/README/1797684731290.png)

### 7. Settings

![1797684751566](image/README/1797684751566.png)

---

## 🛠️ Technology Stack

| Component           | Technology         |
| ------------------- | ------------------ |
| Frontend            | Streamlit          |
| Backend             | FastAPI            |
| Language            | Python             |
| LLM                 | Groq               |
| Embedding Model     | all-MiniLM-L6-v2   |
| Vector Database     | FAISS              |
| Database            | MySQL              |
| Authentication      | JWT                |
| Password Hashing    | Argon2             |
| Document Processing | PyPDF, python-docx |

---

## 📁 Project Structure

```
IntelliDoc-AI/
│
├── backend/
│   ├── auth.py
│   ├── chunking.py
│   ├── config.py
│   ├── database.py
│   ├── document_processor.py
│   ├── embedding_service.py
│   ├── faiss_service.py
│   ├── llm_service.py
│   ├── main.py
│   ├── retrieval_service.py
│   └── __init__.py
│
├── frontend/
│   └── app.py
│
├── screenshots/
│   ├── login.png
│   ├── dashboard.png
│   ├── documents.png
│   ├── ai-assistant.png
│   ├── voice-assistance.png
│   ├── analytics.png
│   └── settings.png
│
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation and Setup

### 1. Clone Repository

```
git clone YOUR_GITHUB_REPOSITORY_URL
cd IntelliDoc-AI
```

### 2. Create Python Environment

```
conda create -n intellidoc python=3.12
conda activate intellidoc
```

### 3. Install Dependencies

```
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `<span>.env</span>` file in the root project directory.

Configure the required values using `<span>.env.example</span>` as a reference:

* Groq API Key
* MySQL Database Configuration
* Gmail Address
* Gmail App Password
* Frontend Reset URL

 **Never upload your actual ** `<strong><span>.env</span></strong>`** file or private credentials to GitHub.**

### 5. Configure MySQL

* Start your MySQL server.
* Create the required database.
* Configure your database connection.

### 6. Run FastAPI Backend

Open a terminal:

```
cd backend
uvicorn main:app --reload
```

Backend URL:

[http://127.0.0.1:8000](http://127.0.0.1:8000)

API Documentation:

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 7. Run Streamlit Frontend

Open another terminal:

```
cd frontend
streamlit run app.py
```

Frontend URL:

[http://localhost:8501](http://localhost:8501)

---

## 🧠 How It Works

1. User registers or logs into IntelliDoc AI.
2. User uploads a document.
3. FastAPI extracts text from the document.
4. Text is divided into smaller chunks.
5. The embedding model converts chunks into vectors.
6. FAISS retrieves relevant document information.
7. Retrieved context is sent to the Groq LLM.
8. AI generates context-aware answers.
9. Chat history is saved for future access.

---

## 🔐 Security

* JWT-based Authentication
* Argon2 Password Hashing
* User-Specific Document Access
* Protected Document Operations
* Secure Password Reset with Expiring Tokens
* API Rate Limiting
* Environment Variables for Sensitive Credentials

---

## 📌 Future Improvements

* Multi-Document Question Answering
* OCR Support for Scanned Documents
* AI Document Summarization
* Advanced Document Analytics

---

## 👨‍💻 Developer

**Project:** IntelliDoc AI

**Category:** Artificial Intelligence / Machine Learning / Generative AI

**Architecture:** Retrieval-Augmented Generation (RAG)

**Frontend:** Streamlit

**Backend:** FastAPI

---

⭐ If you find this project interesting, consider giving this repository a star!
