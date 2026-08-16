let currentGame = 'uk';
let chartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    loadData();
    document.getElementById('generate-btn').addEventListener('click', generateSmartTicket);
    document.getElementById('upload-form').addEventListener('submit', handleUpload);
});

async function handleUpload(e) {
    e.preventDefault();
    const fileInput = document.getElementById('csv-file');
    if (!fileInput.files.length) return;
    
    const file = fileInput.files[0];
    const formData = new FormData();
    formData.append('file', file);
    formData.append('game', currentGame);
    
    const statusDiv = document.getElementById('upload-status');
    statusDiv.style.color = '#cbd5e1';
    statusDiv.innerText = 'Syncing data...';
    
    try {
        const response = await fetch('/api/upload-csv', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        if (data.error) {
            statusDiv.style.color = '#ef4444'; // Red
            statusDiv.innerText = 'Error: ' + data.error;
        } else {
            statusDiv.style.color = '#10b981'; // Green
            statusDiv.innerText = data.message;
            fileInput.value = ''; 
            loadData(); // reload charts
        }
    } catch (err) {
        statusDiv.style.color = '#ef4444';
        statusDiv.innerText = 'Upload failed: ' + err.message;
    }
}

function switchGame(game, element) {
    if (currentGame === game) return;
    currentGame = game;
    
    document.querySelectorAll('.switcher-btn').forEach(btn => btn.classList.remove('active'));
    element.classList.add('active');
    
    if (game === 'uk') {
        document.body.className = '';
    } else if (game === 'ie') {
        document.body.className = 'theme-ie';
    } else if (game === 'em') {
        document.body.className = 'theme-em';
    }
    
    document.getElementById('smart-ticket-display').innerHTML = '';
    document.getElementById('smart-ticket-stats').style.display = 'none';
    
    loadData();
}

function loadData() {
    fetchStats();
    fetchRecentDraws();
}

function getApiEndpoint(type) {
    if (currentGame === 'uk') {
        return `/api/${type}`;
    } else if (currentGame === 'ie') {
        return `/api/ie-${type}`;
    } else {
        return `/api/em-${type}`;
    }
}

async function generateSmartTicket() {
    const btn = document.getElementById('generate-btn');
    const display = document.getElementById('smart-ticket-display');
    const stats = document.getElementById('smart-ticket-stats');
    
    btn.disabled = true;
    btn.innerText = 'Calculating Matrix...';
    display.innerHTML = '';
    stats.style.display = 'none';
    
    try {
        const endpoint = getApiEndpoint('generate-smart-ticket');
        const response = await fetch(endpoint);
        const data = await response.json();
        
        if (data.error) {
            alert('Error: ' + data.error);
            btn.disabled = false;
            btn.innerText = 'Generate Smart Ticket';
            return;
        }
        
        const strategy = document.querySelector('input[name="strategy"]:checked').value;
        
        let displayNumbers = data.ticket;
        let displayStars = data.stars || [];
        let tacticalExplanation = '';
        
        if (strategy === 'tactical') {
            let hot = data.stats.hot_included[0];
            let cold = data.stats.cold_included[0];
            let overdue = data.stats.overdue_included[0];
            
            let core = new Set();
            if(hot) core.add(hot);
            if(cold) core.add(cold);
            if(overdue) core.add(overdue);
            
            for (let n of data.ticket) {
                if (core.size >= 3) break;
                core.add(n);
            }
            
            displayNumbers = Array.from(core).sort((a,b) => a-b);
            displayStars = [];
            tacticalExplanation = `<li>⚔️ <strong>Tactical Extraction:</strong> Extracted the 3 absolute core pillars (Hot, Cold, Overdue) from the optimized matrix.</li>`;
        }
        
        displayNumbers.forEach((num, index) => {
            const ball = document.createElement('div');
            ball.className = 'ball';
            ball.style.animationDelay = `${index * 0.15}s`;
            ball.innerText = num;
            display.appendChild(ball);
        });
        
        displayStars.forEach((star, index) => {
            const ball = document.createElement('div');
            ball.className = 'ball star-ball';
            ball.style.animationDelay = `${(displayNumbers.length + index) * 0.15}s`;
            ball.innerText = star;
            display.appendChild(ball);
        });
        
        setTimeout(() => {
            let optimalSum = '130-190';
            if (currentGame === 'ie') optimalSum = '110-165';
            if (currentGame === 'em') optimalSum = '100-155';
            
            stats.innerHTML = `
                <h4 style="margin-bottom: 1rem; color: #cbd5e1; font-size: 1.2rem;">Core Mathematical Profile:</h4>
                <ul style="color: #94a3b8; list-style-type: none; display: grid; gap: 0.5rem; text-align: left; margin-bottom: 1rem;">
                    ${tacticalExplanation}
                    <li>🎯 <strong>Sum:</strong> ${data.stats.sum} <small>(Optimal is ${optimalSum})</small></li>
                    <li>⚖️ <strong>Balance:</strong> ${data.stats.evens} Even / ${data.stats.odds} Odd</li>
                    <li>📈 <strong>High/Low:</strong> ${data.stats.high} High / ${data.stats.low} Low</li>
                    <li>🔥 <strong>Included Hot:</strong> [${data.stats.hot_included.join(', ')}]</li>
                    <li>❄️ <strong>Included Cold:</strong> [${data.stats.cold_included.join(', ')}]</li>
                    <li>⏰ <strong>Included Overdue:</strong> [${data.stats.overdue_included.join(', ')}]</li>
                </ul>
                <h4 style="margin-bottom: 1rem; color: #10b981; font-size: 1.1rem; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 1rem;">Advanced A.I. Matrix Filters:</h4>
                <ul style="color: #94a3b8; list-style-type: none; display: grid; gap: 0.5rem; text-align: left;">
                    <li>🛡️ <strong>Anti-Clone System:</strong> ${data.stats.historical_clone ? 'FAILED' : 'PASSED (Combo never seen in history)'}</li>
                    <li>📊 <strong>Zone Tracking:</strong> Spread across ${data.stats.decades_spread} Decades</li>
                    <li>🔗 <strong>Consecutives Rejection:</strong> ${data.stats.consecutive_pairs} pairs allowed</li>
                    <li>💞 <strong>Companion Balls:</strong> ${data.stats.companion_pairs_included} historically proven pairs found</li>
                    <li>💻 <strong>Monte Carlo Loops:</strong> ${data.stats.attempts.toLocaleString()} combinations rejected</li>
                </ul>
            `;
            stats.style.display = 'block';
            stats.style.animation = 'pulse 1s';
            
            btn.disabled = false;
            btn.innerText = 'Generate Another';
        }, 1000);
        
    } catch (e) {
        console.error(e);
        btn.disabled = false;
        btn.innerText = 'Generate Smart Ticket';
    }
}

async function fetchStats() {
    try {
        const response = await fetch(getApiEndpoint('stats'));
        const data = await response.json();

        if(data.error) {
            console.error(data.error);
            return;
        }

        document.getElementById('total-draws').innerText = data.total_draws.toLocaleString();

        const hotContainer = document.getElementById('hot-numbers');
        hotContainer.innerHTML = '';
        data.hot_numbers.forEach((item, index) => {
            const ball = document.createElement('div');
            ball.className = 'ball';
            ball.style.animationDelay = `${index * 0.1}s`;
            ball.innerText = item.number;
            hotContainer.appendChild(ball);
        });

        const coldContainer = document.getElementById('cold-numbers');
        coldContainer.innerHTML = '';
        data.cold_numbers.forEach((item, index) => {
            const ball = document.createElement('div');
            ball.className = 'ball';
            ball.style.animationDelay = `${index * 0.1}s`;
            ball.innerText = item.number;
            coldContainer.appendChild(ball);
        });

        renderChart(data.main_frequencies);

    } catch (error) {
        console.error('Error fetching stats:', error);
    }
}

async function fetchRecentDraws() {
    try {
        const response = await fetch(getApiEndpoint('recent'));
        const data = await response.json();

        const tbody = document.querySelector('#recent-table tbody');
        tbody.innerHTML = '';

        data.recent_draws.forEach(draw => {
            const tr = document.createElement('tr');
            
            let html = `<td><strong>${draw.draw_date}</strong></td>
                <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_1}</div></td>
                <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_2}</div></td>
                <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_3}</div></td>
                <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_4}</div></td>
                <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_5}</div></td>`;
                
            if (currentGame === 'em') {
                html += `
                    <td><div class="ball star-ball" style="transform:scale(0.8); margin:0;">${draw.star_1}</div></td>
                    <td><div class="ball star-ball" style="transform:scale(0.8); margin:0;">${draw.star_2}</div></td>
                `;
            } else {
                html += `
                    <td><div class="ball" style="transform:scale(0.8); margin:0;">${draw.ball_6}</div></td>
                    <td><div class="ball bonus" style="transform:scale(0.8); margin:0;">${draw.bonus_ball}</div></td>
                `;
            }
            
            tr.innerHTML = html;
            tbody.appendChild(tr);
        });
    } catch(error) {
        console.error('Error fetching recent draws:', error);
    }
}

function renderChart(freqData) {
    const ctx = document.getElementById('mainFreqChart').getContext('2d');
    
    if (chartInstance) {
        chartInstance.destroy();
    }
    
    const labels = freqData.map(item => item.number);
    const dataPoints = freqData.map(item => item.count);

    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    if (currentGame === 'uk') {
        gradient.addColorStop(0, '#3b82f6');
        gradient.addColorStop(1, '#ec4899');
    } else if (currentGame === 'ie') {
        gradient.addColorStop(0, '#10b981');
        gradient.addColorStop(1, '#f59e0b');
    } else {
        gradient.addColorStop(0, '#2563eb');
        gradient.addColorStop(1, '#eab308');
    }

    chartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Times Drawn',
                data: dataPoints,
                backgroundColor: gradient,
                borderRadius: 4,
                borderWidth: 0,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    titleFont: { size: 14, family: 'Inter' },
                    bodyFont: { size: 14, family: 'Inter' },
                    padding: 12,
                    displayColors: false,
                    callbacks: {
                        title: function(context) {
                            return 'Number ' + context[0].label;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)',
                        drawBorder: false,
                    },
                    ticks: {
                        color: '#94a3b8',
                        font: { family: 'Inter' }
                    }
                },
                x: {
                    grid: {
                        display: false,
                        drawBorder: false,
                    },
                    ticks: {
                        color: '#94a3b8',
                        font: { family: 'Inter' },
                        maxRotation: 0,
                        autoSkip: true,
                        maxTicksLimit: 20
                    }
                }
            },
            animation: {
                duration: 1000,
                easing: 'easeOutQuart'
            }
        }
    });
}
