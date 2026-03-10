# 🤖 AI Interview Evaluation Layer

An advanced **Technical Evaluation Engine** that performs a rigorous three-way semantic cross-check between Job Descriptions, Candidate Resumes, and Interview Transcripts. Built with **FastAPI** and powered by **Gemini 2.0 Flash**.

## 🌟 Key Features

* **Three-Way Semantic Analysis:** Cross-references JD requirements, resume claims, and live Q&A to detect depth of understanding.
* **Hallucination Detection:** Identifies discrepancies where a candidate’s interview performance fails to substantiate resume claims.
* **Automated Scoring:** Generates objective competency scores (0-100) based on demonstrated evidence rather than buzzwords.
* **Modular Architecture:** Seamlessly integrates with upstream Resume Parsing and JD Summarization modules.
* **Robust JSON Normalization:** Custom logic to ensure consistent AI responses and safe parsing.

---

## 🏗️ System Architecture

The Evaluation Layer acts as a central intelligence hub, orchestrating data from multiple microservices:

1. **Resume Parser:** Extracts structured data from PDF uploads.
2. **JD Module:** Generates structured requirements from plain-text job details.
3. **Gemini 2.0 Flash:** Processes the consolidated context to provide a final hiring verdict.

---

## 🚀 Getting Started

### 1. Prerequisites

* Python 3.10+
* Google Gemini API Key

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/palakmittal-19/AI-Interview-Assistant.git
cd AI-Interview-Assistant

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
[cite_start]
http://googleusercontent.com/immersive_entry_chip/0

---

## 🎓 About the Author
**Palak Mittal** *B.Tech in Electronics and Computer Engineering (Class of 2026)*
Interested in AI/ML, Data Structures, and Building Intelligent Agents.

---



```
