from _typeshed import importlib
from _typeshed import importlib
from _typeshed import importlib
from _typeshed import importlib
from pandas._libs import missing
import sqlite3
import requests
# pyrefly: ignore [missing-import]
from bs4 import BeautifulSoup
pyrefly: ignore [missing-import]
import pandas as pd
import os
import time
import datetime

DB_PATH = "lotto.db"
START_YEAR = 1994

def get_current_year():
    return datetime.datetime.now().year

def fetch_archive_year(year):
    url = f"https://www.lottery.co.uk/lotto/results/archive-{year}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.text

def parse_archive_html(html):
    soup = BeautifulSoup(html, 'html.parser')
    data = []
    
    table = soup.find('table', class_='lotto')
    if not table:
        return data
        
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) < 2:
            continue
            
        date_link = cols[0].find('a')
        if not date_link:
            continue
            
        href = date_link.get('href', '')
        if 'results-' in href:
            date_str = href.split('results-')[-1]
            try:
                draw_date = pd.to_datetime(date_str, format='%d-%m-%Y').strftime('%Y-%m-%d')
            except Exception:
                continue
                
            balls_col = cols[1]
            main_balls = [b.text.strip() for b in balls_col.find_all('div', class_='lotto-ball')]
            bonus_ball = balls_col.find('div', class_='lotto-bonus-ball')
            
            if len(main_balls) == 6 and bonus_ball:
                record = {
                    'draw_date': draw_date,
                    'draw_number': None,
                    'ball_1': int(main_balls[0]),
                    'ball_2': int(main_balls[1]),
                    'ball_3': int(main_balls[2]),
                    'ball_4': int(main_balls[3]),
                    'ball_5': int(main_balls[4]),
                    'ball_6': int(main_balls[5]),
                    'bonus_ball': int(bonus_ball.text.strip())
                }
                data.append(record)
                
    return data

def upsert_to_sqlite(records):
    if not records:
        return
        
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
        print(f"Successfully upserted {len(records)} records.")
    except Exception as e:
        print(f"Error during upsert: {e}")
        conn.rollback()
    finally:
        conn.close()

def initialize_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    if os.path.exists(schema_path):
        with open(schema_path, 'r') as f:
            cursor.executescript(f.read())
    conn.commit()
    conn.close()

def main():
    initialize_db()
    current_year = get_current_year()
    
    all_records = []
    print("Scraping historical data from lottery.co.uk. This may take a moment...")
    for year in range(START_YEAR, current_year + 1):
        print(f"Fetching archive for year {year}...")
        html = fetch_archive_year(year)
        if html:
            records = parse_archive_html(html)
            if records:
                all_records.extend(records)
                print(f"  Found {len(records)} draws for {year}.")
            else:
                print(f"  No draws extracted for {year}.")
        else:
            print(f"  Year {year} not found.")
            
        time.sleep(0.5)
        
    print(f"Total draws scraped: {len(all_records)}")
    if all_records:
        print("Upserting into SQLite database...")
        upsert_to_sqlite(all_records)
        print("Done!")

if __name__ == "__main__":
    main()
