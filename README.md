# LearnMate Lite — AI Career Path & Skill Gap Advisor

A beginner-friendly Streamlit app that helps students discover the right tech career path, identify their skill gaps, and receive a personalised week-by-week learning roadmap — with optional AI mentor guidance powered by IBM Granite via watsonx.ai.

---

## Features

| Feature | Description |
|---|---|
| **Career Match** | Scores all 4 supported roles against the student's skills, interests, and career goal |
| **Skill Gap Analysis** | Shows matched and missing skills with a readiness percentage |
| **Week-by-Week Roadmap** | Distributes curated topics across 30 / 60 / 90 days, prepending catch-up topics for missing skills |
| **Free Resources** | Curated free courses and tools per role |
| **Mini Projects** | Two portfolio-ready project ideas per role with dataset hints |
| **AI Mentor** | Granite-powered personalised guidance and roadmap refinement |
| **Graceful Degradation** | App runs fully without Granite credentials — only the AI sections show a setup message |

**Supported Roles:** Data Analyst · Web Developer · AI/ML Engineer · Business Analyst

---

## Folder Structure

```
learn/
│
├── app.py                  # Streamlit entry point
│
├── data/
│   ├── roles.json          # Role descriptions, interests, skills, goal keywords
│   ├── resources.json      # Free courses and tools per role
│   ├── projects.json       # Mini project ideas per role
│   └── roadmaps.json       # 30/60/90-day topic plans per role
│
├── utils/
│   ├── loaders.py          # Safe UTF-8 JSON loaders
│   ├── fit_score.py        # Weighted role-fit scoring
│   ├── skill_gap.py        # Skill gap and readiness analysis
│   ├── roadmap.py          # Week-wise roadmap generator
│   ├── prompts.py          # Prompt builders for Granite
│   └── granite_helper.py   # IBM watsonx.ai Granite wrapper
│
├── requirements.txt        # Python dependencies
├── .env.example            # Credential template (copy to .env)
└── README.md
```

---

## Setup Steps

### 1. Clone or download the project

```bash
git clone <your-repo-url>
cd learn
```

### 2. Create and activate a virtual environment (recommended)

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Enable the AI Mentor

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
WATSONX_API_KEY=your_actual_api_key
WATSONX_PROJECT_ID=your_actual_project_id
WATSONX_URL=https://us-south.ml.cloud.ibm.com
MODEL_ID=ibm/granite-3-3-8b-instruct
```

Install the IBM SDK:

```bash
pip install ibm-watsonx-ai
```

---

## How to Run

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501` in your browser.

---

## Where to Add Granite Credentials

All Granite configuration lives in **two places**:

| File | What to change |
|---|---|
| `.env` | Your real API key, project ID, URL, and model ID |
| `utils/granite_helper.py` | Generation parameters (`_MAX_NEW_TOKENS`, `_DECODING_METHOD`, `_REPETITION_PENALTY`) if you want to tune the model output |

The app reads `.env` automatically at startup via `python-dotenv`.  
You do **not** need to change `app.py` or any other file.

---

## Sample Demo Input

Use this input to test the full flow end-to-end:

| Field | Value |
|---|---|
| **Name** | Swara |
| **Background** | IT Engineering |
| **Interests** | data, analytics, business |
| **Current Skills** | Excel, Python |
| **Career Goal** | Get a data analyst internship in 2 months |
| **Hours / day** | 2 |
| **Duration** | 60 days |

### Expected output

- **Top match:** Data Analyst (highest fit score)
- **Matched skills:** Excel, Python
- **Missing skills:** SQL, Data Visualization, Statistics, Power BI or Tableau
- **Roadmap theme:** Core Skills (60-day phase)
- **Week 1** starts with catch-up topics for missing skills
- **Resources:** Google Data Analytics Certificate, Kaggle SQL, StatQuest, etc.
- **Projects:** Sales Performance Dashboard · World Happiness EDA

---

## Notes

- The app works fully **without** Granite credentials — only Sections 7 and 8 show a setup message.
- All data is loaded from the `data/` JSON files; no internet connection is required for the core features.
- Role scoring is deterministic — the same inputs always produce the same ranking.
