"""
AI Interview Agent — Core Agentic AI Module
============================================
This is the brain of the application. It implements Agentic AI behavior:

★ AGENTIC AI FEATURES:
─────────────────────────────────────────────────────────────────────────────
1. MEMORY          : Maintains full conversation history across questions
2. DECISION MAKING : Decides next question type based on interview flow
3. DYNAMIC DIFFICULTY: Adjusts question difficulty based on answer quality
4. AUTONOMOUS FLOW : Manages interview progression without human intervention
5. EVALUATION      : Autonomously evaluates answers and provides feedback
6. REPORT GENERATION: Synthesizes all data into a comprehensive report
─────────────────────────────────────────────────────────────────────────────

Uses Google Gemini API for AI capabilities.
"""

import os
import json
import re
import random
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini API — lazy import to avoid Python 3.14 protobuf issues
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
_genai = None

def _get_genai():
    """Lazily import google.generativeai to catch import errors gracefully."""
    global _genai
    if _genai is not None:
        return _genai
    try:
        import google.generativeai as genai
        if GEMINI_API_KEY and GEMINI_API_KEY != 'your_gemini_api_key_here':
            genai.configure(api_key=GEMINI_API_KEY)
        _genai = genai
        return _genai
    except Exception:
        return None


class InterviewAgent:
    """
    The core Agentic AI class.
    
    This agent autonomously:
    - Decides what type of question to ask next
    - Generates contextually relevant questions
    - Evaluates answers with detailed feedback
    - Adapts difficulty based on performance
    - Generates comprehensive final reports
    """

    # Interview question distribution plan (agentic flow)
    QUESTION_PLAN = [
        'hr',          # Q1  - Warm up with HR
        'hr',          # Q2  - More HR
        'technical',   # Q3  - Start technical
        'technical',   # Q4  - Technical
        'aptitude',    # Q5  - Aptitude/behavioral
        'technical',   # Q6  - Technical (harder)
        'hr',          # Q7  - HR (communication check)
        'technical',   # Q8  - Technical (advanced)
        'aptitude',    # Q9  - Behavioral
        'hr',          # Q10 - Closing HR
    ]

    def __init__(self, job_role: str, skills: str, experience: str, difficulty: str = 'medium'):
        self.job_role   = job_role
        self.skills     = skills
        self.experience = experience
        self.difficulty = difficulty

        # Initialize Gemini model (lazy, handles Python 3.14 protobuf issues)
        try:
            genai = _get_genai()
            if genai and GEMINI_API_KEY and GEMINI_API_KEY != 'your_gemini_api_key_here':
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                self.api_available = True
            else:
                self.model = None
                self.api_available = False
        except Exception:
            self.model = None
            self.api_available = False

    # ──────────────────────────────────────────────────────────────────────────
    # AGENTIC METHOD 1: Generate Next Question
    # ──────────────────────────────────────────────────────────────────────────
    def generate_next_question(self, memory: list, question_num: int,
                               total_questions: int = 10) -> dict:
        """
        ★ AGENTIC DECISION MAKING ★
        
        Analyzes conversation memory and autonomously decides:
        1. What TYPE of question to ask (hr/technical/aptitude)
        2. What TOPIC to cover based on gaps in previous answers
        3. What DIFFICULTY level to use
        4. The actual QUESTION TEXT
        
        Args:
            memory: List of previous Q&A pairs (agent's memory)
            question_num: Current question number (1-10)
            total_questions: Total questions in interview
            
        Returns:
            dict with 'question', 'type', 'next_difficulty'
        """
        # Determine question type from plan
        idx = min(question_num - 1, len(self.QUESTION_PLAN) - 1)
        q_type = self.QUESTION_PLAN[idx]

        # ── Agentic difficulty adjustment based on memory ──────────────────────
        # Analyze last 2 answers to decide difficulty
        if len(memory) >= 2:
            recent_scores = [
                m.get('quality_score', 5) for m in memory[-2:]
                if 'quality_score' in m
            ]
            if recent_scores:
                avg = sum(recent_scores) / len(recent_scores)
                if avg >= 7.5:
                    self.difficulty = 'hard'
                elif avg <= 3.5:
                    self.difficulty = 'easy'
                else:
                    self.difficulty = 'medium'

        # ── Build memory context for AI ────────────────────────────────────────
        memory_context = self._format_memory(memory)

        # ── Generate question via AI ───────────────────────────────────────────
        if self.api_available:
            question_text = self._ai_generate_question(
                q_type, memory_context, question_num, total_questions
            )
        else:
            question_text = self._fallback_question(q_type, question_num)

        return {
            'question'        : question_text,
            'type'            : q_type,
            'next_difficulty' : self.difficulty
        }

    # ──────────────────────────────────────────────────────────────────────────
    # AGENTIC METHOD 2: Evaluate Answer
    # ──────────────────────────────────────────────────────────────────────────
    def evaluate_answer(self, question: str, answer: str,
                        q_type: str, difficulty: str) -> dict:
        """
        ★ AGENTIC EVALUATION ★
        
        Autonomously evaluates the candidate's answer and provides:
        - Confidence score (0-10): How confident the answer sounds
        - Quality score (0-10): How correct/complete the answer is
        - Feedback: Specific improvement suggestions
        - Sample answer: An ideal answer for comparison
        
        Args:
            question: The interview question
            answer: Candidate's answer
            q_type: Question type (hr/technical/aptitude)
            difficulty: Current difficulty level
            
        Returns:
            dict with scores, feedback, and sample answer
        """
        if self.api_available:
            return self._ai_evaluate_answer(question, answer, q_type, difficulty)
        else:
            return self._fallback_evaluation(answer)

    # ──────────────────────────────────────────────────────────────────────────
    # AGENTIC METHOD 3: Generate Final Report
    # ──────────────────────────────────────────────────────────────────────────
    def generate_final_report(self, qa_data: list, job_role: str,
                              experience: str) -> dict:
        """
        ★ AGENTIC REPORT SYNTHESIS ★
        
        Analyzes ALL Q&A data and autonomously generates:
        - Overall, technical, communication, confidence scores
        - Identified strengths
        - Areas needing improvement
        - Personalized improvement tips
        - Executive summary
        
        Args:
            qa_data: List of all Q&A pairs with scores
            job_role: Target job role
            experience: Experience level
            
        Returns:
            dict with complete report data
        """
        if self.api_available:
            return self._ai_generate_report(qa_data, job_role, experience)
        else:
            return self._fallback_report(qa_data)

    # ──────────────────────────────────────────────────────────────────────────
    # Private: AI-powered question generation
    # ──────────────────────────────────────────────────────────────────────────
    def _ai_generate_question(self, q_type: str, memory_context: str,
                              question_num: int, total: int) -> str:
        """Calls Gemini API to generate a contextual interview question"""

        type_descriptions = {
            'hr'        : 'HR/behavioral (about personality, teamwork, goals, motivation)',
            'technical' : f'technical (about {self.skills})',
            'aptitude'  : 'aptitude/problem-solving/logical reasoning'
        }

        difficulty_desc = {
            'easy'  : 'simple and straightforward',
            'medium': 'moderately challenging',
            'hard'  : 'advanced and challenging'
        }

        prompt = f"""You are an expert interviewer conducting a {q_type} interview.

Candidate Profile:
- Job Role: {self.job_role}
- Skills: {self.skills}
- Experience: {self.experience}
- Current Difficulty: {difficulty_desc.get(self.difficulty, 'medium')}

Interview Progress: Question {question_num} of {total}

Previous conversation:
{memory_context if memory_context else "This is the first question."}

Task: Generate ONE {type_descriptions.get(q_type, q_type)} interview question.

Rules:
- The question MUST be strictly tailored to the candidate's skills: {self.skills}
- The complexity and depth of the question MUST match the candidate's experience level: {self.experience}
- Difficulty should be {difficulty_desc.get(self.difficulty, 'medium')}
- Do NOT repeat topics already covered in previous questions
- Keep it concise (1-2 sentences max)
- Do NOT include numbering, labels, or explanations
- Return ONLY the question text

Question:"""

        try:
            response = self.model.generate_content(prompt)
            question = response.text.strip()
            # Clean up any prefixes the model might add
            question = re.sub(r'^(Question:|Q:|Q\d+[:.]\s*)', '', question).strip()
            return question if question else self._fallback_question(q_type, question_num)
        except Exception as e:
            print(f"Gemini API error: {e}")
            return self._fallback_question(q_type, question_num)

    # ──────────────────────────────────────────────────────────────────────────
    # Private: AI-powered answer evaluation
    # ──────────────────────────────────────────────────────────────────────────
    def _ai_evaluate_answer(self, question: str, answer: str,
                            q_type: str, difficulty: str) -> dict:
        """Calls Gemini API to evaluate the candidate's answer"""

        prompt = f"""You are an expert interview evaluator. Evaluate this interview answer.

Job Role: {self.job_role}
Skills Required: {self.skills}
Experience Level: {self.experience}
Question Type: {q_type}
Difficulty: {difficulty}

Question: {question}

Candidate's Answer: {answer}

Evaluate and respond in VALID JSON format only (no markdown, no extra text):
{{
  "confidence_score": <float 0-10, how confident the answer sounds>,
  "quality_score": <float 0-10, how correct and complete the answer is>,
  "feedback": "<2-3 specific improvement suggestions>",
  "sample_answer": "<an ideal answer for this question in 3-5 sentences>"
}}

Scoring guide:
- 9-10: Exceptional, comprehensive answer
- 7-8: Good answer with minor gaps
- 5-6: Average, covers basics but lacks depth
- 3-4: Weak, missing key points
- 1-2: Very poor or irrelevant answer

JSON Response:"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # Extract JSON from response
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    'confidence_score': float(data.get('confidence_score', 5.0)),
                    'quality_score'   : float(data.get('quality_score', 5.0)),
                    'feedback'        : str(data.get('feedback', '')),
                    'sample_answer'   : str(data.get('sample_answer', ''))
                }
        except Exception as e:
            print(f"Evaluation API error: {e}")

        return self._fallback_evaluation(answer)

    # ──────────────────────────────────────────────────────────────────────────
    # Private: AI-powered report generation
    # ──────────────────────────────────────────────────────────────────────────
    def _ai_generate_report(self, qa_data: list, job_role: str,
                            experience: str) -> dict:
        """Calls Gemini API to generate comprehensive final report"""

        # Summarize Q&A data for the prompt
        qa_summary = ""
        tech_scores = []
        hr_scores   = []
        conf_scores = []

        for i, qa in enumerate(qa_data, 1):
            qa_summary += f"\nQ{i} [{qa['type']}]: {qa['question']}\n"
            qa_summary += f"Answer: {qa['answer'][:200]}...\n" if len(qa['answer']) > 200 else f"Answer: {qa['answer']}\n"
            qa_summary += f"Quality: {qa['quality_score']}/10, Confidence: {qa['confidence_score']}/10\n"

            if qa['type'] == 'technical':
                tech_scores.append(qa['quality_score'])
            else:
                hr_scores.append(qa['quality_score'])
            conf_scores.append(qa['confidence_score'])

        prompt = f"""You are an expert HR analyst. Generate a comprehensive interview performance report.

