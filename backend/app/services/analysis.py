"""
Post-interview analysis. Heuristic, not ML-based -- see README "Known limitations"
for why (and what the natural upgrade path is).
"""
import re
from collections import defaultdict
from typing import List

from app.models import Question


def _keyword_overlap(answer: str, source_text: str) -> float:
    if not source_text:
        return 0.0
    answer_words = set(re.findall(r"[a-z]{4,}", answer.lower()))
    source_words = set(re.findall(r"[a-z]{4,}", source_text.lower()))
    if not answer_words or not source_words:
        return 0.0
    return round(len(answer_words & source_words) / len(answer_words), 2)


def build_summary(questions: List[Question]) -> dict:
    topic_coverage = defaultdict(lambda: {"asked": 0, "answered": 0})
    depth_scores = []
    grounding_scores = []

    for q in questions:
        topic = q.topic or "general"
        topic_coverage[topic]["asked"] += 1
        if q.answer:
            topic_coverage[topic]["answered"] += 1
            word_count = len(q.answer.answer_text.split())
            depth_scores.append(min(word_count / 60, 1.0))  # normalize, cap at 1.0
            grounding_scores.append(
                _keyword_overlap(q.answer.answer_text, q.source_chunk_preview or "")
            )

    avg_depth = round(sum(depth_scores) / len(depth_scores), 2) if depth_scores else 0.0
    avg_grounding = round(sum(grounding_scores) / len(grounding_scores), 2) if grounding_scores else 0.0

    insights = {
        "questions_answered": sum(1 for q in questions if q.answer),
        "total_questions": len(questions),
        "avg_answer_depth_score": avg_depth,
        "avg_context_grounding_score": avg_grounding,
        "note": (
            "avg_answer_depth_score is a length-normalized heuristic (0-1), not a "
            "correctness score. avg_context_grounding_score estimates keyword overlap "
            "between the candidate's answer and the retrieved knowledge-base context "
            "the question was generated from."
        ),
    }
    return {"topic_coverage": dict(topic_coverage), "insights": insights}
