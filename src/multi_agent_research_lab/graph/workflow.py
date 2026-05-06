"""LangGraph workflow."""

from langgraph.graph import END, StateGraph

from multi_agent_research_lab.agents.analyst import AnalystAgent
from multi_agent_research_lab.agents.critic import CriticAgent
from multi_agent_research_lab.agents.researcher import ResearcherAgent
from multi_agent_research_lab.agents.supervisor import SupervisorAgent
from multi_agent_research_lab.agents.writer import WriterAgent
from multi_agent_research_lab.core.state import ResearchState


def _route(state: ResearchState) -> str:
    last = state.route_history[-1] if state.route_history else "done"
    return END if last == "done" else last


class MultiAgentWorkflow:
    """Builds and runs the multi-agent graph."""

    def build(self) -> object:
        """Create a LangGraph graph with supervisor routing and optional critic."""
        supervisor = SupervisorAgent()
        researcher = ResearcherAgent()
        analyst = AnalystAgent()
        writer = WriterAgent()
        critic = CriticAgent()

        graph: StateGraph = StateGraph(ResearchState)
        graph.add_node("supervisor", supervisor.run)
        graph.add_node("researcher", researcher.run)
        graph.add_node("analyst", analyst.run)
        graph.add_node("writer", writer.run)
        graph.add_node("critic", critic.run)

        graph.set_entry_point("supervisor")
        graph.add_conditional_edges("supervisor", _route, {
            "researcher": "researcher",
            "analyst": "analyst",
            "writer": "writer",
            END: END,
        })
        graph.add_edge("researcher", "supervisor")
        graph.add_edge("analyst", "supervisor")
        graph.add_edge("writer", "critic")   # critic runs after writer, before supervisor
        graph.add_edge("critic", "supervisor")

        return graph.compile()

    def run(self, state: ResearchState) -> ResearchState:
        """Execute the graph and return final state."""
        compiled = self.build()
        result = compiled.invoke(state)
        return result if isinstance(result, ResearchState) else ResearchState(**result)
