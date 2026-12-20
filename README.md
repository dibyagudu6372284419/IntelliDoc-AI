# IntelliDoc AI – Intelligent Document Assistant

An AI-powered document assistant that allows users to upload documents, ask questions, and receive intelligent answers using Retrieval-Augmented Generation (RAG).

IntelliDoc AI combines Large Language Models (LLMs), vector search, and document processing to make information retrieval easier, faster, and more efficient.

---

## 🚀 Features

### 🔐 User Authentication

* User registration and login.
* Secure password hashing using Argon2.
* JWT-based authentication.
* Forgot password with email-based password reset.
* Secure, expiring, single-use reset tokens.
* User-specific document access.

### 📄 Document Management

* Upload PDF, DOCX, and TXT documents.
* Extract text from uploaded documents.
* Automatic text chunking.
* Generate document embeddings.
* Store and manage document information.
* Preview, download, and delete documents.

### 🤖 AI-Powered Assistant

* Ask questions about uploaded documents.
* Retrieve relevant information using FAISS vector search.
* Generate contextual answers using the Groq LLM.
* RAG-based question-answering system.
* Save and manage chat history.

### 🎤 Voice Assistance

* Ask questions using voice input.
* Listen to AI-generated answers.
* Stop voice playback.

### 📊 Dashboard and Analytics

* Dashboard with document statistics.
* Document management overview.
* Analytics dashboard.
* Application settings.
* Dark mode and light mode.

### 🛡️ Security

* Password hashing using Argon2.
* JWT authentication.
* User-specific document access.
* Document ownership verification.
* API rate limiting using SlowAPI.

---

## 🛠️ Technology Stack

| Category             | Technologies       |
| -------------------- | ------------------ |
| Frontend             | Streamlit          |
| Backend              | FastAPI            |
| Programming Language | Python             |
| LLM                  | Groq API           |
| Embedding Model      | all-MiniLM-L6-v2   |
| Vector Database      | FAISS              |
| Database             | MySQL              |
| Authentication       | JWT, Argon2        |
| Document Processing  | PyPDF, python-docx |
| API Rate Limiting    | SlowAPI            |
| Version Control      | Git and GitHub     |

---

## 📸 Application Screenshots

### 1. Login and Registration
![Login and Registration](./screenshots/login.png)

### 2. Dashboard
![Dashboard](./screenshots/dashboard.png)

### 3. Document Management
![Document Management](./screenshots/documents.png)

### 4. AI Assistant
![AI Assistant](./screenshots/ai-assistant.png)

### 5. Analytics Dashboard
![Analytics Dashboard](./screenshots/analytics.png)

### 6. Settings
![Settings](./screenshots/settings.png)

---

## 📂 Project Structure

```
IntelliDoc-AI/
│
├── backend/
│   ├── __init__.py
│   ├── auth.py
│   ├── chunking.py
│   ├── config.py
│   ├── database.py
│   ├── document_processor.py
│   ├── embedding_service.py
│   ├── faiss_service.py
│   ├── llm_service.py
│   ├── main.py
│   └── retrieval_service.py
│
├── frontend/
│   └── app.py
│
├── screenshots/
│   ├── login.png
│   ├── dashboard.png
│   ├── documents.png
│   ├── ai-assistant.png
│   ├── analytics.png
│   └── settings.png
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

---

## ⚙️ Installation and Setup

Follow these steps to run IntelliDoc AI locally.

### 1. Clone the Repository

```
git clone https://github.com/YOUR_USERNAME/IntelliDoc-AI.git
```

```
cd IntelliDoc-AI
```

Replace `<span>YOUR_USERNAME</span>` with your GitHub username.

### 2. Create a Conda Environment

```
conda create -n py312 python=3.12
```

Activate the environment:

```
conda activate py312
```

### 3. Install Dependencies

```
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `<span>.env</span>` file in the project root directory.

Use `<span>.env.example</span>` as a reference and add your own credentials:

```
GROQ_API_KEY=your_groq_api_key_here

DATABASE_URL=mysql+pymysql://username:password@localhost/intellidoc_db

GMAIL_ADDRESS=your_gmail@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password

FRONTEND_RESET_URL=http://localhost:8501
```

**Important:** Never upload your actual `<span>.env</span>` file or API keys to GitHub.

### 5. Configure MySQL

* Install and start MySQL.
* Create a database named `<span>intellidoc_db</span>`.
* Configure the database connection in your `<span>.env</span>` file.

### 6. Start the Backend

Open a terminal in the project root:

```
conda activate py312
```

Run:

```
uvicorn backend.main:app --reload
```

Backend URL:

```
http://127.0.0.1:8000
```

API documentation:

```
http://127.0.0.1:8000/docs
```

### 7. Start the Frontend

Open another terminal in the project root:

```
conda activate py312
```

Run:

```
streamlit run frontend/app.py
```

Frontend URL:

```
http://localhost:8501
```

---

## 🔄 How IntelliDoc AI Works

1. **User Authentication:** Users register or log in securely.
2. **Document Upload:** Users upload PDF, DOCX, or TXT documents.
3. **Text Extraction:** The system extracts text from uploaded documents.
4. **Text Chunking:** Extracted text is divided into smaller chunks.
5. **Embedding Generation:** The embedding model converts chunks into numerical vectors.
6. **Vector Storage:** FAISS stores the vectors for efficient similarity search.
7. **Question Processing:** Users ask questions about their uploaded documents.
8. **Information Retrieval:** The system retrieves relevant document chunks.
9. **AI Response Generation:** Groq generates contextual answers using the retrieved information.
10. **Chat History:** Conversations are saved for later access.

---

## 🔒 Security

IntelliDoc AI includes several security features:

* Argon2 password hashing.
* JWT-based authentication.
* Secure password reset tokens.
* User-specific document access.
* Document ownership verification.
* API rate limiting.
* Environment variables for sensitive credentials.

---

## 🔮 Future Improvements

* Support for additional document formats.
* Improved multilingual question answering.
* Advanced document summarization.
* More advanced analytics.
* Cloud deployment.
* Improved voice interaction.

---

## 👨‍💻 Developer

**Dibyajyoti Behera**

MCA Student | AI/ML Developer | Python Developer

Interested in Artificial Intelligence, Machine Learning, and Full-Stack Development.

---

## ⭐ Support

If you find this project useful, please consider giving it a ⭐ on GitHub.

Thank you for visiting IntelliDoc AI!
