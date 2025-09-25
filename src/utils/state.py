from typing import Annotated, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]
    parsed_requirements: str
    tailored_content: Optional[dict]
    new_latex_content: Optional[dict]
    pdf_path: Optional[str]