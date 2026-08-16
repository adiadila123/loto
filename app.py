from fastapi import FastAPI, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import sqlite3
import pandas as pd
import os
import random
import itertools
import collections
import io

app = FastAPI()

DB_PATH = "lotto.db"

# Mount the static directory
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    return FileResponse("static/index.html")

# --- CORE A.I. GENERATOR ---
def generate_optimized_ticket(table_name, max_ball, min_sum, max_sum):
    conn = sqlite3.connect(DB_PATH)
    try:
        query = f"SELECT draw_date, ball_1, ball_2, ball_3, ball_4, ball_5, ball_6 FROM {table_name} ORDER BY draw_date DESC"
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    if df.empty:
        return {"error": "No data found"}
        
    main_balls_series = pd.concat([df['ball_1'], df['ball_2'], df['ball_3'], df['ball_4'], df['ball_5'], df['ball_6']])
    freq = main_balls_series.value_counts()
    
    hot_numbers = set(freq.head(15).index.tolist())
    cold_numbers = set(freq.tail(15).index.tolist())
    
    past_draws = set()
    pair_counts = collections.Counter()
    last_seen = {}
    
    for idx, row in df.iterrows():
        balls = sorted([row['ball_1'], row['ball_2'], row['ball_3'], row['ball_4'], row['ball_5'], row['ball_6']])
        past_draws.add(tuple(balls))
        
        for pair in itertools.combinations(balls, 2):
            pair_counts[pair] += 1
            
        for b in balls:
            if b not in last_seen:
                last_seen[b] = idx
                
    for i in range(1, max_ball + 1):
        if i not in last_seen:
            last_seen[i] = float('inf')
            
    sorted_overdue = sorted(last_seen.items(), key=lambda item: item[1], reverse=True)
    overdue_numbers = set([x[0] for x in sorted_overdue[:15]])
    
    # Top 50 most frequent pairs historically
    top_pairs = set(p for p, c in pair_counts.most_common(50))
    
    attempts = 0
    max_attempts = 250000 
    
    while attempts < max_attempts:
        combo = sorted(random.sample(range(1, max_ball + 1), 6))
        combo_set = set(combo)
        
        # 3. Clone Check (Historical Clash)
        if tuple(combo) in past_draws:
            attempts += 1
            continue
            
        # Sum Filter
        c_sum = sum(combo)
        if not (min_sum <= c_sum <= max_sum):
            attempts += 1
            continue
            
        # Balance Even/Odd
        even_count = sum(1 for x in combo if x % 2 == 0)
        if even_count not in [2, 3, 4]:
            attempts += 1
            continue
            
        # Balance High/Low
        half_point = max_ball // 2
        high_count = sum(1 for x in combo if x > half_point)
        if high_count not in [2, 3, 4]:
            attempts += 1
            continue
            
        # Hot/Cold/Overdue Mix
        hot_inc = combo_set & hot_numbers
        if len(hot_inc) < 1:
            attempts += 1
            continue
            
        cold_inc = combo_set & cold_numbers
        if len(cold_inc) < 1:
            attempts += 1
            continue
            
        overdue_inc = combo_set & overdue_numbers
        if len(overdue_inc) < 1:
            attempts += 1
            continue
            
        # 1. Consecutive Filter (No 3-in-a-row, Max 1 pair)
        consecutives = 0
        three_in_a_row = False
        for i in range(5):
            if combo[i] + 1 == combo[i+1]:
                consecutives += 1
            if i < 4 and combo[i] + 1 == combo[i+1] and combo[i] + 2 == combo[i+2]:
                three_in_a_row = True
                break
                
        if three_in_a_row or consecutives > 1:
            attempts += 1
            continue
            
        # 2. Decade Distribution (Zone Tracking)
        decades = set(x // 10 for x in combo)
        if len(decades) < 3:
            attempts += 1
            continue
            
        # 4. Companion Balls Check
        combo_pairs = set(itertools.combinations(combo, 2))
        matching_pairs = combo_pairs & top_pairs
        if not matching_pairs:
            attempts += 1
            continue
            
        # Passed all 8 filters!
        return {
            "ticket": combo,
            "stats": {
                "sum": c_sum,
                "evens": even_count,
                "odds": 6 - even_count,
                "high": high_count,
                "low": 6 - high_count,
                "hot_included": list(hot_inc),
                "cold_included": list(cold_inc),
                "overdue_included": list(overdue_inc),
                "attempts": attempts,
                "decades_spread": len(decades),
                "consecutive_pairs": consecutives,
                "historical_clone": False,
                "companion_pairs_included": len(matching_pairs)
            }
        }
        
    return {"error": f"Could not generate a perfect ticket after {max_attempts} attempts. Filters are too tight this cycle. Try again."}

def get_stats_generic(table_name):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT ball_1, ball_2, ball_3, ball_4, ball_5, ball_6, bonus_ball FROM {table_name}"
    try:
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    if df.empty:
        return {"error": "No data found"}
        
    main_balls = pd.concat([df['ball_1'], df['ball_2'], df['ball_3'], df['ball_4'], df['ball_5'], df['ball_6']])
    main_freq = main_balls.value_counts().reset_index()
    main_freq.columns = ['number', 'count']
    main_freq = main_freq.sort_values('number')
    
    bonus_freq = df['bonus_ball'].value_counts().reset_index()
    bonus_freq.columns = ['number', 'count']
    bonus_freq = bonus_freq.sort_values('number')
    
    sorted_by_count = main_freq.sort_values('count', ascending=False)
    hot_numbers = sorted_by_count.head(6).to_dict('records')
    cold_numbers = sorted_by_count.tail(6).to_dict('records')
    
    return {
        "main_frequencies": main_freq.to_dict('records'),
        "bonus_frequencies": bonus_freq.to_dict('records'),
        "hot_numbers": hot_numbers,
        "cold_numbers": cold_numbers,
        "total_draws": len(df)
    }

def get_recent_generic(table_name):
    conn = sqlite3.connect(DB_PATH)
    try:
        query = f"SELECT * FROM {table_name} ORDER BY draw_date DESC LIMIT 5"
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    return {"recent_draws": df.to_dict('records')}

# --- DATA UPLOAD ENDPOINT ---
@app.post("/api/upload-csv")
async def upload_csv(game: str = Form(...), file: UploadFile = File(...)):
    if game not in ['uk', 'ie', 'em']:
        return {"error": "Invalid game"}
        
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        date_col = None
        for col in df.columns:
            if 'date' in col.lower() or 'draw' in col.lower():
                date_col = col
                break
                
        if not date_col:
            date_col = df.columns[0]
            
        df['parsed_date'] = pd.to_datetime(df[date_col], dayfirst=True, errors='coerce')
        df = df.dropna(subset=['parsed_date'])
        df['draw_date'] = df['parsed_date'].dt.strftime('%Y-%m-%d')
        
        num_cols = df.select_dtypes(include=['number']).columns.tolist()
        if len(num_cols) < 7:
            return {"error": f"Fișierul nu conține suficiente coloane cu numere. Am găsit {len(num_cols)}, avem nevoie de 7."}
            
        ball_cols = num_cols[:7]
        
        records = []
        for _, row in df.iterrows():
            records.append((
                row['draw_date'],
                int(row[ball_cols[0]]),
                int(row[ball_cols[1]]),
                int(row[ball_cols[2]]),
                int(row[ball_cols[3]]),
                int(row[ball_cols[4]]),
                int(row[ball_cols[5]]),
                int(row[ball_cols[6]])
            ))
            
        if game == 'uk':
            table_name = "uk_lotto_draws"
        elif game == 'ie':
            table_name = "ie_lotto_draws"
        else:
            table_name = "euromillions_draws"
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute(f"SELECT COUNT(*) FROM {table_name}")
        count_before = c.fetchone()[0]
        
        if game in ['uk', 'ie']:
            query = f"""
                INSERT INTO {table_name} 
                (draw_date, ball_1, ball_2, ball_3, ball_4, ball_5, ball_6, bonus_ball)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(draw_date) DO NOTHING
            """
        else:
            query = f"""
                INSERT INTO {table_name} 
                (draw_date, ball_1, ball_2, ball_3, ball_4, ball_5, star_1, star_2)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(draw_date) DO NOTHING
            """
            
        c.executemany(query, records)
        conn.commit()
        
        c.execute(f"SELECT COUNT(*) FROM {table_name}")
        count_after = c.fetchone()[0]
        inserted = count_after - count_before
        
        conn.close()
        
        return {"success": True, "message": f"Sincronizare completă! Am adăugat {inserted} extrageri noi."}
        
    except Exception as e:
        return {"error": str(e)}

# --- UK LOTTO ENDPOINTS ---
@app.get("/api/stats")
def get_stats():
    return get_stats_generic("uk_lotto_draws")

@app.get("/api/recent")
def get_recent():
    return get_recent_generic("uk_lotto_draws")

@app.get("/api/generate-smart-ticket")
def generate_smart_ticket():
    return generate_optimized_ticket("uk_lotto_draws", 59, 130, 190)

# --- IRISH LOTTO ENDPOINTS ---
@app.get("/api/ie-stats")
def get_ie_stats():
    return get_stats_generic("ie_lotto_draws")

@app.get("/api/ie-recent")
def get_ie_recent():
    return get_recent_generic("ie_lotto_draws")

@app.get("/api/ie-generate-smart-ticket")
def generate_ie_smart_ticket():
    return generate_optimized_ticket("ie_lotto_draws", 47, 110, 165)
    
# --- EUROMILLIONS ENDPOINTS ---
@app.get("/api/em-stats")
def get_em_stats():
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT ball_1, ball_2, ball_3, ball_4, ball_5, star_1, star_2 FROM euromillions_draws"
    try:
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    if df.empty:
        return {"error": "No data found"}
        
    main_balls = pd.concat([df['ball_1'], df['ball_2'], df['ball_3'], df['ball_4'], df['ball_5']])
    main_freq = main_balls.value_counts().reset_index()
    main_freq.columns = ['number', 'count']
    main_freq = main_freq.sort_values('number')
    
    star_balls = pd.concat([df['star_1'], df['star_2']])
    star_freq = star_balls.value_counts().reset_index()
    star_freq.columns = ['number', 'count']
    star_freq = star_freq.sort_values('number')
    
    sorted_by_count = main_freq.sort_values('count', ascending=False)
    hot_numbers = sorted_by_count.head(5).to_dict('records')
    cold_numbers = sorted_by_count.tail(5).to_dict('records')
    
    return {
        "main_frequencies": main_freq.to_dict('records'),
        "star_frequencies": star_freq.to_dict('records'),
        "hot_numbers": hot_numbers,
        "cold_numbers": cold_numbers,
        "total_draws": len(df)
    }

@app.get("/api/em-recent")
def get_em_recent():
    conn = sqlite3.connect(DB_PATH)
    try:
        query = "SELECT * FROM euromillions_draws ORDER BY draw_date DESC LIMIT 5"
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    return {"recent_draws": df.to_dict('records')}

@app.get("/api/em-generate-smart-ticket")
def generate_em_smart_ticket():
    # Similar to generic, but 5 balls from 1-50, plus 2 stars from 1-12
    conn = sqlite3.connect(DB_PATH)
    try:
        query = "SELECT draw_date, ball_1, ball_2, ball_3, ball_4, ball_5, star_1, star_2 FROM euromillions_draws ORDER BY draw_date DESC"
        df = pd.read_sql_query(query, conn)
    except Exception:
        conn.close()
        return {"error": "Table not found"}
    conn.close()
    
    if df.empty:
        return {"error": "No data found"}
        
    main_balls_series = pd.concat([df['ball_1'], df['ball_2'], df['ball_3'], df['ball_4'], df['ball_5']])
    freq = main_balls_series.value_counts()
    
    star_balls_series = pd.concat([df['star_1'], df['star_2']])
    star_freq = star_balls_series.value_counts()
    
    hot_numbers = set(freq.head(12).index.tolist())
    cold_numbers = set(freq.tail(12).index.tolist())
    
    past_draws = set()
    pair_counts = collections.Counter()
    last_seen = {}
    
    for idx, row in df.iterrows():
        balls = sorted([row['ball_1'], row['ball_2'], row['ball_3'], row['ball_4'], row['ball_5']])
        past_draws.add(tuple(balls))
        
        for pair in itertools.combinations(balls, 2):
            pair_counts[pair] += 1
            
        for b in balls:
            if b not in last_seen:
                last_seen[b] = idx
                
    for i in range(1, 51):
        if i not in last_seen:
            last_seen[i] = float('inf')
            
    sorted_overdue = sorted(last_seen.items(), key=lambda item: item[1], reverse=True)
    overdue_numbers = set([x[0] for x in sorted_overdue[:12]])
    
    top_pairs = set(p for p, c in pair_counts.most_common(50))
    
    attempts = 0
    max_attempts = 250000
    
    # 5/50 Sum average is 5 * 25.5 = 127.5
    min_sum = 100
    max_sum = 155
    max_ball = 50
    
    final_main_combo = None
    final_stats = None
    
    while attempts < max_attempts:
        combo = sorted(random.sample(range(1, max_ball + 1), 5))
        combo_set = set(combo)
        
        if tuple(combo) in past_draws:
            attempts += 1
            continue
            
        c_sum = sum(combo)
        if not (min_sum <= c_sum <= max_sum):
            attempts += 1
            continue
            
        even_count = sum(1 for x in combo if x % 2 == 0)
        if even_count not in [2, 3]:
            attempts += 1
            continue
            
        half_point = max_ball // 2
        high_count = sum(1 for x in combo if x > half_point)
        if high_count not in [2, 3]:
            attempts += 1
            continue
            
        hot_inc = combo_set & hot_numbers
        if len(hot_inc) < 1:
            attempts += 1
            continue
            
        cold_inc = combo_set & cold_numbers
        if len(cold_inc) < 1:
            attempts += 1
            continue
            
        overdue_inc = combo_set & overdue_numbers
        if len(overdue_inc) < 1:
            attempts += 1
            continue
            
        consecutives = 0
        three_in_a_row = False
        for i in range(4):
            if combo[i] + 1 == combo[i+1]:
                consecutives += 1
            if i < 3 and combo[i] + 1 == combo[i+1] and combo[i] + 2 == combo[i+2]:
                three_in_a_row = True
                break
                
        if three_in_a_row or consecutives > 1:
            attempts += 1
            continue
            
        decades = set(x // 10 for x in combo)
        if len(decades) < 3:
            attempts += 1
            continue
            
        combo_pairs = set(itertools.combinations(combo, 2))
        matching_pairs = combo_pairs & top_pairs
        if not matching_pairs:
            attempts += 1
            continue
            
        final_main_combo = combo
        final_stats = {
            "sum": c_sum,
            "evens": even_count,
            "odds": 5 - even_count,
            "high": high_count,
            "low": 5 - high_count,
            "hot_included": list(hot_inc),
            "cold_included": list(cold_inc),
            "overdue_included": list(overdue_inc),
            "attempts": attempts,
            "decades_spread": len(decades),
            "consecutive_pairs": consecutives,
            "historical_clone": False,
            "companion_pairs_included": len(matching_pairs)
        }
        break
        
    if not final_main_combo:
        return {"error": f"Could not generate a perfect EuroMillions ticket after {max_attempts} attempts. Try again."}
        
    # Generate 2 stars (one hot, one random/overdue)
    hot_stars = star_freq.head(3).index.tolist()
    cold_stars = star_freq.tail(3).index.tolist()
    
    star_1 = random.choice(hot_stars)
    star_2 = random.choice([s for s in range(1, 13) if s != star_1])
    stars = sorted([int(star_1), int(star_2)])
    
    return {
        "ticket": final_main_combo,
        "stars": stars,
        "stats": final_stats
    }
