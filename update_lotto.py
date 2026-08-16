import sqlite3
import requests
import pandas as pd
import os
import xml.etree.ElementTree as ET

DB_PATH = "lotto.db"

def fetch_lotto_data() -> pd.DataFrame:
    """Fetches the official UK Lotto history XML."""
    url = "https://www.national-lottery.co.uk/results/lotto/draw-history/csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    }
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    # Parse the XML response
    root = ET.fromstring(response.text)
    
    data = []
    
    # Extract data for all 'game' tags in the XML
    for game in root.findall('.//game[@type="lotto"]'):
        draw = game.find('draw')
        balls_element = game.find('balls')
        
        if draw is not None and balls_element is not None:
            draw_number = draw.find('draw-number').text
            draw_date = draw.find('draw-date').text
            
            row = {
                'DrawNumber': draw_number,
                'DrawDate': draw_date
            }
            
            for ball in balls_element.findall('ball'):
                num_attr = ball.get('number')
                row[f'Ball {num_attr}'] = ball.text
                
            bonus_ball = balls_element.find('bonus-ball')
            if bonus_ball is not None:
                row['Bonus Ball'] = bonus_ball.text
                
            data.append(row)
            
    df = pd.DataFrame(data)
    return df

def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """Transforms the raw data into the format expected by the database."""
    if df.empty:
        print("Dataframe is empty after fetching.")
        return df
        
    # Strip any leading/trailing whitespace from column names
    df.columns = df.columns.str.strip()
    
    # Map extracted XML keys to our database schema
    column_mapping = {
        'DrawNumber': 'draw_number',
        'DrawDate': 'draw_date',
        'Ball 1': 'ball_1',
        'Ball 2': 'ball_2',
        'Ball 3': 'ball_3',
        'Ball 4': 'ball_4',
        'Ball 5': 'ball_5',
        'Ball 6': 'ball_6',
        'Bonus Ball': 'bonus_ball'
    }
    
    # Check if expected columns exist
    missing_columns = [col for col in column_mapping.keys() if col not in df.columns]
    if missing_columns:
        print(f"Warning: Expected columns {missing_columns} not found. Available columns: {df.columns.tolist()}")
            
    # Rename columns
    df = df.rename(columns=column_mapping)
    
    # Keep only the mapped columns that exist in the dataframe
    columns_to_keep = [col for col in column_mapping.values() if col in df.columns]
    df = df[columns_to_keep]
    
    # Convert 'draw_date' format to 'YYYY-MM-DD'
    if 'draw_date' in df.columns:
        df['draw_date'] = pd.to_datetime(df['draw_date']).dt.strftime('%Y-%m-%d')
        
    return df

def initialize_db():
    """Initializes the SQLite database with the required schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Read schema from file
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    if os.path.exists(schema_path):
        with open(schema_path, 'r') as f:
            cursor.executescript(f.read())
    else:
        # Fallback if schema.sql doesn't exist
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS uk_lotto_draws (
            draw_number INTEGER PRIMARY KEY,
            draw_date DATE NOT NULL,
            ball_1 INTEGER NOT NULL,
            ball_2 INTEGER NOT NULL,
            ball_3 INTEGER NOT NULL,
            ball_4 INTEGER NOT NULL,
            ball_5 INTEGER NOT NULL,
            ball_6 INTEGER NOT NULL,
            bonus_ball INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL
        );
        ''')
    conn.commit()
    conn.close()

def upsert_to_sqlite(df: pd.DataFrame):
    """Upserts the transformed data into the SQLite database."""
    if df.empty:
        print("No records to insert.")
        return
        
    records = df.to_dict('records')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Use ON CONFLICT since draw_number is the PRIMARY KEY
        columns = ['draw_number', 'draw_date', 'ball_1', 'ball_2', 'ball_3', 'ball_4', 'ball_5', 'ball_6', 'bonus_ball']
        placeholders = ', '.join(['?' for _ in columns])
        
        sql = f'''
            INSERT INTO uk_lotto_draws ({', '.join(columns)}) 
            VALUES ({placeholders})
            ON CONFLICT(draw_date) DO UPDATE SET
                draw_number = COALESCE(excluded.draw_number, uk_lotto_draws.draw_number),
                ball_1 = excluded.ball_1,
                ball_2 = excluded.ball_2,
                ball_3 = excluded.ball_3,
                ball_4 = excluded.ball_4,
                ball_5 = excluded.ball_5,
                ball_6 = excluded.ball_6,
                bonus_ball = excluded.bonus_ball
        '''
        
        # Prepare data as a list of tuples corresponding to columns
        data = [[row.get(col) for col in columns] for row in records]
        
        cursor.executemany(sql, data)
        conn.commit()
        print(f"Successfully upserted {len(records)} records to SQLite database '{DB_PATH}'.")
    except Exception as e:
        print(f"Error during upsert: {e}")
        conn.rollback()
    finally:
        conn.close()

def main():
    try:
        print("Initializing database...")
        initialize_db()
        
        print("Fetching data from the National Lottery...")
        df_raw = fetch_lotto_data()
        
        print("Transforming data...")
        df_transformed = transform_data(df_raw)
        
        print("Upserting data to SQLite...")
        upsert_to_sqlite(df_transformed)
        
        print("Process completed successfully.")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
