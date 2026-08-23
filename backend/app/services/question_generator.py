"""
Orchestrates: resume + role -> retrieval query -> RAG retrieval -> question generation.

This is the "Context Construction" + "Knowledge Retrieval" + "Question Generation"
stages from the assignment brief (sections in the PDF: 3 and 6/7.1-7.4), wired together.
"""
import random
import re
from typing import List, Dict, Optional

from app.config import settings
from app.services import rag, llm_client

DIFFICULTY_LADDER = ["easy", "medium", "medium", "hard", "hard"]


def build_retrieval_queries(role: str, skills: List[str], n: int) -> List[str]:
    """
    One query per planned question, each nudged toward a different skill (if the
    candidate listed several) so the retrieved chunks -- and therefore questions --
    cover different topics instead of clustering on one concept.
    """
    if not skills:
        return [f"core concepts for a {role} interview"] * n

    queries = []
    for i in range(n):
        skill = skills[i % len(skills)]
        queries.append(f"{skill} concepts relevant to a {role} role")
    return queries


def _fallback_question_from_chunk(chunk_text: str, role: str, topic: str, difficulty: str) -> str:
    """
    Deterministic, no-LLM question synthesis: pull the most informative sentence out
    of the retrieved chunk and frame it as an open question. Used when no OpenAI
    API key is configured, so the pipeline still produces grounded (not generic)
    questions.
    """
    sentences = re.split(r"(?<=[.!?])\s+", chunk_text.strip())
    sentences = [s for s in sentences if len(s.split()) > 6]
    seed = random.choice(sentences) if sentences else chunk_text[:200]
    seed = seed.strip().rstrip(".")

    if difficulty == "easy":
        return f"In the context of {topic}, can you explain: {seed}?"
    if difficulty == "hard":
        return (
            f"Given that {seed.lower()}, how would you apply this to a real "
            f"{role} project, and what trade-offs would you consider?"
        )
    return f"Regarding {topic} -- {seed}. Can you walk through this in your own words with an example?"


def generate_questions_for_session(
    role: str, skills: List[str], num_questions: Optional[int] = None
) -> List[Dict]:
    """
    Returns a list of dicts: {text, topic, difficulty, source_chunk_ids, source_chunk_preview}
    ready to be persisted as Question rows.
    """
    num_questions = num_questions or settings.questions_per_session
    queries = build_retrieval_queries(role, skills, num_questions)

    questions = []
    for i, query in enumerate(queries):
        difficulty = DIFFICULTY_LADDER[i % len(DIFFICULTY_LADDER)]
        topic = skills[i % len(skills)] if skills else role
        chunks = rag.retrieve(role, query, top_k=settings.retrieval_top_k)

        if not chunks:
            # Knowledge base wasn't ingested for this role -- degrade gracefully
            # instead of crashing the interview flow.
            questions.append(
                {
                    "text": f"Tell me about your experience with {topic} in the context of a {role} role.",
                    "topic": topic,
                    "difficulty": difficulty,
                    "source_chunk_ids": [],
                    "source_chunk_preview": None,
                }
            )
            continue

        combined_context = "\n\n---\n\n".join(c["text"] for c in chunks[:3])
        llm_result = llm_client.complete_json(
            system_prompt=(
                "You are an expert technical interviewer. Generate exactly ONE interview "
                "question grounded strictly in the provided context. The question must be "
                "specific and non-generic -- it should be unanswerable without understanding "
                "the given context. Respond with ONLY a JSON object: "
                '{"question": "...", "topic": "..."}. No markdown, no extra text.'
            ),
            user_prompt=(
                f"Role: {role}\n"
                f"Candidate's relevant skill focus: {topic}\n"
                f"Difficulty target: {difficulty}\n\n"
                f"Context:\n{combined_context}\n\n"
                "Generate one grounded, non-generic interview question."
            ),
        )

        if llm_result and "question" in llm_result:
            text = llm_result["question"]
            topic = llm_result.get("topic", topic)
        else:
            text = _fallback_question_from_chunk(chunks[0]["text"], role, topic, difficulty)

        questions.append(
            {
                "text": text,
                "topic": topic,
                "difficulty": difficulty,
                "source_chunk_ids": [c["id"] for c in chunks],
                "source_chunk_preview": chunks[0]["text"][:280],
            }
        )

    return questions