import ollama
import chromadb
from prompt_manager import PromptManager
from openai import OpenAI
import os
from dotenv import load_dotenv 

# --- CONFIGURATION ---
# 1. Put your OpenAI Key here (Keep the quotes!)
OPENAI_API_KEY = "YOUR_OPENAI_KEY_HERE"

# Initialize OpenAI Client
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# 2. Setup Vector DB (Chroma)
client = chromadb.PersistentClient(path="./veritas_db")
collection = client.get_or_create_collection(name="private_docs")

# 3. Simulate Ingesting a Private PDF
private_data = [
    "Veritas Project is a privacy-first AI initiative founded in 2024.",
    "The project uses local LLMs like Ollama to ensure data never leaves the machine.",
    "The lead engineer prefers Python and VS Code for development.",
    "Veritas strictly forbids the use of high-subscription cloud APIs for inference."
]

# 4. Add Data to DB
print("--- Ingesting Data ---")
for i, text in enumerate(private_data):
    # Using Ollama for embeddings
    response = ollama.embeddings(model='nomic-embed-text', prompt=text)
    embedding = response['embedding']
    
    collection.add(
        ids=[str(i)],
        embeddings=[embedding],
        documents=[text]
    )
print("Data Ingested Successfully.")

def evaluate_answer(context, candidate_answer):
    """
    Uses OpenAI (GPT-4o-mini) to check for hallucinations.
    Returns True if the answer is supported by context, False otherwise.
    """
    
    eval_prompt = f"""
    Context: {context}
    Candidate Answer: {candidate_answer}
    
    Does the Candidate Answer contain any facts that are NOT present in the Context?
    Reply with ONLY the word 'PASS' (if accurate) or 'FAIL' (if hallucinated).
    """
    
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini", # Fast and cheap model for eval
            messages=[
                {"role": "system", "content": "You are a strict fact-checker."},
                {"role": "user", "content": eval_prompt}
            ],
            temperature=0
        )
        
        result = response.choices[0].message.content.strip().upper()
        print(f"\n[Veritas Judge]: Verdict is {result}")
        return "PASS" in result

    except Exception as e:
        print(f"\n[Veritas Judge]: Error connecting to OpenAI: {e}")
        return True # Fallback: allow answer if Eval fails

def main():
    pm = PromptManager()
    
    # CHECK: Ensure this matches a model from 'ollama list'
    # You have 'mistral:latest' installed, so we use 'mistral'
    LOCAL_MODEL = 'mistral' 
    
    while True:
        user_input = input("\nAsk Veritas (or type 'exit'): ")
        if user_input.lower() == 'exit':
            break

        # Step 1: Retrieve Context (RAG)
        try:
            query_embed = ollama.embeddings(model='nomic-embed-text', prompt=user_input)['embedding']
            results = collection.query(query_embeddings=[query_embed], n_results=1)
            
            if not results['documents'] or not results['documents'][0]:
                print("No relevant documents found.")
                continue
                
            retrieved_context = results['documents'][0][0]
            print(f"\n[System]: Retrieved Context -> '{retrieved_context}'")

            # Step 2: Construct Prompt
            full_prompt = pm.construct_rag_prompt(user_input, retrieved_context)

            # Step 3: Generate Answer (Local Ollama)
            print(f"[System]: Generating Answer using {LOCAL_MODEL}...")
            response = ollama.chat(model=LOCAL_MODEL, messages=[
                {'role': 'user', 'content': full_prompt}
            ])
            candidate_answer = response['message']['content']

            # Step 4: The Guardrail / Eval Layer (OpenAI)
            is_valid = evaluate_answer(retrieved_context, candidate_answer)

            if is_valid:
                print(f"\n🤖 Veritas: {candidate_answer}")
            else:
                print("\n⚠️ Veritas: I generated an answer, but my internal safety checks flagged it as potentially inaccurate.")
        
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()