from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage
import os
from dotenv import load_dotenv
from .state import State
from .helper import clean_json_response, generate_projects_tex, generate_skills_tex, compile_latex_to_pdf
from .user_all_projects import USER_ALL_PROJECTS

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.0,
    api_key=os.getenv("GEMINI_API_KEY")
)

def get_job_info(state: State) -> State:
    
    system_prompt= """ 
    Extract the top 5-7 most important technical skills, soft skills, 
    and key responsibilities from this job description. 
    Return the result as a JSON object
    """
    
    response = llm.invoke([
        ("system", system_prompt),
        ("user", state["messages"][-1].content)
    ])
    
    
    return {
        "messages": [response],
        "parsed_requirements": response.content,
        "is_latex_correct": False,
        }
    
    
def get_relevent_content(state: State)-> State:
    
    prompt_template = """
        You are an expert career coach and resume writer. Your task is to analyze my full profile against a specific job's requirements, select the most impactful information, rewrite it to be perfectly tailored, and structure it into a specific JSON format.

        {requirements}
        My Full Profile:

        JSON

        {profile}
        Your Task & Instructions:

        Analyze and Select: Carefully review the job requirements and my profile. Select the top 2 most relevant projects and a total of the top 10 most relevant skills that best align with the role.
        Rewrite and Tailor: For the 2 selected projects, actively rewrite the Description bullet points. Your goal is to emphasize the aspects of the project that are most relevant to the job requirements. Use strong action verbs and incorporate keywords and technologies from the job description where appropriate to make the project's impact clear and compelling. Do not just copy the original description.
        Structure the Output: Format your entire response as a single, clean JSON object. Do not include any explanatory text before or after the JSON. The JSON object must conform to the following structure:
        Two top-level keys for the projects, named "Project1" and "Project2".
        Inside each project object, include these keys:
        "title": The project's title as a string.
        "Tech Stack": A list of technologies used in the project.
        "Description": A list of strings, where each string is a newly rewritten and tailored achievement or bullet point.
        Four top-level keys for categorized skills: "Languages", "Technologies", "Cloud", and "ML".
        Distribute the 10 selected skills into these appropriate categories. If no skills fit a category, return an empty list [] for it.
        
        JSON Output Example:
        {{
        "Project1": {{
            "title": "AI-Powered Customer Support Chatbot",
            "Tech Stack": ["Python", "LangChain", "FastAPI", "Docker", "Google Cloud Run"],
            "Description": [
            "Developed and deployed a chatbot using a RAG (Retrieval-Augmented Generation) pipeline with LangChain.",
            "Reduced customer query resolution time by 40%.",
            "Built with Python, FastAPI, and deployed on Google Cloud Run using Docker."
            ]
        }},
        "Project2": {{
            "title": "Real-time Sales Dashboard",
            "Tech Stack": ["React", "Node.js", "SQL"],
            "Description": [
            "Engineered a dynamic front-end dashboard using React to visualize sales data from a SQL database.",
            "Created a Node.js backend with REST APIs to serve the data.",
            "Improved data visibility for the sales team, leading to a 15% increase in quarterly sales."
            ]
        }},
        "Languages": ["Python", "SQL"],
        "Technologies": ["LangChain", "FastAPI", "React", "Node.js", "Docker"],
        "Cloud": ["Google Cloud Platform"],
        "ML": []
        }}
    """
        
    prompt = ChatPromptTemplate.from_template(prompt_template)
    selection_chain = prompt | llm

    response = selection_chain.invoke({
        "requirements": state["parsed_requirements"],
        "profile": USER_ALL_PROJECTS
    })
    
    json_dict= clean_json_response(response.content)
    
    return {
        **state,
        "messages": [response],
        "tailored_content": json_dict,
    }

