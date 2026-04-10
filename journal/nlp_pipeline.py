"""
nlp_pipeline.py — Custom NLP Pipeline for Grief Journal

Three-stage pipeline:
  Stage 1: Sentiment + Emotion Detection
  Stage 2: Entity Extraction + Graph Update
  Stage 3: Linguistic Shift Detection (Pennebaker cognitive words)

No external API required — pure Python NLP.
"""

import re
import json
import math
from collections import Counter
from itertools import combinations


# ─────────────────────────────────────────────────────────────
# WORD LEXICONS (Pennebaker LIWC-inspired)
# ─────────────────────────────────────────────────────────────

CAUSAL_WORDS = {
    'because', 'cause', 'caused', 'causes', 'reason', 'reasons', 'therefore',
    'thus', 'hence', 'consequently', 'since', 'so', 'accordingly', 'result',
    'resulted', 'results', 'due', 'owing', 'leads', 'led', 'makes', 'made',
    'trigger', 'triggered', 'stemmed', 'stems', 'brought', 'produce', 'produced',
}

INSIGHT_WORDS = {
    'realize', 'realized', 'realizing', 'understand', 'understood', 'understanding',
    'notice', 'noticed', 'noticing', 'think', 'thinking', 'thought', 'know',
    'knew', 'knowing', 'consider', 'considered', 'aware', 'awareness', 'insight',
    'recognize', 'recognized', 'see', 'seen', 'feel', 'felt', 'sense', 'sensed',
    'reflect', 'reflected', 'contemplate', 'wonder', 'wondered', 'accept',
    'accepted', 'accepting', 'acknowledge', 'acknowledged', 'process', 'processed',
    'comprehend', 'comprehended', 'grasp', 'grasped', 'discover', 'discovered',
}

POSITIVE_EMOTION_WORDS = {
    'happy', 'joy', 'grateful', 'gratitude', 'love', 'peace', 'calm', 'hopeful',
    'hope', 'better', 'good', 'warm', 'comfort', 'comforted', 'strong', 'strength',
    'beautiful', 'glad', 'blessed', 'proud', 'smile', 'laugh', 'light', 'okay',
    'healing', 'healed', 'grow', 'growth', 'forward', 'remember', 'cherish',
    'treasure', 'appreciate', 'thankful', 'serene', 'gentle', 'soft',
}

NEGATIVE_EMOTION_WORDS = {
    'sad', 'grief', 'grieve', 'loss', 'lost', 'pain', 'hurt', 'cry', 'cried',
    'crying', 'miss', 'missing', 'lonely', 'alone', 'empty', 'hollow', 'dark',
    'fear', 'afraid', 'anxious', 'anxiety', 'anger', 'angry', 'rage', 'guilty',
    'guilt', 'shame', 'ashamed', 'broken', 'shattered', 'numb', 'hopeless',
    'helpless', 'devastated', 'devastation', 'despair', 'tired', 'exhausted',
    'heavy', 'burden', 'overwhelmed', 'suffocating', 'stuck', 'trapped',
}

EMOTION_LABELS = {
    'sadness': NEGATIVE_EMOTION_WORDS & {'sad', 'grief', 'grieve', 'cry', 'cried', 'miss', 'missing', 'lonely', 'empty'},
    'fear': {'fear', 'afraid', 'anxious', 'anxiety', 'scared', 'terrified', 'dread'},
    'anger': {'anger', 'angry', 'rage', 'furious', 'frustrated', 'irritated', 'resentment'},
    'guilt': {'guilty', 'guilt', 'shame', 'ashamed', 'regret', 'regrets', 'sorry', 'blame'},
    'hope': {'hope', 'hopeful', 'better', 'forward', 'healing', 'grow', 'growth', 'okay'},
    'love': {'love', 'cherish', 'treasure', 'grateful', 'gratitude', 'thankful', 'appreciate'},
    'numbness': {'numb', 'empty', 'hollow', 'blank', 'nothing', 'void', 'disconnected'},
}

# Simple entity pattern matching (no spaCy required)
PERSON_INDICATORS = {'my', 'his', 'her', 'their', 'mom', 'dad', 'mother', 'father',
                     'brother', 'sister', 'friend', 'husband', 'wife', 'partner',
                     'daughter', 'son', 'grandma', 'grandpa', 'uncle', 'aunt', 'cousin'}

PLACE_WORDS = {'home', 'house', 'hospital', 'church', 'park', 'beach', 'school',
               'work', 'office', 'city', 'town', 'room', 'kitchen', 'garden', 'road'}

