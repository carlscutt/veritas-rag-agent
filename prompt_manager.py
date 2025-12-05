import json

class PromptManager:
    def __init__(self):
        # --- CONCEPT: ROLE ---
        # We define a specific persona. It's not just "Helpful Assistant", 
        # it is "Veritas", a privacy-focused analytical engine.
        self.system_role = """
        You are Veritas, a specialized Privacy-First AI Agent. 
        Your character is precise, logical, and refuses to speculate.
        You do not chat; you analyze data and provide factual conclusions.
        """

        # --- CONCEPT: FEW-SHOT PROMPTING ---
        # We provide examples of "Good Inputs" and "Good Outputs".
        # This teaches the model the format (JSON) and the behavior (Refusal)
        # without us having to write 10 paragraphs of rules.
        self.few_shot_examples = """
        <examples>
        Example 1:
        Context: "The server maintenance window is 2am to 4am."
        User Query: "When can I deploy code?"
        Response: {
            "thought_process": "The user wants to know deployment times. Context states maintenance is 2am-4am. Therefore, deployment should be avoided then.",
            "answer": "You should avoid deploying between 2am and 4am during the maintenance window.",
            "status": "ANSWERED"
        }

        Example 2:
        Context: "The server maintenance window is 2am to 4am."
        User Query: "Who is the CEO?"
        Response: {
            "thought_process": "The user asks for the CEO. The provided context only discusses server maintenance times. The information is missing.",
            "answer": "I do not have that information based on the provided documents.",
            "status": "REFUSAL"
        }
        </examples>
        """

    def construct_rag_prompt(self, user_query, retrieved_context):
        # --- CONCEPT: PROMPT CHAINING (Implicit) ---
        # This function is one link in the chain. 
        # Input comes from ChromaDB (Link 1) -> This Prompt (Link 2) -> Output goes to OpenAI Judge (Link 3).

        prompt = f"""
        <system_instructions>
        {self.system_role}
        
        # --- CONCEPT: INSTRUCTION & TASK ---
        # Clear, negative constraints.
        1. You must answer the user query strictly using the provided context.
        2. Do not use outside knowledge.
        3. Output valid JSON only.
        </system_instructions>

        {self.few_shot_examples}

        # --- CONCEPT: CONTEXT ---
        # XML delimiters to sandbox the data.
        <context>
        {retrieved_context}
        </context>

        <user_query>
        {user_query}
        </user_query>

        # --- CONCEPT: CHAIN OF THOUGHT (CoT) & AGENTIC PROMPTING ---
        # We don't just ask for an answer. We ask the agent to "Think" first.
        # This is "Agentic" because we are giving it a process to follow, not just a text generation task.
        <agent_scratchpad>
        Step 1: Analyze the user query to understand the intent.
        Step 2: Scan the <context> tags for keywords matching the intent.
        Step 3: Evaluate if the evidence in <context> is sufficient.
        Step 4: Formulate the final answer or the refusal.
        </agent_scratchpad>

        Output your final response in this JSON format:
        {{
            "thought_process": "Your step-by-step reasoning here...",
            "answer": "Your final response to the user...",
            "status": "ANSWERED or REFUSAL"
        }}
        """
        return prompt