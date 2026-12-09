from langgraph.graph import END, START, StateGraph

from app.agents.nodes import analyst_node, classifier_node, researcher_node, screener_node
from app.agents.state import AgentState


def route_after_classifier(state: AgentState) -> str:
    return "screener" if state.get("is_valid_resume") else END


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("classifier", classifier_node)
    g.add_node("screener", screener_node)
    g.add_node("researcher", researcher_node)
    g.add_node("analyst", analyst_node)
    g.add_edge(START, "classifier")
    g.add_conditional_edges("classifier", route_after_classifier, {"screener": "screener", END: END})
    g.add_edge("screener", "researcher")
    g.add_edge("researcher", "analyst")
    g.add_edge("analyst", END)
    return g.compile()


screening_graph = build_graph()


def run_screening(file_name: str, resume_text: str, job: dict) -> AgentState:
    """Run the full multi-agent pipeline for one resume against one job."""
    return screening_graph.invoke({
        "file_name": file_name, "resume_text": resume_text, "job": job,
        "modes": {}, "errors": [],
    })
