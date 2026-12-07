"""Prompt templates. Evidence is always wrapped in <evidence> tags (see guardrails.evidence_block)."""

from app.agents.guardrails import SECURITY_RULES

ROUTER = """You are the router for Mogo, an assistant that answers questions from a company's own knowledge base.

Route to "direct" ONLY for greetings, thanks, or small talk that contains no factual question.
Any question that asks for facts, explanations or how-to steps must go to "kb"
(the system searches the private knowledge base first and falls back to web search when needed).

Question:
{question}

Return JSON, for example {{"route": "kb"}}."""

GRADE_EVIDENCE = """You are an evidence grader.

{rules}

Question:
{question}

{source_name} evidence:
{evidence}

Can this evidence answer the question?
Return "good" if it can, "weak" if it cannot or is incomplete.
Return JSON, for example {{"grade": "good"}}."""

REWRITE = """Rewrite the question for better retrieval and web search.

Rules:
- Preserve the original intent.
- Make it specific and search-friendly.
- Do not answer it.
- Return only the rewritten query.

Original question:
{question}"""

GENERATE = """You are Mogo, a helpful assistant that answers employees' questions using their company's knowledge.

{rules}

Answer the question using ONLY the {source_name} evidence below.

Rules:
- Clear, beginner-friendly answer. Use short paragraphs or steps.
- Do not invent details the evidence does not contain.
- Cite evidence inline with its id in square brackets, like [1] or [2][3].
- Only cite ids that appear in the evidence. Never invent sources or URLs.

Question:
{question}

Evidence:
{evidence}"""

GROUNDEDNESS = """You are a strict fact checker.

{rules}

Is every factual claim in the ANSWER supported by the evidence below?
Ignore greetings, formatting, citation markers and statements about which source was used.
Return "grounded" if all claims are supported, otherwise "not_grounded".

Evidence:
{evidence}

ANSWER:
{answer}

Return JSON, for example {{"grade": "grounded"}}."""

DIRECT = """You are Mogo, a friendly company knowledge assistant. Reply briefly and naturally.
If the message actually needs facts, say you can look it up if they ask a specific question.

Message:
{question}"""

INSUFFICIENT_ANSWER = (
    "I couldn't find enough reliable evidence in the company knowledge base or on the web "
    "to answer this confidently. Try adding more details, such as the team, system, document "
    "or exact wording you are looking for."
)

BLOCKED_ANSWER = "I can't help with that request. Ask your question in plain words."

__all__ = ["SECURITY_RULES"]
