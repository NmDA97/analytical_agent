import ollama
from sentence_transformers import SentenceTransformer, util
from widget_manager import WidgetManager
from db import Database

class AnalyticalAgent:
    def __init__(self):
        print("Initializing Analytical Agent...")
        
        # 1. Database & Widgets
        self.db = Database()
        self.widget_manager = WidgetManager()
        self.widgets = self.widget_manager.fetch_widgets()
        
        # 2. The Librarian (Embedding Model)
        print("Loading embedding model (this may take a moment)...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # 3. Indexing: Vectorize all widget descriptions
        self.widget_embeddings = []
        self.widget_titles = []
        
        if self.widgets:
            # Combine title and description for richer matching
            descriptions = [f"{w['title']} {w['description']}" for w in self.widgets]
            self.widget_embeddings = self.model.encode(descriptions, convert_to_tensor=True)
            self.widget_titles = [w['title'] for w in self.widgets]
            print("Widgets indexed.")
        else:
            print("Warning: No widgets to index.")

    def find_widget(self, user_query):
        """Finds the most relevant widget for a user query."""
        if not self.widgets:
            return None, 0

        # Encode user query
        query_embedding = self.model.encode(user_query, convert_to_tensor=True)
        
        # Compute cosine similarity
        cosine_scores = util.cos_sim(query_embedding, self.widget_embeddings)[0]
        
        # Find best match
        best_match_idx = int(cosine_scores.argmax())
        best_score = float(cosine_scores[best_match_idx])
        
        return self.widgets[best_match_idx], best_score

    def fetch_data(self, widget):
        """Executes the widget's SQL."""
        sql = widget.get('raw_sql')
        if not sql:
            # Fallback if no custom query - simplified for now
            return None, "No raw SQL available for this widget."

        # HANDLE PLACEHOLDERS
        # Replacing 'APPLY_TIME_FILTER' with '1=1' to show all data (or a generous default)
        # In production, we'd extract dates from the user query.
        sql = sql.replace("APPLY_TIME_FILTER", "1=1")
        
        # Limit to 10 rows to prevent context overflow in LLM
        if "LIMIT" not in sql.upper():
            sql += " LIMIT 10"

        try:
            results = self.db.execute_query(sql)
            return results, None
        except Exception as e:
            return None, str(e)

    def generate_response(self, user_query, widget, data):
        """Uses Ollama to write a friendly response."""
        
        # Prepare data summary
        if not data:
            data_str = "No data returned."
        else:
            # Convert list of dicts to string
            data_str = str(data)

        # Prompt
        prompt = f"""
You are a helpful data analyst.
User Question: "{user_query}"
Data Found: "{data_str}"
Widget Used: "{widget['title']}"

Task: Answer the user's question naturally using the data provided. 
- Do not mention SQL, tables, or technical terms. 
- If the data is empty or zero, just say so politely.
- Keep it concise.
"""
        
        print(f"Generating response with Ollama (model: llama3.2)...")
        try:
            response = ollama.chat(model='llama3.2', messages=[
                {'role': 'user', 'content': prompt},
            ])
            return response['message']['content']
        except Exception as e:
            return f"Error generating response: {e}"

    def run(self, user_query):
        print(f"\n--- Processing: '{user_query}' ---")
        
        # 1. Retrieval
        widget, score = self.find_widget(user_query)
        
        if score < 0.3: # Threshold
            print(f"Low confidence ({score:.2f}). No suitable widget found.")
            return "I'm not sure which data you're looking for. Could you be more specific?"
        
        print(f"Matched Widget: {widget['title']} (Score: {score:.2f})")
        
        # 2. Fetch Data
        data, error = self.fetch_data(widget)
        if error:
            print(f"Data Error: {error}")
            return "I found the right report, but had trouble getting the data."
            
        print(f"Data Fetched: {len(data) if data else 0} records")
        
        # 3. Generation
        answer = self.generate_response(user_query, widget, data)
        return answer
