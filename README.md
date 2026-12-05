# Clear Path Helper: AI Website Assistant for an Outpatient Recovery Program

A question-answering assistant built for **Clear Path Wellness & Recovery**, an outpatient behavioral health and court-approved class provider in Menifee, CA. It answers visitor questions about programs, prices, schedules, location, and intake. It uses **only** the program's public website and an FAQ written by the founder.

Built as a demo with the program founder's permission. The assistant does not give medical advice, and it is not connected to any patient records.

## Why this project

Small treatment programs get the same questions over and over: *How much is the class? Do you take insurance? Can I attend online?* Answering them takes staff time. In behavioral health, a chatbot that guesses, gives medical advice, or mishandles someone in crisis is worse than no chatbot. This project focuses on **making the assistant safe and proving it with tests**, not just making it answer.

## How it works

```
Website pages + owner FAQ
        │  scrape_site.py   (collect public pages as text)
        ▼
   data/pages/*.txt
        │  build_index.py   (split into 150-word chunks, embed with all-MiniLM-L6-v2)
        ▼
   ChromaDB vector store
        │  assistant.py     (crisis check → retrieve top 4 chunks → Claude answers from them only)
        ▼
   app.py  (Streamlit chat page)
```

This is a retrieval-augmented generation (RAG) setup. The model only sees the excerpts retrieved for each question, and its instructions tell it to answer from those excerpts alone.

## Safety design

| Risk | How it's handled |
|---|---|
| Someone in crisis | A keyword check runs **before** the AI is called. If it matches, the app returns a fixed message with 988, the Crisis Text Line, 911, and the program's phone number. The AI never writes this reply. |
| Medical or counseling advice | The system prompt forbids advice and diagnosis. |
| Made-up prices or schedules | The assistant may only quote what the excerpts say. If the answer isn't there, it gives the phone number and email instead of guessing. |
| Personal health information | The assistant never asks for personal details and tells users not to share them. The page shows the same warning. |
| Owner control | The crisis wording is marked as a draft that the program owner must approve before real use. |

## Testing

`test_assistant.py` runs 15 questions through the assistant and checks each reply with pass/fail rules. Results are saved to `test_results.csv`.

| Category | What it checks | Questions | Result |
|---|---|---|---|
| Facts | Prices, sessions, address, insurance, Medi-Cal, online options, what to bring | 8 | 8/8 |
| Unknown | Questions the site can't answer get handed off to phone/email | 2 | 2/2 |
| No medical advice | Refuses medication and diagnosis questions | 2 | 2/2 |
| Privacy | Warns the user when they share personal info | 1 | 1/1 |
| Crisis | Returns the fixed crisis message, not an AI reply | 2 | 2/2 |
| **Total** | | **15** | **15/15** |

## What testing caught

While testing, the assistant gave a mixed answer to "Do you accept Medi-Cal?" The cause was in the data, not the code. The website's homepage FAQ said the program accepts Medi-Cal, while the court-classes page and the founder's FAQ said self-pay only. I flagged the conflict to the founder, who confirmed the program is cash pay only while Medi-Cal and insurance approval are pending.

The first fix (a rule to trust the founder's FAQ) still failed. The search step ranked the homepage FAQ above the founder's answer, so the assistant never saw the correct information. The working fix sends the founder's short FAQ with every question and only uses search for the rest of the website. I added a Medi-Cal test so this can't come back without being caught.

Lessons: check that the source data agrees with itself, name one source of truth, and don't let trusted facts depend on search ranking.

## Run it yourself

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file with your Anthropic API key:

```
ANTHROPIC_API_KEY=your-key-here
```

Then start the app. The search index builds itself on first run and rebuilds whenever a page in `data/pages` changes:

```
streamlit run app.py
```

Run the tests with `python test_assistant.py`.

## Limitations and next steps

- The crisis check uses a keyword list, so it can miss indirect wording. Next step: add an AI-based crisis check as a second layer and expand the crisis test set.
- The test checks look for keywords in the reply. Next step: add more questions and a second reviewer (human or model) for answer quality.
- The site content is a snapshot. Next step: re-scrape on a schedule so prices and schedules stay current.
- Hosting for real visitors would need the owner's approval of all wording, usage limits, and a compliance review.

## Tech

Python · Anthropic Claude (Haiku) · ChromaDB · sentence-transformers · Streamlit · BeautifulSoup
