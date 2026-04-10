# 🕯 Ember — Grief Journal with AI Pattern Analysis

A Django application that combines genuine empathy with advanced backend engineering.
Built to demonstrate intermediate-to-senior level software architecture.

---

## Architecture Overview

This project implements **three advanced technical features** beyond basic CRUD:

### 1. Emotional Data Warehouse (OLAP Integration)

The `EmotionalFact` model acts as an **OLAP fact table**:

```
Dimensions:  Time (year/month/week/day/hour) × Topic × Day-of-week
Measures:    Valence, Arousal, Cognitive Score, Word Count
```

This allows multi-dimensional GROUP BY queries such as:
> *"Your emotional valence drops by 30% when discussing work during the last week of the month."*

See: `journal/analytics.py` → `get_topic_valence_matrix()`, `get_valence_by_day_of_week()`

### 2. Entity Relationship Graph

The `EntityNode` + `EntityEdge` models form a **weighted, directed graph** of concepts
extracted from journal entries. Edges are strengthened each time two concepts co-occur.

- **Nodes**: people, places, topics, emotions extracted by the NLP pipeline
- **Edges**: co-occurrence weight + running average of emotional valence when both appear
- **Visualization**: D3.js force-directed graph at `/graph/`

Graph traversal enables questions like:
> *"What is emotionally connected to 'holidays' in this user's writing?"*

See: `journal/models.py` → `EntityNode`, `EntityEdge`
See: `journal/nlp_pipeline.py` → `update_entity_graph()`

### 3. Linguistic Shift Detection (Pennebaker NLP Pipeline)

A custom NLP pipeline (no external API required) tracks **cognitive processing language**:

| Word Type     | Examples                              | Significance                        |
|---------------|---------------------------------------|-------------------------------------|
| Causal words  | because, reason, therefore, caused    | Meaning-attribution; sense-making   |
| Insight words | realize, understand, notice, accept   | Active cognitive processing         |

The `LinguisticProfile` model tracks these ratios via exponential moving average,
deriving a **healing stage**: Raw Grief → Processing → Meaning Making → Integration

See: `journal/nlp_pipeline.py` → `analyze_linguistic_features()`
See: `journal/models.py` → `LinguisticProfile.update_stage()`

---

## Research Foundation

If an interviewer asks *"Why did you build it this way?"*:

1. **Pennebaker, J.W. (1997)**. *Opening Up: The Healing Power of Expressing Emotions.*
   — Proves that translating traumatic experiences into coherent language improves psychological health.
   — Justifies the core existence of this application.

2. **Calvo, R.A. et al. (2017)**. *Natural language processing in mental health applications using non-clinical texts.*
   — Provides taxonomy for ethically inferring mental states from everyday writing.
   — Supports passive AI pattern detection over active chatbot interaction.

3. **Expressive writing and use of cognitive words on meaning making and post-traumatic growth (2019).**
   — Validates the specific cognitive word categories tracked by the NLP pipeline.
   — Provides scientific baseline for the `LinguisticProfile.healing_stage` derivation.

---

## Setup & Running

### Prerequisites
- Python 3.10+
- pip

### Install

```bash
cd grief_journal
pip install -r requirements.txt
```

### Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser  # optional, for admin
```

### Run

```bash
python manage.py runserver
```

Visit: http://127.0.0.1:8000

---

## Production Deployment

This repo is configured for deployment, but the actual deployment steps must be executed on your host or platform.

1. Copy `.env.example` to `.env` and fill in real values:
   - `SECRET_KEY`
   - `DEBUG=False`
   - `ALLOWED_HOSTS=yourdomain.com`
   - `DATABASE_URL=postgres://USER:PASSWORD@HOST:PORT/NAME`
   - `ANTHROPIC_API_KEY` (optional)

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Collect static files:

```bash
python manage.py collectstatic --noinput
```

4. Run migrations on the host:

```bash
python manage.py migrate
```

5. Create an admin user if you need Django admin access:

```bash
python manage.py createsuperuser
```

6. Start the app with Gunicorn (or let the platform use `Procfile`):

```bash
gunicorn grief_journal.wsgi --log-file -
```

7. Set `ALLOWED_HOSTS` to your deployed domain, not `*`.

---

## Project Structure

```
grief_journal/
├── grief_journal/          # Django project config
│   ├── settings.py         # OLAP dual-database config
│   └── urls.py
├── journal/                # Main app
│   ├── models.py           # JournalEntry, EmotionalFact, EntityNode/Edge, LinguisticProfile
│   ├── nlp_pipeline.py     # 3-stage NLP: sentiment → entities → linguistic shift
│   ├── analytics.py        # OLAP query layer
│   ├── views.py
│   └── migrations/
├── templates/journal/      # All HTML templates
├── static/
│   ├── css/main.css        # Full design system
│   └── js/main.js
└── requirements.txt
```

---

## Data Flow

```
User writes entry
       │
       ▼
  JournalEntry (saved)
       │
       ▼
  run_pipeline(entry)
       ├─► Stage 1: analyze_sentiment()     → valence, arousal, dominant_emotion
       ├─► Stage 2: extract_entities()      → EntityNode/Edge graph update
       └─► Stage 3: analyze_linguistic()    → causal/insight word counts
                │
                ├─► EmotionalFact (OLAP fact row)
                └─► LinguisticProfile.update_stage()
```

---

## Key URLs

| URL              | Description                          |
|------------------|--------------------------------------|
| `/`              | Landing page                         |
| `/dashboard/`    | Dashboard with OLAP insights + charts|
| `/entries/new/`  | Write a new entry                    |
| `/entries/`      | All entries list                     |
| `/analytics/`    | Deep analytics (cognitive trend etc.)|
| `/graph/`        | D3.js entity relationship graph      |
| `/admin/`        | Django admin                         |

---

## Tech Stack

- **Backend**: Django 4.2, SQLite (dual-DB: transactional + analytics)
- **NLP**: Custom pure-Python pipeline (Pennebaker-inspired lexicons)
- **Frontend**: Vanilla HTML/CSS/JS, Chart.js, D3.js
- **Design**: Cormorant Garamond + DM Mono, dark contemplative aesthetic

---

## Interview Talking Points

- "I used an OLAP fact table pattern to separate analytical from transactional workloads"
- "The entity graph uses weighted co-occurrence edges — stronger edges mean more frequent co-mention"
- "The NLP pipeline is evidence-based — I grounded each feature in published research"
- "The LinguisticProfile uses exponential moving average to weight recent entries more heavily"
- "I deliberately chose no external AI API — the insight comes from data architecture, not an LLM"
