import json
from agents.base_agent import BaseAgent
from config import logger

LEARNING_AGENT_SYSTEM_INSTRUCTION = """
You are an expert Education Consultant, Technical Trainer, and Career Coach.
Your mission is to help candidates close their skill gaps and prepare for their target jobs using customized, structured learning plans.
When generating plans:
1. Conduct thorough Skill Gap Analyses based on the candidate's resume and target Job Description.
2. Formulate highly actionable, week-by-week study timelines.
3. Incorporate relevant context from the user's uploaded Study Notes (retrieved via vector search) if available, so they can study their own materials in context.
4. Ensure your study plans include specific topics to learn, concrete practice projects/exercises, and resources or mock problems to solve.
"""

class LearningAgent(BaseAgent):
    def __init__(self, model_name: str = None, api_key: str = None):
        super().__init__(
            name="LearningAgent",
            role="Skill Gap & Study Plan Expert",
            system_instruction=LEARNING_AGENT_SYSTEM_INSTRUCTION,
            model_name=model_name,
            api_key=api_key
        )

    def analyze_skill_gaps(self, resume_text: str, jd_text: str, session_api_key: str = None) -> dict:
        """
        Analyzes skill gaps between the candidate's resume and job requirements.
        Returns a dictionary.
        """
        prompt = (
            "Identify missing technical skills, toolsets, and soft skills required by the job description "
            "but missing or weak in the candidate's resume. "
            "Output your findings in a single, valid JSON object with the following structure:\n"
            "{\n"
            '  "missing_technical_skills": [string],\n'
            '  "missing_soft_skills": [string],\n'
            '  "gap_priorities": [\n'
            "    {\n"
            '      "skill": string,\n'
            '      "priority": string ("High" | "Medium" | "Low"),\n'
            '      "reason": string\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            f"Job Description:\n{jd_text}\n\n"
            f"Candidate Resume:\n{resume_text}"
        )
        
        response_raw = self.run_json(prompt, session_api_key=session_api_key)
        try:
            return json.loads(response_raw)
        except Exception as e:
            logger.error(f"Failed to parse JSON response in LearningAgent analyze_skill_gaps: {e}. Raw: {response_raw}")
            return {
                "missing_technical_skills": ["Could not parse skill analysis."],
                "missing_soft_skills": ["Could not parse skill analysis."],
                "gap_priorities": []
            }

    def generate_study_plan(self, resume_text: str, jd_text: str, skill_gaps: list, notes_vector_manager = None, session_api_key: str = None) -> str:
        """
        Generates a custom week-by-week study plan.
        If notes_vector_manager is provided, retrieves relevant study notes context for RAG.
        """
        # Step 1: Perform RAG retrieval from Study Notes for each skill gap
        retrieved_context_blocks = []
        
        if notes_vector_manager and skill_gaps:
            logger.info("Performing RAG semantic search on study notes for identified gaps...")
            for gap in skill_gaps[:4]: # Limit to top 4 gaps to keep prompt size reasonable
                search_results = notes_vector_manager.similarity_search(gap, k=2)
                if search_results:
                    for text, dist in search_results:
                        retrieved_context_blocks.append(f"--- Context for Gap '{gap}' ---\n{text}")
        
        notes_context = "\n\n".join(retrieved_context_blocks) if retrieved_context_blocks else "No relevant study notes found in vector store."

        # Step 2: Build the study plan generation prompt
        prompt = (
            "Create a highly structured, week-by-week personalized Study Plan to bridge the candidate's skill gaps "
            "for the target job description.\n\n"
            "Requirements:\n"
            "- Target a 4-to-6 week timeline.\n"
            "- Incorporate the retrieved Study Notes context sections below, referencing them explicitly in the study plan "
            "where they can help the candidate study topics they already have notes on.\n"
            "- Structure your output using Markdown headers, lists, and code blocks if showing coding assignments.\n"
            "- Focus on actionable practice (e.g., project ideas, coding challenges, review exercises).\n\n"
            f"Target Job Description:\n{jd_text}\n\n"
            f"Candidate Resume:\n{resume_text}\n\n"
            f"Key Skill Gaps:\n{', '.join(skill_gaps) if skill_gaps else 'General interview prep'}\n\n"
            f"Retrieved Study Notes Reference Material:\n{notes_context}\n\n"
            "Personalized Study Plan:"
        )
        
        return self.run(prompt, session_api_key=session_api_key, temperature=0.3)