def refine_latex_template(state: State) -> State:
    tailored_content = state["tailored_content"]
        
    if not tailored_content:
        raise ValueError("No tailored content found in state")

    # Generate projects.tex content
    projects_tex = generate_projects_tex(tailored_content)

    # Generate skills.tex content  
    skills_tex = generate_skills_tex(tailored_content)

    prompt_template = ''' 
    **Role:** You are an expert LaTeX debugger. Your goal is to methodically analyze and fix faulty LaTeX code based on a compiler error log.

    **Context:** I have two LaTeX code snippets, `projects_tex` and `skills_tex`, that failed to compile. I am providing you with the snippets and the exact `compilation_error` message that was produced.

    **Your Instructions:**
    1.  **Analyze the Error:** Read the `compilation_error` first. This is your most important clue. Identify the type of error (e.g., "Undefined control sequence," "Missing $ inserted," "Illegal parameter number").
    2.  **Locate the Fault:** Use the error message, including any line numbers or context provided, to locate the exact source of the problem within the `projects_tex` or `skills_tex` strings.
    3.  **Apply the Correction:** Fix the specific issue identified. While unescaped special characters (`&`, `%`, `_`, etc.) are common, the error might be anything.
    4.  **Format the Output:** Return a single, valid JSON object containing the corrected strings.

    **Inputs:**

    * **`projects_tex`:**
        {projects_tex}

    * **`skills_tex`:**
        {skills_tex}

    * **`compilation_error`:**
        {compilation_error}
    
    **Example of Expected Output Structure:**
    ```json
    {{
    "projects_tex": "Your corrected LaTeX code for the projects section goes here...",
    "skills_tex": "Your corrected LaTeX code for the skills section goes here..."
    }}
    '''
    prompt = ChatPromptTemplate.from_template(prompt_template)
    refine_chain = prompt | llm
    response = refine_chain.invoke({
        "projects_tex": projects_tex,
        "skills_tex": skills_tex,
        "compilation_error": state.get("compilation_error", "No errors")
    })
    response_json = clean_json_response(response.content)
    
    return {
        **state,
        "messages": [response],
        "new_latex_content": response_json
    }
    
    

def populate_latex_template(state: State) -> State:
    """
    Node 3: Populates the LaTeX template with the generated tailored content.
    
    Takes the tailored_content JSON and inserts it into the LaTeX template files,
    specifically updating the projects.tex and skills.tex files in the resume_latex folder.
    
    Args:
        state: Current state containing tailored_content
        
    Returns:
        Updated state with new_latex_content containing the populated LaTeX files
    """
    projects_tex= state.get("new_latex_content", {}).get("projects_tex", "")
    skills_tex = state.get("new_latex_content", {}).get("skills_tex", "")
    # Write the generated content to the actual LaTeX files
    # Get the path to the resume_latex folder
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Go up two levels from utils
    resume_latex_dir = os.path.join(current_dir, "resume_latex", "src")
    
    # Write projects.tex file
    projects_file_path = os.path.join(resume_latex_dir, "projects.tex")
    with open(projects_file_path, 'w', encoding='utf-8') as f:
        f.write(projects_tex)
    
    # Write skills.tex file
    skills_file_path = os.path.join(resume_latex_dir, "skills.tex")
    with open(skills_file_path, 'w', encoding='utf-8') as f:
        f.write(skills_tex)
    
    
    return {
        **state,
        "messages": [AIMessage(content="LaTeX template populated with new content")],
    }

def compile_latex(state: State) -> State:
    """
    Node 4: Compiles the LaTeX resume template to PDF.
    
    Takes the updated LaTeX files and compiles them into a PDF resume.
    
    Args:
        state: Current state containing the updated LaTeX content
        
    Returns:
        Updated state with compilation status and PDF path
    """
    
    # Get the path to the resume_latex folder
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Go up two levels from utils
    resume_latex_dir = os.path.join(current_dir, "resume_latex")
    root_dir = os.path.dirname(current_dir)
    try:
        # Compile the LaTeX to PDF
        compilation_successful = compile_latex_to_pdf(
            latex_dir_path=resume_latex_dir,
            main_tex_file="resume.tex",
            output_dir= root_dir
        )
        
        if compilation_successful:
            pdf_path = os.path.join(resume_latex_dir, "resume.pdf")
            return {
                **state,
                "pdf_path": os.path.join(resume_latex_dir, "resume.pdf"),
                "messages": [AIMessage(content="PDF created successfully")],
                "is_latex_correct": True,
                "compilation_error": None,
            }
        else:
            raise Exception("LaTeX compilation failed")
            
    except Exception as e:
        return {
            **state,
            "messages": [AIMessage(content=f"LaTeX compilation error: {str(e)}")],
            "is_latex_correct": False,
            "compilation_error": str(e)
        }