TOPIC_WORDS = {
    'work': {'work', 'job', 'career', 'office', 'boss', 'colleague', 'meeting', 'deadline'},
    'health': {'health', 'sick', 'ill', 'doctor', 'hospital', 'medicine', 'pain', 'body'},
    'family': {'family', 'mom', 'dad', 'sister', 'brother', 'parent', 'child', 'kids'},
    'memory': {'remember', 'memory', 'memories', 'past', 'used', 'before', 'back', 'once'},
    'future': {'future', 'tomorrow', 'someday', 'will', 'going', 'plan', 'hope', 'wish'},
    'spirituality': {'god', 'faith', 'prayer', 'spirit', 'soul', 'meaning', 'purpose'},
}


# ─────────────────────────────────────────────────────────────
# TOKENIZER
# ─────────────────────────────────────────────────────────────

def tokenize(text):
    """Lowercase word tokenizer, strips punctuation."""
    words = re.findall(r"\b[a-zA-Z']+\b", text.lower())
    # Remove common stopwords that don't affect meaning
    stopwords = {'the', 'a', 'an', 'is', 'it', 'in', 'on', 'at', 'to', 'of', 'and', 'or', 'but'}
    return [w for w in words if w not in stopwords]


# ─────────────────────────────────────────────────────────────
# STAGE 1: SENTIMENT ANALYSIS
# ─────────────────────────────────────────────────────────────

def analyze_sentiment(text):
    """
    Compute valence (-1 to +1), arousal (0 to 1), and dominant emotion.
    Uses lexicon-based scoring — no external API needed.
    """
    words = tokenize(text)
    word_count = len(words)

    if word_count == 0:
        return {'valence': 0.0, 'arousal': 0.0, 'dominant_emotion': 'neutral',
                'positive_count': 0, 'negative_count': 0}

    pos_count = sum(1 for w in words if w in POSITIVE_EMOTION_WORDS)
    neg_count = sum(1 for w in words if w in NEGATIVE_EMOTION_WORDS)

    # Valence: normalized difference
    valence = (pos_count - neg_count) / max(word_count * 0.1, 1)
    valence = max(-1.0, min(1.0, valence))

    # Arousal: total emotion density
    arousal = (pos_count + neg_count) / max(word_count * 0.1, 1)
    arousal = max(0.0, min(1.0, arousal))

    # Dominant emotion
    emotion_scores = {}
    for emotion, lexicon in EMOTION_LABELS.items():
        score = sum(1 for w in words if w in lexicon)
        if score > 0:
            emotion_scores[emotion] = score

    dominant_emotion = max(emotion_scores, key=emotion_scores.get) if emotion_scores else 'neutral'

    return {
        'valence': round(valence, 4),
        'arousal': round(arousal, 4),
        'dominant_emotion': dominant_emotion,
        'positive_count': pos_count,
        'negative_count': neg_count,
    }


# ─────────────────────────────────────────────────────────────
# STAGE 2: ENTITY EXTRACTION
# ─────────────────────────────────────────────────────────────

def extract_entities(text):
    """
    Extract named concepts and categorize them.
    Returns list of {'label': str, 'category': str} dicts.
    """
    words = tokenize(text)
    word_set = set(words)
    entities = []

    # Detect topic entities
    for topic, vocab in TOPIC_WORDS.items():
        overlap = word_set & vocab
        if overlap:
            entities.append({'label': topic, 'category': 'topic'})

    # Detect place entities
    place_matches = word_set & PLACE_WORDS
    for p in place_matches:
        entities.append({'label': p, 'category': 'place'})

    # Detect person mentions (capitalised words not at start of sentence)
    sentences = re.split(r'[.!?]', text)
    for sentence in sentences:
        sent_words = sentence.strip().split()
        for i, w in enumerate(sent_words):
            if i > 0 and w[0].isupper() and len(w) > 2 and w.isalpha():
                entities.append({'label': w.lower(), 'category': 'person'})

    # Detect emotional themes
    for emotion in EMOTION_LABELS:
        if any(w in EMOTION_LABELS[emotion] for w in words):
            entities.append({'label': emotion, 'category': 'emotion'})

    # Deduplicate
    seen = set()
    unique = []
    for e in entities:
        key = (e['label'], e['category'])
        if key not in seen:
            seen.add(key)
            unique.append(e)

    return unique[:15]  # cap at 15 per entry


def update_entity_graph(user, entities, valence):
    """
    Update EntityNode and EntityEdge records for this user.
    Increments co-occurrence weights between all entity pairs.
    """
    from journal.models import EntityNode, EntityEdge

    nodes = {}
    for e in entities:
        node, created = EntityNode.objects.get_or_create(
            user=user,
            label=e['label'],
            defaults={'category': e['category']}
        )
        node.mention_count += 1
        node.total_valence += valence
        node.category = e['category']
        node.save()
        nodes[e['label']] = node

    # Create/strengthen edges between co-occurring entities
    node_list = list(nodes.values())
    for n1, n2 in combinations(node_list, 2):
        # Always store edge with lower PK as source for consistency
        src, tgt = (n1, n2) if n1.pk < n2.pk else (n2, n1)
        edge, created = EntityEdge.objects.get_or_create(
            user=user, source=src, target=tgt,
            defaults={'co_valence': valence}
        )
        if not created:
            # Running average of co-valence
            edge.co_valence = (edge.co_valence * edge.weight + valence) / (edge.weight + 1)
            edge.weight += 1
            edge.save()


