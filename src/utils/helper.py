import json
import re
import subprocess
import os
import sys
import shutil
from pathlib import Path

def clean_json_response(content: str) -> dict:
    """
    Clean and parse JSON response from LLM output.
    Handles markdown code blocks and other formatting issues.
    
    Args:
        content (str): Raw content from LLM response
        
    Returns:
        dict: Parsed JSON object
        
    Raises:
        json.JSONDecodeError: If content cannot be parsed as JSON
    """

    # Strip whitespace
    cleaned = content.strip()
    
    # Remove markdown code block markers
    cleaned = re.sub(r'^```json\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'\s*```$', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'^```\s*', '', cleaned, flags=re.MULTILINE)
    
    # Remove any leading/trailing whitespace again
    cleaned = cleaned.strip()
    
    # Try to extract JSON if it's embedded in other text
    json_pattern = r'\{.*\}'
    json_match = re.search(json_pattern, cleaned, re.DOTALL)
    if json_match:
        cleaned = json_match.group(0)
    
    # Parse the JSON
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {e}")
        print(f"Cleaned content: {cleaned}")
        return {}


def generate_projects_tex(content: dict) -> str:
    """
    Generate the projects.tex content from the tailored JSON data.
    
    Args:
        content: Dictionary containing Project1 and Project2 data
        
    Returns:
        String containing the formatted LaTeX projects section
    """
    
    # Extract project data
    project1 = content.get("Project1", {})
    project2 = content.get("Project2", {})
    
    # Format tech stacks
    tech_stack1_str = ", ".join(project1.get("Tech Stack", []))
    tech_stack2_str = ", ".join(project2.get("Tech Stack", []))
    
    # Format descriptions as LaTeX resume items
    descriptions1 = []
    for desc in project1.get("Description", []):
        descriptions1.append(f"        \\resumeItem{{{desc}}}")
    descriptions1_str = "\n".join(descriptions1)
    
    descriptions2 = []
    for desc in project2.get("Description", []):
        descriptions2.append(f"        \\resumeItem{{{desc}}}")
    descriptions2_str = "\n".join(descriptions2)
    
    # Build the template using f-strings to avoid % formatting issues
    projects_tex = f"""%-----------PROJECTS-----------%
    \\section{{Projects}}
    \\resumeSubHeadingListStart

        \\resumeProjectHeading
        {{\\textbf{{{project1.get("title", "Project Title")}}} $|$ \\emph{{{tech_stack1_str}}}\\\\}}{{}}
        \\resumeItemListStart
        {descriptions1_str}
        \\resumeItemListEnd

        \\resumeProjectHeading
        {{\\textbf{{{project2.get("title", "Project Title")}}} $|$ \\emph{{{tech_stack2_str}}}\\\\}}{{}}
        \\resumeItemListStart
    {descriptions2_str}
        \\resumeItemListEnd

    \\resumeSubHeadingListEnd"""
    return projects_tex


def generate_skills_tex(content: dict) -> str:
    """
    Generate the skills.tex content from the tailored JSON data.
    
    Args:
        content: Dictionary containing Languages, Technologies, Cloud, and ML skills
        
    Returns:
        String containing the formatted LaTeX skills section
    """
    
    # Extract and format skills
    languages = ", ".join(content.get("Languages", []))
    technologies = ", ".join(content.get("Technologies", []))
    cloud = ", ".join(content.get("Cloud", []))
    ml = ", ".join(content.get("ML", []))
    
    # Handle empty categories gracefully
    languages = languages if languages else "N/A"
    technologies = technologies if technologies else "N/A"
    cloud = cloud if cloud else "N/A"
    ml = ml if ml else "N/A"
    
    # Build the template using f-strings to avoid % formatting issues
    skills_tex = f"""%-----------PROGRAMMING SKILLS-----------%
    \\section{{Technical Skills}}
    \\begin{{itemize}}[leftmargin=0.15in, label={{}}]
    \\small{{\\item{{
        \\textbf{{Languages}}{{: {languages} }} \\\\
        \\textbf{{Technologies}}{{: {technologies} }} \\\\
            \\textbf{{Cloud \\& MLOps:}}{{ {cloud}}}\\\\
        \\textbf{{ML}}{{: {ml}}}
    }}}}
    \\end{{itemize}}"""

    return skills_tex


def compile_latex_to_pdf(latex_dir_path: str, main_tex_file: str = "resume.tex", output_dir: str = None):
    """
    Compile a LaTeX file to PDF using pdflatex.
    
    Args:
        latex_dir_path (str): Path to the directory containing the LaTeX files
        main_tex_file (str): Name of the main .tex file to compile (default: "resume.tex")
        output_dir (str): Directory to save the PDF (default: same as latex_dir_path)
    
    Returns:
        bool: True if compilation successful, False otherwise
    """
    
    # Convert to Path object for easier handling
    latex_dir = Path(latex_dir_path)
    
    if not latex_dir.exists():
        print(f"Error: Directory {latex_dir_path} does not exist")
        return False
    
    main_tex_path = latex_dir / main_tex_file
    
    if not main_tex_path.exists():
        print(f"Error: File {main_tex_path} does not exist")
        return False
    
    # Set output directory (default to same as latex directory)
    if output_dir is None:
        output_dir = latex_dir
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Compiling {main_tex_path} to PDF...")
    
    try:
        # Change to the LaTeX directory to handle relative imports properly
        original_cwd = os.getcwd()
        os.chdir(latex_dir)
        
        # Run tectonic command (modern LaTeX engine)
        # --outdir: specify output directory
        cmd = [
            "tectonic",
            "--outdir", str(output_dir),
            main_tex_file
        ]
        
        # Run the command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60  # 60 second timeout (increased for package downloads)
        )
        
        # Change back to original directory
        os.chdir(original_cwd)
        
        if result.returncode == 0:
            pdf_name = main_tex_file.replace('.tex', '.pdf')
            pdf_path = output_dir / pdf_name
            print(f"✅ Successfully compiled to: {pdf_path}")
            return True
        else:
            print("❌ LaTeX compilation failed!")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        os.chdir(original_cwd)  # Make sure to change back
        print("❌ LaTeX compilation timed out (>60 seconds)")
        return False
    except FileNotFoundError:
        os.chdir(original_cwd)  # Make sure to change back
        print("❌ tectonic command not found. Please install Tectonic LaTeX engine")
        print("   Install with: curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh")
        return False
    except Exception as e:
        os.chdir(original_cwd)  # Make sure to change back
        print(f"❌ An error occurred: {e}")
        return False