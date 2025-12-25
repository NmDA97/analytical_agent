import json
from db import Database

def migrate_widgets():
    db = Database()
    conn = db.connect()
    
    if not conn:
        print("Failed to connect to database.")
        return

    cursor = conn.cursor(dictionary=True)

    # 1. Create target table
    print("Creating 'analytical_widgets' table if not exists...")
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS analytical_widgets (
        id INT AUTO_INCREMENT PRIMARY KEY,
        widget_id VARCHAR(255) UNIQUE,
        title VARCHAR(255),
        description TEXT,
        sql_query TEXT,
        date_column VARCHAR(255),
        datasource VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    cursor.execute(create_table_sql)
    conn.commit()

    # 2. Fetch source widgets
    print("Fetching widgets from 'available_widgets' (datasource='flat_order_item_details')...")
    # We fetch more than 5 because some might not have valid settings
    cursor.execute("SELECT * FROM available_widgets WHERE datasource = 'flat_order_item_details' LIMIT 50")
    source_widgets = cursor.fetchall()

    migrated_count = 0
    target_count = 5

    print(f"Found {len(source_widgets)} potential widgets. Processing...")

    for row in source_widgets:
        if migrated_count >= target_count:
            break

        try:
            settings = json.loads(row['settings'])
            if isinstance(settings, list):
                if not settings:
                    continue
                settings = settings[0]
            
            # Extract fields
            custom_sql = settings.get('tesql_custom_query')
            date_col = settings.get('date_filtered_by_column')

            # Filter for completeness
            if custom_sql and date_col:
                # Insert into new table
                insert_sql = """
                INSERT IGNORE INTO analytical_widgets 
                (widget_id, title, description, sql_query, date_column, datasource)
                VALUES (%s, %s, %s, %s, %s, %s)
                """
                
                # Use description or fallback to title
                desc = row['description'] if row['description'] else row['title']

                cursor.execute(insert_sql, (
                    row['widget_id'],
                    row['title'],
                    desc,
                    custom_sql,
                    date_col,
                    row['datasource']
                ))
                
                # Check if row was actually inserted (ignore duplicates)
                if cursor.rowcount > 0:
                    print(f"Migrated: {row['title']} ({row['widget_id']})")
                    migrated_count += 1
                    conn.commit() # Commit each successful insert
                else:
                    print(f"Skipped (Duplicate): {row['title']}")

        except json.JSONDecodeError:
            print(f"Skipping widget {row['id']}: Invalid JSON settings.")
        except Exception as e:
            print(f"Error processing widget {row['id']}: {e}")

    print(f"\nMigration complete. {migrated_count} widgets migrated.")
    cursor.close()
    db.close()

if __name__ == "__main__":
    migrate_widgets()
