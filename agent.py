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


    def extract_time_filter(self, user_query, date_column):
        """Uses Regex + LLM to extract a SQL time filter."""
        if not date_column:
             return "1=1"
        
        q = user_query.lower()
        import re

        # Regex Strategy for High Precision
        # 1. "Last N days"
        match = re.search(r'last\s+(\d+)\s+days?', q)
        if match:
            days = match.group(1)
            return f"{date_column} >= NOW() - INTERVAL {days} DAY"
            
        # 2. "Yesterday"
        if 'yesterday' in q:
            return f"{date_column} >= DATE_SUB(CURDATE(), INTERVAL 1 DAY) AND {date_column} < CURDATE()"
            
        # 3. "In YYYY"
        match = re.search(r'in\s+(\d{4})', q)
        if match:
            year = match.group(1)
            return f"YEAR({date_column}) = {year}"

        # 4. "Show all" / "All time"
        if 'all time' in q or 'show all' in q or 'everything' in q:
            return "1=1"

        # Fallback to LLM for complex queries
        prompt = f'''
        ### INSTRUCTIONS
        Convert the time request to a MySQL WHERE clause for column `{date_column}`.
        Output ONLY the SQL snippet. No code blocks.
        
        ### EXAMPLES
        Request: "last 3 weeks"
        SQL: {date_column} >= NOW() - INTERVAL 3 WEEK
        
        Request: "since Monday"
        SQL: {date_column} >= STR_TO_DATE('Monday', '%W')
        
        ### TASK
        Request: "{user_query}"
        SQL: 
        '''
        
        try:
            response = ollama.chat(model='llama3.2', messages=[
                {'role': 'user', 'content': prompt}
            ])
            sql_condition = response['message']['content'].strip()
            sql_condition = sql_condition.replace("```sql", "").replace("```", "").strip()
            
            if "SQL:" in sql_condition:
                sql_condition = sql_condition.split("SQL:")[-1].strip()
                
            return sql_condition
        except Exception as e:
            print(f"Error extracting time filter: {e}")
            return "1=1"

    def fetch_data(self, widget, user_query):
        """Executes the widget's SQL."""
        sql = widget.get('raw_sql')
        if not sql:
            # Fallback if no custom query - simplified for now
            return None, "No raw SQL available for this widget."

        # HANDLE PLACEHOLDERS
        # Dynamic Time Filtering
        date_column = widget.get('date_column')
        time_filter = self.extract_time_filter(user_query, date_column)
        print(f"Applied Time Filter: {time_filter}")
        
        sql = sql.replace("APPLY_TIME_FILTER", time_filter)
        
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
        data, error = self.fetch_data(widget, user_query)
        if error:
            print(f"Data Error: {error}")
            return "I found the right report, but had trouble getting the data."
            
        print(f"Data Fetched: {len(data) if data else 0} records")
        
        # 3. Generation
        answer = self.generate_response(user_query, widget, data)
        return answer
