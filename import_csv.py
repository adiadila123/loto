import sqlite3
import pandas as pd
import os
import sys

DB_PATH = "lotto.db"

def initialize_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    if os.path.exists(schema_path):
        with open(schema_path, 'r') as f:
            cursor.executescript(f.read())
    conn.commit()
    conn.close()

def upsert_to_sqlite(df):
    if df.empty:
        print("Dataframe is empty. Nothing to insert.")
        return
        
    records = df.to_dict('records')
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        columns = ['draw_date', 'draw_number', 'ball_1', 'ball_2', 'ball_3', 'ball_4', 'ball_5', 'ball_6', 'bonus_ball']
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
        
        data = [[row.get(col) for col in columns] for row in records]
        cursor.executemany(sql, data)
        conn.commit()
        print(f"Successfully upserted {len(records)} records from CSV.")
    except Exception as e:
        print(f"Error during upsert: {e}")
        conn.rollback()
    finally:
        conn.close()

def import_csv(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        return
        
    print(f"Loading {file_path}...")
    df = pd.read_csv(file_path)
    
    df.columns = df.columns.str.strip()
    
    col_map = {}
    for col in df.columns:
        c_lower = col.lower().replace(' ', '').replace('_', '')
        if c_lower in ['drawdate', 'date']:
            col_map[col] = 'draw_date'
        elif c_lower in ['drawnumber', 'draw', 'number']:
            col_map[col] = 'draw_number'
        elif c_lower == 'ball1': col_map[col] = 'ball_1'
        elif c_lower == 'ball2': col_map[col] = 'ball_2'
        elif c_lower == 'ball3': col_map[col] = 'ball_3'
        elif c_lower == 'ball4': col_map[col] = 'ball_4'
        elif c_lower == 'ball5': col_map[col] = 'ball_5'
        elif c_lower == 'ball6': col_map[col] = 'ball_6'
        elif c_lower in ['bonusball', 'bonus']: col_map[col] = 'bonus_ball'
        
    df = df.rename(columns=col_map)
    
    required = ['draw_date', 'ball_1', 'ball_2', 'ball_3', 'ball_4', 'ball_5', 'ball_6', 'bonus_ball']
    missing = [req for req in required if req not in df.columns]
    
    if missing:
        print(f"Error: The CSV is missing required columns: {missing}")
        print(f"Available mapped columns: {list(df.columns)}")
        return
        
    if 'draw_number' not in df.columns:
        df['draw_number'] = None
        
    df = df[['draw_date', 'draw_number', 'ball_1', 'ball_2', 'ball_3', 'ball_4', 'ball_5', 'ball_6', 'bonus_ball']]
    
    try:
        # Many datasets use DD/MM/YYYY
        df['draw_date'] = pd.to_datetime(df['draw_date'], dayfirst=True, errors='coerce').dt.strftime('%Y-%m-%d')
        df = df.dropna(subset=['draw_date'])
    except Exception as e:
        print(f"Error parsing dates: {e}")
        return
        
    upsert_to_sqlite(df)

if __name__ == "__main__":
    initialize_db()
    
    csv_file = "history.csv"
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
        
    import_csv(csv_file)
