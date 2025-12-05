import json

class PromptManager:
    def __init__(self):
        # System Prompt: Defines the Persona and the Rules
        self.system_role = """
        You are Veritas, a privacy-first assistant. 
        You answer questions strictly based on the provided context.
        If the answer is not in the context, say "I do not have that information."
        """

    def construct_rag_prompt(self, user_query, retrieved_context):
        """
        Constructs a prompt using XML delimiters to prevent instruction injection.
        """
        # We use f-strings to inject data. 
        # Notice the <context> tags - this is a key prompt engineering technique.
        prompt = f"""
        <system_instructions>
        {self.system_role}
        </system_instructions>

        <context>
        {retrieved_context}
        </context>

        <user_query>
        {user_query}
        </user_query>

        Answer the user query using ONLY the information in the <context> tags.
        """
        return prompt