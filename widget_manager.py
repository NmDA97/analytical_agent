import json
from db import Database

class WidgetManager:
    def __init__(self):
        self.db = Database()
        self.widgets = []

    def fetch_widgets(self):
        """Fetches all widgets from the database."""
        query = "SELECT * FROM available_widgets"
        results = self.db.execute_query(query)
        
        if results:
            self.widgets = []
            for row in results:
                parsed_widget = self._parse_widget(row)
                if parsed_widget:
                    self.widgets.append(parsed_widget)
            print(f"Loaded {len(self.widgets)} widgets.")
        else:
            print("No widgets found.")
        
        return self.widgets

    def _parse_widget(self, row):
        """Parses a single widget row, handling the JSON settings."""
        try:
            settings = json.loads(row['settings'])
            if isinstance(settings, list):
                if not settings:
                    return None
                settings = settings[0]
            
            # Basic info
            widget_info = {
                'id': row['id'],
                'widget_id': row['widget_id'],
                'title': row['title'],
                'description': row['description'] or row['title'], # Fallback
                'raw_sql': None,
                'constructed_sql': None,
                'datasource': row['datasource']
            }

            # Strategy 1: check for custom SQL in settings
            if settings.get('tesql_custom_query'):
                 widget_info['raw_sql'] = settings.get('tesql_custom_query')
            
            # Strategy 2: Construct SQL (simplified for now)
            # If no raw SQL, we might need to build it from 'series' or 'columns'
            # For this MVP, we prioritized widgets with 'tesql_custom_query' or valid datasource
            
            # Just store the settings for reference in the agent
            widget_info['settings'] = settings
            
            return widget_info
            
        except json.JSONDecodeError:
            print(f"Error decoding JSON for widget {row['id']}")
            return None
        except Exception as e:
            print(f"Error parsing widget {row['id']}: {e}")
            return None
