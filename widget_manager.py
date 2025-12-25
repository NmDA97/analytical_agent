import json
from db import Database

class WidgetManager:
    def __init__(self):
        self.db = Database()
        self.widgets = []

    def fetch_widgets(self):
        """Fetches all widgets from the analytical_widgets table."""
        # Query the new clean table
        query = "SELECT * FROM analytical_widgets"
        results = self.db.execute_query(query)
        
        if results:
            self.widgets = []
            for row in results:
                # Direct mapping since the table is now clean
                widget_info = {
                    'id': row['id'],
                    'widget_id': row['widget_id'],
                    'title': row['title'],
                    'description': row['description'],
                    'raw_sql': row['sql_query'],
                    'date_column': row['date_column'],
                    'datasource': row['datasource']
                }
                self.widgets.append(widget_info)
            print(f"Loaded {len(self.widgets)} widgets from analytical_widgets.")
        else:
            print("No widgets found in analytical_widgets.")
        
        return self.widgets
