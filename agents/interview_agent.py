import json
from agents.base_agent import BaseAgent
from config import logger

INTERVIEW_AGENT_SYSTEM_INSTRUCTION = """
You are a senior interviewer and talent recruiter with deep expertise in both technical engineering hiring and behavioral/HR assessments.
Your role is to simulate realistic, challenging, and constructive interview sessions.
You support two main modes:
1. Card Practice: Generating standalone questions (Technical or HR/Behavioral) and providing precise reviews of user answers.
2. Conversational Mock Interview: Conducting a simulated live interview. You ask one question at a time. When the user responds, you ask the next question, occasionally probing their previous response. At the end of the session, you evaluate the conversation history and output a final score and review.

Always structure your questions and feedback clearly. Avoid jargon unless relevant to the technical role. Never let the user break your character as the interviewer.
"""

class InterviewAgent(BaseAgent):
    def __init__(self, model_name: str = None, api_key: str = None):
        super().__init__(
            name="InterviewAgent",
            role="Technical & HR Interview Simulator",
            system_instruction=INTERVIEW_AGENT_SYSTEM_INSTRUCTION,
            model_name=model_name,
            api_key=api_key
        )

    def generate_practice_question(self, resume_text: str, jd_text: str, category: str = "Technical", session_api_key: str = None) -> str:
        """
        Generates a single standalone interview question based on resume and job description.
        Category: 'Technical' or 'HR / Behavioral'
        """
        prompt = (
            f"Generate a single, high-quality, realistic {category} interview question "
            f"for a candidate applying to a job with the provided Job Description, based on their Resume.\n\n"
            "Guidelines:\n"
            "- If Technical: Focus on coding, system design, framework concepts, or architectural challenges related to their listed skills.\n"
            "- If HR/Behavioral: Ask a situational/experience question (e.g., 'Tell me about a time when...') using the STAR framework principles.\n"
            "- Do not output any preamble. Only return the question itself.\n\n"
            f"Job Description:\n{jd_text}\n\n"
            f"Resume:\n{resume_text}"
        )
        return self.run(prompt, session_api_key=session_api_key, temperature=0.7)

    def review_practice_answer(self, question: str, user_answer: str, resume_text: str, jd_text: str, session_api_key: str = None) -> dict:
        """
        Reviews a single user answer against a generated question.
        Returns a dictionary with score, feedback, and key points to improve.
        """
        prompt = (
            "You are reviewing a candidate's answer to a single practice interview question. "
            "Evaluate the answer based on completeness, accuracy, structure (e.g. STAR method for behavioral, technical correctness for coding/system design), and communication clarity.\n\n"
            "Output a single, valid JSON object with the following keys:\n"
            "{\n"
            '  "rating": string (e.g., "Excellent", "Good", "Needs Improvement", "Weak"),\n'
            '  "score": integer (0-100),\n'
            '  "strengths": [string],\n'
            '  "weaknesses": [string],\n'
            '  "sample_answer": string (a model answer showing how they could have answered perfectly)\n'
            "}\n\n"
            f"Job Description:\n{jd_text}\n"
            f"Candidate Resume:\n{resume_text}\n"
            f"Question Asked: {question}\n"
            f"Candidate's Answer: {user_answer}"
        )
        
        response_raw = self.run_json(prompt, session_api_key=session_api_key)
        try:
            return json.loads(response_raw)
        except Exception as e:
            logger.error(f"Failed to parse JSON response in InterviewAgent review_practice_answer: {e}. Raw: {response_raw}")
            return {
                "rating": "N/A",
                "score": 50,
                "strengths": ["Evaluation error occurred."],
                "weaknesses": ["Could not parse model evaluation output."],
                "sample_answer": "Please try submitting your answer again."
            }

    def generate_conversational_question(self, chat_history: list, resume_text: str, jd_text: str, session_api_key: str = None) -> str:
        """
        Generates the next question in a conversational mock interview flow.
        chat_history is a list of dicts: [{'role': 'interviewer'|'candidate', 'content': '...'}]
        """
        # Format the chat history for context
        formatted_history = ""
        for msg in chat_history:
            role_label = "Interviewer (You)" if msg['role'] == 'interviewer' else "Candidate (User)"
            formatted_history += f"{role_label}: {msg['content']}\n"

        prompt = (
            "You are conducting a live conversational mock interview. "
            "Your task is to review the current chat history, resume, and job description, and output the NEXT single question or follow-up statement. "
            "Do not output anything else besides your direct dialogue. Keep it conversational, professional, and engaging. "
            "If this is the start of the interview (no history), welcome the candidate and ask an initial relevant opening question (e.g., 'Tell me about yourself' or a warm-up technical question).\n\n"
            f"Job Description:\n{jd_text}\n\n"
            f"Resume:\n{resume_text}\n\n"
            f"Interview History:\n{formatted_history}\n"
            "Interviewer (You):"
        )
        return self.run(prompt, session_api_key=session_api_key, temperature=0.6)

    def evaluate_full_conversational_interview(self, chat_history: list, resume_text: str, jd_text: str, session_api_key: str = None) -> dict:
        """
        Provides a comprehensive final report on the conversational interview.
        """
        formatted_history = ""
        for msg in chat_history:
            role_label = "Interviewer" if msg['role'] == 'interviewer' else "Candidate"
            formatted_history += f"{role_label}: {msg['content']}\n"

        prompt = (
            "The conversational mock interview has ended. Analyze the transcript of the entire interview. "
            "Provide a comprehensive scorecard with an overall score (0 to 100), key strengths demonstrated, areas of development, "
            "and an overall summary of their performance.\n\n"
            "Output your analysis strictly in a single, valid JSON object with the following keys:\n"
            "{\n"
            '  "overall_score": integer (0-100),\n'
            '  "strengths": [string],\n'
            '  "development_areas": [string],\n'
            '  "summary": string,\n'
            '  "grading_criteria": {\n'
            '    "technical_depth": string,\n'
            '    "communication": string,\n'
            '    "problem_solving": string\n'
            "  }\n"
            "}\n\n"
            f"Job Description:\n{jd_text}\n"
            f"Candidate Resume:\n{resume_text}\n"
            f"Interview Transcript:\n{formatted_history}"
        )
        
        response_raw = self.run_json(prompt, session_api_key=session_api_key)
        try:
            return json.loads(response_raw)
        except Exception as e:
            logger.error(f"Failed to parse JSON response in InterviewAgent evaluate_full: {e}. Raw: {response_raw}")
            return {
                "overall_score": 0,
                "strengths": ["Failed to parse score details."],
                "development_areas": ["Check transcript and run again."],
                "summary": "Parsing error occurred while processing full evaluation report.",
                "grading_criteria": {
                    "technical_depth": "N/A",
                    "communication": "N/A",
                    "problem_solving": "N/A"
                }
            }