Candidate Profile:
- Job Role: {job_role}
- Experience: {experience}
- Skills: {self.skills}

Interview Q&A Summary:
{qa_summary}

Generate a detailed performance report in VALID JSON format only (no markdown):
{{
  "overall_score": <float 0-10>,
  "technical_score": <float 0-10>,
  "communication_score": <float 0-10>,
  "confidence_score": <float 0-10>,
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "weaknesses": ["<weakness 1>", "<weakness 2>", "<weakness 3>"],
  "tips": ["<tip 1>", "<tip 2>", "<tip 3>", "<tip 4>"],
  "summary": "<2-3 sentence executive summary of the candidate's performance>"
}}

Base scores on actual answer quality. Be honest and constructive.

JSON Response:"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    'overall_score'      : float(data.get('overall_score', 5.0)),
                    'technical_score'    : float(data.get('technical_score', 5.0)),
                    'communication_score': float(data.get('communication_score', 5.0)),
                    'confidence_score'   : float(data.get('confidence_score', 5.0)),
                    'strengths'          : data.get('strengths', []),
                    'weaknesses'         : data.get('weaknesses', []),
                    'tips'               : data.get('tips', []),
                    'summary'            : data.get('summary', '')
                }
        except Exception as e:
            print(f"Report generation API error: {e}")

        return self._fallback_report(qa_data)

    # ──────────────────────────────────────────────────────────────────────────
    # Private: Helper methods
    # ──────────────────────────────────────────────────────────────────────────
    def _format_memory(self, memory: list) -> str:
        """Formats conversation memory into readable text for AI context"""
        if not memory:
            return ""
        lines = []
        for i, m in enumerate(memory[-5:], 1):  # Last 5 Q&A pairs
            lines.append(f"Q: {m.get('question', '')}")
            if 'answer' in m:
                lines.append(f"A: {m['answer'][:150]}...")
                lines.append(f"Score: {m.get('quality_score', 'N/A')}/10")
            lines.append("")
        return "\n".join(lines)

    def _fallback_question(self, q_type: str, question_num: int) -> str:
        """Fallback questions when API is unavailable"""
        fallbacks = {
            'hr': [
                f"As a {self.experience} professional, tell me about your background and how it prepares you for this role.",
                f"What are your greatest strengths and weaknesses relevant to a {self.job_role} position?",
                f"Based on your {self.experience} experience, describe a challenging situation you overcame.",
                "How do you handle pressure and tight deadlines?",
                "What motivates you in your work?",
            ],
            'technical': [
                f"Explain the core concepts of {self.skills} that are most relevant to your work.",
                f"As a {self.experience} {self.job_role}, how do you ensure code quality when working with {self.skills}?",
                f"Describe a complex problem you solved using {self.skills}.",
                "Explain how you would optimize a slow system or database query.",
                "What are design patterns and when would you use them in your projects?",
            ],
            'aptitude': [
                f"Describe a logical problem-solving approach you used in your past {self.experience} experience.",
                f"If you had to design a large-scale system for a {self.job_role}, where would you start?",
                "How do you prioritize tasks when multiple critical issues arise at once?",
            ]
        }
        questions = fallbacks.get(q_type, fallbacks['hr'])
        return questions[(question_num - 1) % len(questions)]

    def _fallback_evaluation(self, answer: str) -> dict:
        """Fallback evaluation when API is unavailable"""
        # Simple heuristic: longer, more detailed answers score higher
        word_count = len(answer.split())
        base_score = min(10, max(3, word_count / 15))

        return {
            'confidence_score': round(base_score * 0.9, 1),
            'quality_score'   : round(base_score, 1),
            'feedback'        : (
                "Consider providing more specific examples to support your answer. "
                "Structure your response using the STAR method (Situation, Task, Action, Result) "
                "for behavioral questions."
            ),
            'sample_answer'   : (
                "A strong answer would include specific examples from your experience, "
                "demonstrate clear understanding of the concept, and show how you've "
                "applied this knowledge in real-world scenarios."
            )
        }

    def _fallback_report(self, qa_data: list) -> dict:
        """Fallback report generation when API is unavailable"""
        if not qa_data:
            return {
                'overall_score': 5.0, 'technical_score': 5.0,
                'communication_score': 5.0, 'confidence_score': 5.0,
                'strengths': ['Participated in the interview'],
                'weaknesses': ['Need more practice'],
                'tips': ['Practice more mock interviews', 'Study core concepts'],
                'summary': 'Interview completed. Please review your answers.'
            }

        quality_scores    = [q['quality_score'] for q in qa_data]
        confidence_scores = [q['confidence_score'] for q in qa_data]
        tech_scores       = [q['quality_score'] for q in qa_data if q['type'] == 'technical']
        hr_scores         = [q['quality_score'] for q in qa_data if q['type'] != 'technical']

        overall   = sum(quality_scores) / len(quality_scores)
        technical = sum(tech_scores) / len(tech_scores) if tech_scores else overall
        comm      = sum(hr_scores) / len(hr_scores) if hr_scores else overall
        conf      = sum(confidence_scores) / len(confidence_scores)

        return {
            'overall_score'      : round(overall, 1),
            'technical_score'    : round(technical, 1),
            'communication_score': round(comm, 1),
            'confidence_score'   : round(conf, 1),
            'strengths'          : [
                'Completed the full interview',
                'Demonstrated willingness to answer all questions',
                'Showed engagement throughout the process'
            ],
            'weaknesses'         : [
                'Some answers lacked specific examples',
                'Technical depth could be improved',
                'More structured responses would help'
            ],
            'tips'               : [
                'Practice the STAR method for behavioral questions',
                'Review core technical concepts for your target role',
                'Work on providing concrete examples from past experience',
                'Consider mock interviews to build confidence'
            ],
            'summary': (
                f"The candidate completed a {len(qa_data)}-question interview for the "
                f"{self.job_role} role. Overall performance scored {round(overall, 1)}/10. "
                "Continued practice and preparation will help improve results."
            )
        }
