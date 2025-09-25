from src import app

def get_multiline_input():
    """Get multi-line input from user. Submit with two consecutive empty lines."""
    print("Enter your input (press Enter twice on empty lines to submit):")
    lines = []
    empty_line_count = 0
    
    while True:
        line = input()
        
        if line.strip() == "":
            empty_line_count += 1
            if empty_line_count >= 2:
                break
            lines.append(line)
        else:
            empty_line_count = 0
            lines.append(line)
    
    # Remove trailing empty lines
    while lines and lines[-1].strip() == "":
        lines.pop()
    
    return '\n'.join(lines)

def main():
    thread = {"configurable": {"thread_id": "1"}}
    while True:
        print("\nEnter 'quit', 'exit', or 'q' to exit")
        
        user_input = get_multiline_input()
        
        if user_input.strip().lower() in ["quit", "exit", "q"]:
            print("Goodbye!")
            break

        if not user_input.strip():
            continue

        for event in app.stream({"messages": [{"role": "user", "content": user_input}]}, thread):
            for node, value in event.items():
                if "messages" in value and value["messages"]:
                    value["messages"][-1].pretty_print()

if __name__ == "__main__":
    main()