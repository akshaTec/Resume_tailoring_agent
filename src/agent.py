from langgraph.graph import StateGraph, START, END
from utils.state import State
from utils.nodes import get_job_info, get_relevent_content, populate_latex_template, compile_latex
from langgraph.checkpoint.memory import InMemorySaver

agent = StateGraph(State)
agent.add_node("get_job_info", get_job_info)
agent.add_node("get_relevent_content", get_relevent_content)

agent.add_edge(START, "get_job_info")
agent.add_edge("get_job_info", "get_relevent_content")
agent.add_edge("get_relevent_content", END)

app = agent.compile(checkpointer=InMemorySaver())