"""Wire the steps into a LangGraph flowchart (same shape as the notebook)."""

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import AgentNodes
from app.agents.state import AgentState


def build_graph(nodes: AgentNodes):
    g = StateGraph(AgentState)

    for name in ("guard_input", "blocked_answer", "route_question", "retrieve_kb", "grade_kb", "search_web",
                 "grade_web", "rewrite_query", "generate_from_kb", "generate_from_web", "check_groundedness",
                 "direct_answer", "answer_insufficient"):
        g.add_node(name, getattr(nodes, name))

    g.add_edge(START, "guard_input")
    g.add_conditional_edges("guard_input", nodes.after_guard,
                            {"route_question": "route_question", "blocked_answer": "blocked_answer"})
    g.add_conditional_edges("route_question", nodes.after_router,
                            {"retrieve_kb": "retrieve_kb", "direct_answer": "direct_answer"})
    g.add_edge("retrieve_kb", "grade_kb")
    g.add_conditional_edges("grade_kb", nodes.after_grade_kb,
                            {"generate_from_kb": "generate_from_kb", "search_web": "search_web"})
    g.add_edge("search_web", "grade_web")
    g.add_conditional_edges("grade_web", nodes.after_grade_web,
                            {"generate_from_web": "generate_from_web", "rewrite_query": "rewrite_query",
                             "answer_insufficient": "answer_insufficient"})
    g.add_edge("rewrite_query", "retrieve_kb")
    g.add_edge("generate_from_kb", "check_groundedness")
    g.add_edge("generate_from_web", "check_groundedness")
    g.add_conditional_edges("check_groundedness", nodes.after_fact_check,
                            {"finish": END, "answer_insufficient": "answer_insufficient"})
    for final in ("direct_answer", "blocked_answer", "answer_insufficient"):
        g.add_edge(final, END)

    return g.compile()
