from langgraph.graph import StateGraph, START, END
from .utils import State
from .utils import get_job_info, get_relevent_content,refine_latex_template, populate_latex_template, compile_latex, is_latex_correct
from langgraph.checkpoint.memory import InMemorySaver
    
agent = StateGraph(State)
agent.add_node("get_job_info", get_job_info)
agent.add_node("get_relevent_content", get_relevent_content)
agent.add_node("refine_latex_template", refine_latex_template)
agent.add_node("populate_latex_template", populate_latex_template)
agent.add_node("compile_latex", compile_latex)

agent.add_edge(START, "get_job_info")
agent.add_edge("get_job_info", "get_relevent_content")
agent.add_edge("get_relevent_content", "refine_latex_template")
agent.add_edge("refine_latex_template", "populate_latex_template")
agent.add_edge("populate_latex_template", "compile_latex")

agent.add_conditional_edges(
    "compile_latex",
    is_latex_correct,
    {
        "refine": "refine_latex_template",
        "done": END
    },
)

agent.add_edge("compile_latex", END)

app = agent.compile(checkpointer=InMemorySaver())