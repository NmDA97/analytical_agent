from agent import AnalyticalAgent
import sys

def main():
    print("Welcome to the Analytical AI Agent!")
    print("Loading resources...")
    
    try:
        agent = AnalyticalAgent()
        print("Ready! Ask me anything about your data. (Type 'exit' to quit)")
    except Exception as e:
        print(f"Error initializing agent: {e}")
        return

    while True:
        try:
            user_input = input("\nYour Question: ").strip()
            if user_input.lower() in ['exit', 'quit', 'q']:
                print("Goodbye!")
                break
            
            if not user_input:
                continue
                
            response = agent.run(user_input)
            print(f"\nAI Answer: {response}")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
