CREATE TABLE IF NOT EXISTS uk_lotto_draws (
    draw_date DATE PRIMARY KEY,
    draw_number INTEGER,
    ball_1 INTEGER NOT NULL,
    ball_2 INTEGER NOT NULL,
    ball_3 INTEGER NOT NULL,
    ball_4 INTEGER NOT NULL,
    ball_5 INTEGER NOT NULL,
    ball_6 INTEGER NOT NULL,
    bonus_ball INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS ie_lotto_draws (
    draw_date DATE PRIMARY KEY,
    ball_1 INTEGER,
    ball_2 INTEGER,
    ball_3 INTEGER,
    ball_4 INTEGER,
    ball_5 INTEGER,
    ball_6 INTEGER,
    bonus_ball INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS euromillions_draws (
    draw_date DATE PRIMARY KEY,
    ball_1 INTEGER,
    ball_2 INTEGER,
    ball_3 INTEGER,
    ball_4 INTEGER,
    ball_5 INTEGER,
    star_1 INTEGER,
    star_2 INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
