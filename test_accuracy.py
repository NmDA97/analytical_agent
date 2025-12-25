from agent import AnalyticalAgent

def test_time_extraction():
    # Instantiate agent (might take a moment to load embedding model, but we only need the method)
    # We can patch access to DB/Widgets to speed it up if needed, but for now let's just create it.
    # Note: AnalyticalAgent.__init__ loads models, so it might be slow.
    # Hack: Subclass to skip init if we only want to test the new method? 
    # No, extract_time_filter uses `ollama` directly, not self state (except for the method being on the class).
    # So we can just create a dummy instance or attach the method.
    
    print("Creating agent...")
    agent = AnalyticalAgent()
    
    test_cases = [
        ("sales last 7 days", "created_at"),
        ("orders in 2024", "order_date"),
        ("show me everything", "timestamp_col")
    ]
    
    print("\n--- Testing Time Extraction ---")
    for query, col in test_cases:
        sql = agent.extract_time_filter(query, col)
        print(f"Query: '{query}' | Col: {col}")
        print(f"Result SQL: {sql}")
        print("-" * 30)

if __name__ == "__main__":
    test_time_extraction()
