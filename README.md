
# 📘 Electronics Book Assistant

An AI-powered Electronics Book Assistant built using Python, Streamlit, Gemini API and Retrieval-Augmented Generation (RAG).

## Features

- Ask questions from Electronics textbooks.
- Retrieve relevant textbook content using hybrid search.
- Combine FAISS vector search and BM25 keyword search.
- Reciprocal Rank Fusion (RRF).
- Cross-encoder reranking of the top 15 candidates.
- Generate answers using Gemini.
- Display textbook references and PDF page numbers.
- Ohm's Law calculator using SymPy.
- Retrieval evaluation: vector-only vs hybrid retrieval.

## Technologies Used

- Python
- Streamlit
- Google Gemini API
- FAISS
- FastEmbed
- BM25
- SymPy
- PyMuPDF

## System Architecture

```text
Electronics PDF Textbooks
          |
          v
   Text Extraction
          |
          v
    Text Chunking
          |
          v
   BGE Embeddings
          |
          v
     FAISS Index
          |
          v
       User Query
          |
     +----+----+
     |         |
     v         v
Vector Search  BM25 Search
     |         |
     +----+----+
          |
          v
 Reciprocal Rank Fusion
          |
          v
   Top 15 Candidates
          |
          v
 Cross-Encoder Reranking
          |
          v
    Best 5 Chunks
          |
          v
      Gemini API
          |
          v
   Answer with Sources
```

## Installation

1. Clone or download this repository.

2. Install the required packages:

```bash
pip install -r requirements.txt
```

3. Set your Gemini API key in PowerShell:

```powershell
$env:GEMINI_API_KEY="YOUR_API_KEY"
```

4. Run the application:

```bash
streamlit run app.py
```

## Evaluation Results

Evaluation was performed using the same 10 questions for both retrieval methods.

| Retrieval Method | Top-5 Hits | Hit Rate |
|---|---:|---:|
| Vector-only | 7/10 | 70.0% |
| Hybrid + Reranking | 8/10 | 80.0% |

Improvement: 10 percentage points.

## Project Structure

```text
Electronic_book/
│
├── app.py
├── README.md
├── requirements.txt
├── evaluation_results.txt
│
├── books/
│   └── (Place textbook PDFs here)
│
├── storage/
│   ├── chunks.jsonl
│   ├── faiss.index
│   └── vector_metadata.json
│
├── src/
│   ├── extract_and_chunk.py
│   ├── build_vector_index.py
│   ├── hybrid_search.py
│   ├── rag_pipeline.py
│   ├── calculator.py
│   └── test_gemini.py
│
└── evaluation/
    └── evaluate.py
```

## Notes

- The textbook PDFs are not included in the repository.
- A valid Gemini API key is required to generate answers.
- The evaluation uses 10 test questions.
- Textbook references include book names, sections and PDF page numbers.

## Author

Electronics Book Assistant Project

## Setup Instructions

### 1. Clone the repository

git clone https://github.com/krishlharini2006-code/Electronics-Book-Assistant.git

cd Electronics-Book-Assistant

### 2. Install dependencies

pip install -r requirements.txt

### 3. Add textbook PDFs

Place these two PDFs inside the books/ folder:

- Fiore_DC_Electrical_Circuit_Analysis.pdf
- Fiore_Semiconductor_Devices.pdf

### 4. Build the search index

python src/extract_and_chunk.py

python src/build_vector_index.py

### 5. Configure Gemini API

In PowerShell:

$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"

Each user must provide their own API key.

### 6. Run the application

streamlit run app.py

## Demo Video

[Watch the Electronics Book Assistant Demo](https://drive.google.com/file/d/1cezJO2bKn8Rzd3TY5M1CPI3VFoVoJ4SR/view?usp=sharing)
