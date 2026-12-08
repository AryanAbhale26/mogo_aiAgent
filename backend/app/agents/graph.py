"""Wire the steps into a LangGraph flowchart (same shape as the notebook)."""

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import AgentNodes
from app.agents.state import AgentState


def build_graph(nodes: AgentNodes):
    """input guard -> topic guard -> search (company docs, then web) -> answer -> LLM judge -> output guard."""
    g = StateGraph(AgentState)

    for name in ("guard_input", "blocked_answer", "guard_topic", "off_topic_answer", "retrieve_kb", "grade_kb",
                 "search_web", "grade_web", "rewrite_query", "generate_from_kb", "generate_from_web",
                 "judge_answer", "guard_answer", "direct_answer", "answer_insufficient"):
        g.add_node(name, getattr(nodes, name))

    g.add_edge(START, "guard_input")
    g.add_conditional_edges("guard_input", nodes.after_guard,
                            {"guard_topic": "guard_topic", "blocked_answer": "blocked_answer"})
    g.add_conditional_edges("guard_topic", nodes.after_topic,
                            {"retrieve_kb": "retrieve_kb", "direct_answer": "direct_answer",
                             "blocked_answer": "blocked_answer", "off_topic_answer": "off_topic_answer"})
    g.add_edge("retrieve_kb", "grade_kb")
    g.add_conditional_edges("grade_kb", nodes.after_grade_kb,
                            {"generate_from_kb": "generate_from_kb", "search_web": "search_web"})
    g.add_edge("search_web", "grade_web")
    g.add_conditional_edges("grade_web", nodes.after_grade_web,
                            {"generate_from_web": "generate_from_web", "rewrite_query": "rewrite_query",
                             "answer_insufficient": "answer_insufficient"})
    g.add_edge("rewrite_query", "retrieve_kb")
    g.add_edge("generate_from_kb", "judge_answer")
    g.add_edge("generate_from_web", "judge_answer")
    g.add_conditional_edges("judge_answer", nodes.after_judge,
                            {"guard_answer": "guard_answer", "answer_insufficient": "answer_insufficient"})
    g.add_edge("direct_answer", "guard_answer")
    for final in ("guard_answer", "blocked_answer", "off_topic_answer", "answer_insufficient"):
        g.add_edge(final, END)

    return g.compile()
