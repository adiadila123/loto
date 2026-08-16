import requests
from bs4 import BeautifulSoup
import sqlite3
import pandas as pd
import time
from datetime import datetime

DB_PATH = 'lotto.db'

def setup_db():
    conn = sqlite3.connect(DB_PATH)
    with open('schema.sql', 'r') as f:
        conn.executescript(f.read())
    conn.close()

def scrape_year(year):
    url = f"https://www.lottery.co.uk/euromillions/results/archive-{year}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"  Failed to fetch year {year}. Status code: {response.status_code}")
        return []
        
    html = response.text
    soup = BeautifulSoup(html, 'html.parser')
    data = []
    
    table = soup.find('table', class_='euromillions')
    if not table:
        return data
        
    for row in table.find_all('tr')[1:]: # Skip header
        cols = row.find_all('td')
        if not cols or len(cols) < 2:
            continue
            
        date_link = cols[0].find('a')
        if not date_link:
            continue
            
        href = date_link.get('href', '')
        if 'results-' in href:
            date_str = href.split('results-')[-1]
            try:
                draw_date = pd.to_datetime(date_str, format='%d-%m-%Y').strftime('%Y-%m-%d')
            except ValueError:
                continue
            
            balls_col = cols[1]
            main_balls = [b.text.strip() for b in balls_col.find_all('div', class_='euromillions-ball')]
            stars = [s.text.strip() for s in balls_col.find_all('div', class_='euromillions-lucky-star')]
            
            if len(main_balls) == 5 and len(stars) == 2:
                data.append((
                    draw_date,
                    int(main_balls[0]),
                    int(main_balls[1]),
                    int(main_balls[2]),
                    int(main_balls[3]),
                    int(main_balls[4]),
                    int(stars[0]),
                    int(stars[1])
                ))
    
    return data

def main():
    print("Scraping historical data for EuroMillions...")
    setup_db()
    
    current_year = datetime.now().year
    start_year = 2004 # EuroMillions started in Feb 2004
    
    all_draws = []
    for year in range(start_year, current_year + 1):
        print(f"Fetching archive for year {year}...")
        draws = scrape_year(year)
        if draws:
            print(f"  Found {len(draws)} draws for {year}.")
            all_draws.extend(draws)
        else:
            print(f"  No draws extracted for {year}.")
        time.sleep(1) # Be nice to the server
        
    print(f"Total draws scraped: {len(all_draws)}")
    
    if all_draws:
        print("Upserting into SQLite database...")
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.executemany("""
            INSERT INTO euromillions_draws 
            (draw_date, ball_1, ball_2, ball_3, ball_4, ball_5, star_1, star_2)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(draw_date) DO UPDATE SET
            ball_1=excluded.ball_1,
            ball_2=excluded.ball_2,
            ball_3=excluded.ball_3,
            ball_4=excluded.ball_4,
            ball_5=excluded.ball_5,
            star_1=excluded.star_1,
            star_2=excluded.star_2
        """, all_draws)
        
        conn.commit()
        conn.close()
        print(f"Successfully upserted {len(all_draws)} records.")
    
    print("Done!")

if __name__ == "__main__":
    main()