# ─────────────────────────────────────────────────────────────
# STAGE 3: LINGUISTIC SHIFT DETECTION
# Pennebaker cognitive processing words
# ─────────────────────────────────────────────────────────────

def analyze_linguistic_features(text):
    """
    Count causal words, insight words, and compute cognitive processing score.
    Scientific basis: Pennebaker (1997), and subsequent replication studies.
    """
    words = tokenize(text)
    word_count = len(words)

    causal_count = sum(1 for w in words if w in CAUSAL_WORDS)
    insight_count = sum(1 for w in words if w in INSIGHT_WORDS)

    return {
        'causal_word_count': causal_count,
        'insight_word_count': insight_count,
        'word_count': word_count,
    }


def update_linguistic_profile(user, entry):
    """
    Incrementally update the user's LinguisticProfile after a new entry.
    Uses running weighted average to smooth out single-entry noise.
    """
    from journal.models import LinguisticProfile

    profile, _ = LinguisticProfile.objects.get_or_create(user=user)
    n = profile.total_entries_analyzed

    new_score = entry.cognitive_processing_score
    new_causal = (entry.causal_word_count / max(entry.word_count, 1)) * 100
    new_insight = (entry.insight_word_count / max(entry.word_count, 1)) * 100

    # Exponential moving average (α=0.3) — recent entries weighted more
    alpha = 0.3
    if n == 0:
        profile.avg_cognitive_score = new_score
        profile.avg_causal_ratio = new_causal
        profile.avg_insight_ratio = new_insight
        profile.baseline_valence = entry.valence or 0.0
    else:
        profile.avg_cognitive_score = alpha * new_score + (1 - alpha) * profile.avg_cognitive_score
        profile.avg_causal_ratio = alpha * new_causal + (1 - alpha) * profile.avg_causal_ratio
        profile.avg_insight_ratio = alpha * new_insight + (1 - alpha) * profile.avg_insight_ratio

        # Baseline = average of first 3 entries
        if n == 2:
            from django.db.models import Avg
            from journal.models import JournalEntry
            baseline = JournalEntry.objects.filter(user=user).order_by('created_at')[:3].aggregate(Avg('valence'))
            profile.baseline_valence = baseline['valence__avg'] or 0.0

    if new_score > profile.peak_cognitive_score:
        profile.peak_cognitive_score = new_score

    profile.total_entries_analyzed = n + 1
    profile.update_stage()
    profile.save()


# ─────────────────────────────────────────────────────────────
# MAIN PIPELINE RUNNER
# ─────────────────────────────────────────────────────────────

def run_pipeline(entry):
    """
    Run all three stages on a JournalEntry and persist results.
    Called asynchronously after entry save.
    """
    from journal.models import EmotionalFact

    text = entry.body
    user = entry.user

    # Stage 1: Sentiment
    sentiment = analyze_sentiment(text)
    entry.valence = sentiment['valence']
    entry.arousal = sentiment['arousal']
    entry.dominant_emotion = sentiment['dominant_emotion']
    entry.positive_emotion_word_count = sentiment['positive_count']
    entry.negative_emotion_word_count = sentiment['negative_count']

    # Stage 2: Entities
    entities = extract_entities(text)
    entry.entities = entities
    update_entity_graph(user, entities, sentiment['valence'])

    # Stage 3: Linguistic features
    ling = analyze_linguistic_features(text)
    entry.causal_word_count = ling['causal_word_count']
    entry.insight_word_count = ling['insight_word_count']
    entry.word_count = ling['word_count']

    entry.save()

    # Build OLAP fact row
    dt = entry.created_at
    top_topic = entities[0]['label'] if entities else 'uncategorized'

    EmotionalFact.objects.update_or_create(
        entry=entry,
        defaults={
            'dim_year': dt.year,
            'dim_month': dt.month,
            'dim_week_of_year': dt.isocalendar()[1],
            'dim_day_of_week': dt.weekday(),
            'dim_hour': dt.hour,
            'dim_topic': top_topic,
            'measure_valence': entry.valence,
            'measure_arousal': entry.arousal,
            'measure_cognitive_score': entry.cognitive_processing_score,
            'measure_word_count': entry.word_count,
        }
    )

    # Update linguistic profile
    update_linguistic_profile(user, entry)
