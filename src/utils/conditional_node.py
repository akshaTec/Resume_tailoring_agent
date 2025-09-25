from .state import State

def is_latex_correct(state: State) -> State:
    if state.get("is_latex_correct", False):
        return "refine"
    
    return "done"
    