from flask import Flask, request, redirect, url_for, session
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD")
)

conn.autocommit = True
cursor = conn.cursor()

ADMIN_USER = os.getenv("ADMIN_USERNAME")
ADMIN_PASS = os.getenv("ADMIN_PASSWORD")

# ================= LOGIN =================
@app.route('/login', methods=['GET', 'POST'])
def login():

    msg = ""

    if request.method == 'POST':
        if request.form['username'] == ADMIN_USER and request.form['password'] == ADMIN_PASS:
            session['logged_in'] = True
            return redirect(url_for('home'))
        else:
            msg = "Invalid credentials"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Judiciary Enterprise Portal</title>

        <style>

            * {{
                margin:0;
                padding:0;
                box-sizing:border-box;
            }}

            body {{
                font-family:Arial;
                height:100vh;
                display:flex;
                justify-content:center;
                align-items:center;

                background-image:
                    linear-gradient(rgba(0,0,0,0.45), rgba(0,0,0,0.45)),
                    url('/static/images/court.jpg');

                background-size:cover;
                background-position:center;
                background-repeat:no-repeat;
                background-attachment:fixed;
            }}

            .login-container {{
                width:380px;

                background:rgba(255,255,255,0.12);

                backdrop-filter:blur(15px);
                -webkit-backdrop-filter:blur(15px);

                border:1px solid rgba(255,255,255,0.2);

                border-radius:18px;

                padding:40px;

                box-shadow:0 10px 30px rgba(0,0,0,0.4);

                text-align:center;

                color:white;
            }}

            .logo {{
                font-size:50px;
                margin-bottom:10px;
            }}

            h1 {{
                font-size:28px;
                margin-bottom:5px;
            }}

            .subtitle {{
                color:#e2e8f0;
                margin-bottom:30px;
                font-size:14px;
            }}

            input {{
                width:100%;
                padding:14px;

                margin-top:15px;

                border:none;
                border-radius:10px;

                background:rgba(255,255,255,0.18);

                color:white;
                font-size:15px;

                outline:none;
            }}

            input::placeholder {{
                color:rgba(255,255,255,0.75);
            }}

            button {{
                width:100%;
                padding:14px;

                margin-top:20px;

                border:none;
                border-radius:10px;

                background:#2563eb;

                color:white;
                font-size:16px;
                font-weight:bold;

                cursor:pointer;

                transition:0.3s;
            }}

            button:hover {{
                background:#1d4ed8;
                transform:scale(1.02);
            }}

            .error {{
                margin-top:15px;
                color:#ff6b6b;
                font-weight:bold;
            }}

        </style>
    </head>

    <body>

        <div class="login-container">

            <div class="logo">⚖</div>

            <h1>Judiciary Portal</h1>

            <div class="subtitle">
                Enterprise Court Management System
            </div>

            <form method="POST">

                <input
                    type="text"
                    name="username"
                    placeholder="Enter Username"
                    required
                >

                <input
                    type="password"
                    name="password"
                    placeholder="Enter Password"
                    required
                >

                <button type="submit">
                    Login
                </button>

            </form>

            <div class="error">{msg}</div>

        </div>

    </body>
    </html>
    """

# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ================= DASHBOARD =================
@app.route('/', methods=['GET', 'POST'])
def home():

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    # ADD COURT
    if request.method == 'POST' and 'court_name' in request.form:

        cursor.execute("""
            INSERT INTO courts (court_name, location, court_level)
            VALUES (%s, %s, %s)
        """, (
            request.form['court_name'],
            request.form['location'],
            request.form['court_level']
        ))

        conn.commit()
        return redirect(url_for('home') + '?msg=Court+added+successfully!&type=success')

    # ADD CASE
    if request.method == 'POST' and 'case_number' in request.form:

        cursor.execute("""
            INSERT INTO cases (case_number, case_type, status, court_id)
            VALUES (%s, %s, %s, %s)
        """, (
            request.form['case_number'],
            request.form['case_type'],
            request.form['status'],
            request.form['court_id']
        ))

        conn.commit()
        return redirect(url_for('home') + '?msg=Case+added+successfully!&type=success')

    # SEARCH CASE
    search_results = []

    if request.method == 'POST' and 'search_case' in request.form:

        cursor.execute("""
            SELECT cases.case_number,
                   cases.case_type,
                   cases.status,
                   courts.court_name
            FROM cases
            JOIN courts
            ON cases.court_id = courts.court_id
            WHERE cases.case_number ILIKE %s
        """, ('%' + request.form['search_case'] + '%',))

        search_results = cursor.fetchall()

    # STATS
    cursor.execute("SELECT COUNT(*) FROM courts")
    courts_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM cases")
    cases_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM cases WHERE status='Closed'")
    closed_count = cursor.fetchone()[0]

    # Cases by status (for doughnut chart)
    cursor.execute("SELECT status, COUNT(*) FROM cases GROUP BY status")
    status_data = cursor.fetchall()
    status_labels = [row[0] for row in status_data]
    status_counts = [row[1] for row in status_data]

    # Cases by type (for bar chart)
    cursor.execute("SELECT case_type, COUNT(*) FROM cases GROUP BY case_type")
    type_data = cursor.fetchall()
    type_labels = [row[0] for row in type_data]
    type_counts = [row[1] for row in type_data]

    # Recent activity (last 5 cases added)
    cursor.execute("""
        SELECT case_number, case_type, status
        FROM cases
        ORDER BY case_id DESC
        LIMIT 5
    """)
    recent_cases = cursor.fetchall()

    return f"""
    <html>
    <head>

    <style>

        body {{
            margin:0;
            font-family:Arial;
            display:flex;

            background-image:
                linear-gradient(rgba(0,0,0,0.55), rgba(0,0,0,0.55)),
                url('/static/images/dashboard.jpg');

            background-size:cover;
            background-position:center;
            background-repeat:no-repeat;
            background-attachment:fixed;
        }}

        .sidebar {{
            width:250px;
            height:100vh;
            position:fixed;
            background:rgba(15,23,42,0.95);
            color:white;
            padding:20px;
        }}

        .sidebar h2 {{
            margin-bottom:30px;
        }}

        .sidebar a {{
            display:block;
            color:white;
            text-decoration:none;
            padding:14px;
            margin:8px 0;
            border-radius:8px;
            transition:0.3s;
        }}

        .sidebar a:hover {{
            background:#1e293b;
        }}

        .main {{
            margin-left:270px;
            padding:30px;
            width:100%;
        }}

        .topbar {{
            background:rgba(255,255,255,0.15);
            backdrop-filter:blur(10px);
            color:white;
            padding:18px;
            border-radius:14px;
            box-shadow:0 5px 15px rgba(0,0,0,0.2);
            margin-bottom:25px;
        }}

        .cards {{
            display:flex;
            gap:20px;
            margin-bottom:25px;
        }}

        .card {{
            flex:1;
            background:rgba(255,255,255,0.15);
            backdrop-filter:blur(10px);
            color:white;
            padding:25px;
            border-radius:14px;
            box-shadow:0 5px 15px rgba(0,0,0,0.2);
        }}

        .card h2 {{
            margin-top:10px;
            color:#ffffff;
        }}

        .section {{
            background:rgba(255,255,255,0.15);
            backdrop-filter:blur(10px);
            color:white;
            padding:25px;
            border-radius:14px;
            margin-bottom:25px;
            box-shadow:0 5px 15px rgba(0,0,0,0.2);
        }}

        form {{
            margin-top:15px;
        }}

        input {{
            width:220px;
            padding:12px;
            margin:6px;
            border:none;
            border-radius:8px;
            background:rgba(255,255,255,0.18);
            color:white;
        }}

        input::placeholder {{
            color:rgba(255,255,255,0.75);
        }}

        button {{
            padding:12px 20px;
            border:none;
            border-radius:8px;
            background:#2563eb;
            color:white;
            cursor:pointer;
        }}

        button:hover {{
            background:#1d4ed8;
        }}

        table {{
            width:100%;
            border-collapse:collapse;
            margin-top:15px;
            color:white;
        }}

        th {{
            background:#2563eb;
            color:white;
            padding:14px;
            text-align:left;
        }}

        td {{
            padding:14px;
            border-bottom:1px solid rgba(255,255,255,0.2);
            color:white;
            font-weight:bold;
        }}

        tr:hover {{
            background:rgba(255,255,255,0.08);
        }}

        .toast {{
            position:fixed;
            bottom:30px;
            right:30px;
            background:#16a34a;
            color:white;
            padding:16px 24px;
            border-radius:12px;
            font-size:15px;
            font-weight:bold;
            box-shadow:0 5px 20px rgba(0,0,0,0.3);
            opacity:0;
            transition:opacity 0.5s ease;
            z-index:9999;
        }}

        .toast.error {{
            background:#dc2626;
        }}

        .toast.show {{
            opacity:1;
        }}

    </style>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    </head>

    <body>

        <div class="sidebar">

            <h2>⚖ Judiciary</h2>

            <a href="/">Dashboard</a>

            <a href="/courts">Courts</a>

            <a href="/cases">Cases</a>

            <a href="/logout">Logout</a>

        </div>

        <div class="main">

            <div class="topbar">
                <h1>Enterprise Judiciary Dashboard</h1>
                <p>Manage courts and cases professionally.</p>
            </div>

            <div class="cards">

                <div class="card">
                    🏛 Courts
                    <h2>{courts_count}</h2>
                </div>

                <div class="card">
                    📁 Cases
                    <h2>{cases_count}</h2>
                </div>

                <div class="card">
                    ⚖ Closed Cases
                    <h2>{closed_count}</h2>
                </div>

            </div>

            <div class="section">
                <h2>📊 Case Statistics</h2>
                <div style="display:flex; gap:30px; flex-wrap:wrap;">

                    <div style="flex:1; min-width:280px;">
                        <h3 style="margin-bottom:10px;">Cases by Status</h3>
                        <canvas id="statusChart"></canvas>
                    </div>

                    <div style="flex:1; min-width:280px;">
                        <h3 style="margin-bottom:10px;">Cases by Type</h3>
                        <canvas id="typeChart"></canvas>
                    </div>

                </div>
            </div>

            <div class="section">
                <h2>🕐 Recent Activity</h2>
                <table>
                    <tr>
                        <th>Case #</th>
                        <th>Type</th>
                        <th>Status</th>
                    </tr>
                    {''.join(f"""
                    <tr>
                        <td>{r[0]}</td>
                        <td>{r[1]}</td>
                        <td>{r[2]}</td>
                    </tr>
                    """ for r in recent_cases)}
                </table>
            </div>

            <div class="section">

                <h2>Add Court</h2>

                <form method="POST">

                    <input
                        name="court_name"
                        placeholder="Court Name"
                        required
                    >

                    <input
                        name="location"
                        placeholder="Location"
                        required
                    >

                    <input
                        name="court_level"
                        placeholder="Court Level"
                        required
                    >

                    <button>Add Court</button>

                </form>

            </div>

            <div class="section">

                <h2>Add Case</h2>

                <form method="POST">

                    <input
                        name="case_number"
                        placeholder="Case Number"
                        required
                    >

                    <input
                        name="case_type"
                        placeholder="Case Type"
                        required
                    >

                    <input
                        name="status"
                        placeholder="Status"
                        required
                    >

                    <input
                        name="court_id"
                        placeholder="Court ID"
                        required
                    >

                    <button>Add Case</button>

                </form>

            </div>

            <div class="section">

                <h2>Search Case</h2>

                <form method="POST">

                    <input
                        name="search_case"
                        placeholder="Enter Case Number"
                        required
                    >

                    <button>Search</button>

                </form>

                <table>

                    <tr>
                        <th>Case #</th>
                        <th>Type</th>
                        <th>Status</th>
                        <th>Court</th>
                    </tr>

                    {''.join(f"""
                    <tr>
                        <td>{c[0]}</td>
                        <td>{c[1]}</td>
                        <td>{c[2]}</td>
                        <td>{c[3]}</td>
                    </tr>
                    """ for c in search_results)}

                </table>

            </div>

        </div>

        <div class="toast" id="toast"></div>

        <script>
            const params = new URLSearchParams(window.location.search);
            const msg = params.get('msg');
            const type = params.get('type');

            if (msg) {{
                const toast = document.getElementById('toast');
                toast.innerText = msg;
                if (type === 'error') toast.classList.add('error');
                toast.classList.add('show');
                setTimeout(() => {{ toast.classList.remove('show'); }}, 3000);
            }}
        </script>

        <script>
            new Chart(document.getElementById('statusChart'), {{
                type: 'doughnut',
                data: {{
                    labels: {status_labels},
                    datasets: [{{
                        data: {status_counts},
                        backgroundColor: ['#2563eb','#16a34a','#dc2626','#f59e0b']
                    }}]
                }},
                options: {{
                    plugins: {{
                        legend: {{ labels: {{ color: 'white' }} }}
                    }}
                }}
            }});

            new Chart(document.getElementById('typeChart'), {{
                type: 'bar',
                data: {{
                    labels: {type_labels},
                    datasets: [{{
                        label: 'Cases',
                        data: {type_counts},
                        backgroundColor: '#2563eb'
                    }}]
                }},
                options: {{
                    scales: {{
                        x: {{ ticks: {{ color: 'white' }} }},
                        y: {{ ticks: {{ color: 'white' }}, beginAtZero: true }}
                    }},
                    plugins: {{
                        legend: {{ labels: {{ color: 'white' }} }}
                    }}
                }}
            }});
        </script>

    </body>
    </html>
    """

# ================= COURTS =================
@app.route('/courts')
def courts():

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    cursor.execute("SELECT * FROM courts")
    data = cursor.fetchall()

    return f"""
    <html>
    <head>

    <style>

        body {{
            margin:0;
            font-family:Arial;

            background-image:
                linear-gradient(rgba(0,0,0,0.65), rgba(0,0,0,0.65)),
                url('/static/images/courts.jpg');

            background-size:cover;
            background-position:center;
            background-repeat:no-repeat;
            background-attachment:fixed;
        }}

        .sidebar {{
            width:250px;
            height:100vh;
            position:fixed;
            background:#0f172a;
            color:white;
            padding:20px;
        }}

        .sidebar h2 {{
            margin-bottom:30px;
        }}

        .sidebar a {{
            display:block;
            color:white;
            text-decoration:none;
            padding:14px;
            margin:8px 0;
            border-radius:8px;
        }}

        .sidebar a:hover {{
            background:#1e293b;
        }}

        .main {{
            margin-left:270px;
            padding:30px;
        }}

        .table-box {{
            background:rgba(255,255,255,0.12);
            backdrop-filter:blur(10px);
            padding:20px;
            border-radius:14px;
            box-shadow:0 5px 15px rgba(0,0,0,0.2);
        }}

        h1 {{
            color:white;
        }}

        table {{
            width:100%;
            border-collapse:collapse;
            color:white;
        }}

        th {{
            background:#2563eb;
            color:white;
            padding:14px;
            text-align:left;
        }}

        td {{
            padding:14px;
            border-bottom:1px solid rgba(255,255,255,0.2);
            color:white;
            font-weight:bold;
        }}

        tr:hover {{
            background:rgba(255,255,255,0.08);
        }}

        .toast {{
            position:fixed;
            bottom:30px;
            right:30px;
            background:#16a34a;
            color:white;
            padding:16px 24px;
            border-radius:12px;
            font-size:15px;
            font-weight:bold;
            box-shadow:0 5px 20px rgba(0,0,0,0.3);
            opacity:0;
            transition:opacity 0.5s ease;
            z-index:9999;
        }}

        .toast.show {{
            opacity:1;
        }}

    </style>

    </head>

    <body>

        <div class="sidebar">

            <h2>⚖ Judiciary</h2>

            <a href="/">Dashboard</a>

            <a href="/courts">Courts</a>

            <a href="/cases">Cases</a>

            <a href="/logout">Logout</a>

        </div>

        <div class="main">

            <div class="table-box">

                <h1>Courts Registry</h1>

                <table>

                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Location</th>
                        <th>Level</th>
                        <th>Actions</th>
                    </tr>

                    {''.join(f"""
                    <tr>
                        <td>{c[0]}</td>
                        <td>{c[1]}</td>
                        <td>{c[2]}</td>
                        <td>{c[3]}</td>
                        <td>
                            <a href="/edit_court/{c[0]}" style="background:#2563eb;color:white;padding:7px 14px;border-radius:6px;text-decoration:none;margin-right:6px;"> Edit</a>
                            <a href="/delete_court/{c[0]}" style="background:#dc2626;color:white;padding:7px 14px;border-radius:6px;text-decoration:none;" onclick="return confirm('Delete this court?')"> Delete</a>
                        </td>
                    </tr>
                    """ for c in data)}

                </table>

            </div>

        </div>

        <div class="toast" id="toast"></div>

        <script>
            const params = new URLSearchParams(window.location.search);
            const msg = params.get('msg');
            if (msg) {{
                const toast = document.getElementById('toast');
                toast.innerText = msg;
                toast.classList.add('show');
                setTimeout(() => {{ toast.classList.remove('show'); }}, 3000);
            }}
        </script>

    </body>
    </html>
    """

# ================= CASES =================
@app.route('/cases')
def cases():

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    cursor.execute("""
        SELECT cases.case_id,
               cases.case_number,
               cases.case_type,
               cases.status,
               courts.court_name
        FROM cases
        JOIN courts
        ON cases.court_id = courts.court_id
    """)

    data = cursor.fetchall()

    return f"""
    <html>
    <head>

    <style>

        body {{
            margin:0;
            font-family:Arial;

            background-image:
                linear-gradient(rgba(0,0,0,0.65), rgba(0,0,0,0.65)),
                url('/static/images/cases.jpg');

            background-size:cover;
            background-position:center;
            background-repeat:no-repeat;
            background-attachment:fixed;
        }}

        .sidebar {{
            width:250px;
            height:100vh;
            position:fixed;
            background:#0f172a;
            color:white;
            padding:20px;
        }}

        .sidebar h2 {{
            margin-bottom:30px;
        }}

        .sidebar a {{
            display:block;
            color:white;
            text-decoration:none;
            padding:14px;
            margin:8px 0;
            border-radius:8px;
        }}

        .sidebar a:hover {{
            background:#1e293b;
        }}

        .main {{
            margin-left:270px;
            padding:30px;
        }}

        .table-box {{
            background:rgba(255,255,255,0.12);
            backdrop-filter:blur(10px);
            padding:20px;
            border-radius:14px;
            box-shadow:0 5px 15px rgba(0,0,0,0.2);
        }}

        h1 {{
            color:white;
        }}

        table {{
            width:100%;
            border-collapse:collapse;
            color:white;
        }}

        th {{
            background:#16a34a;
            color:white;
            padding:14px;
            text-align:left;
        }}

        td {{
            padding:14px;
            border-bottom:1px solid rgba(255,255,255,0.2);
            color:white;
            font-weight:bold;
        }}

        tr:hover {{
            background:rgba(255,255,255,0.08);
        }}

        .toast {{
            position:fixed;
            bottom:30px;
            right:30px;
            background:#16a34a;
            color:white;
            padding:16px 24px;
            border-radius:12px;
            font-size:15px;
            font-weight:bold;
            box-shadow:0 5px 20px rgba(0,0,0,0.3);
            opacity:0;
            transition:opacity 0.5s ease;
            z-index:9999;
        }}

        .toast.show {{
            opacity:1;
        }}

    </style>

    </head>

    <body>

        <div class="sidebar">

            <h2>⚖ Judiciary</h2>

            <a href="/">Dashboard</a>

            <a href="/courts">Courts</a>

            <a href="/cases">Cases</a>

            <a href="/logout">Logout</a>

        </div>

        <div class="main">

            <div class="table-box">

                <h1>Case Management</h1>

                <table>

                    <tr>
                        <th>Case #</th>
                        <th>Type</th>
                        <th>Status</th>
                        <th>Court</th>
                        <th>Actions</th>
                    </tr>

                    {''.join(f"""
                    <tr>
                        <td>{c[1]}</td>
                        <td>{c[2]}</td>
                        <td>{c[3]}</td>
                        <td>{c[4]}</td>
                        <td>
                            <a href="/edit_case/{c[0]}" style="background:#2563eb;color:white;padding:7px 14px;border-radius:6px;text-decoration:none;margin-right:6px;"> Edit</a>
                            <a href="/delete_case/{c[0]}" style="background:#dc2626;color:white;padding:7px 14px;border-radius:6px;text-decoration:none;" onclick="return confirm('Delete this case?')"> Delete</a>
                        </td>
                    </tr>
                    """ for c in data)}

                </table>

            </div>

        </div>

        <div class="toast" id="toast"></div>

        <script>
            const params = new URLSearchParams(window.location.search);
            const msg = params.get('msg');
            if (msg) {{
                const toast = document.getElementById('toast');
                toast.innerText = msg;
                toast.classList.add('show');
                setTimeout(() => {{ toast.classList.remove('show'); }}, 3000);
            }}
        </script>

    </body>
    </html>
    """
# ================= EDIT COURT =================
@app.route('/edit_court/<int:court_id>', methods=['GET', 'POST'])
def edit_court(court_id):

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    if request.method == 'POST':
        cursor.execute("""
            UPDATE courts
            SET court_name=%s, location=%s, court_level=%s
            WHERE court_id=%s
        """, (
            request.form['court_name'],
            request.form['location'],
            request.form['court_level'],
            court_id
        ))
        conn.commit()
        return redirect(url_for('courts'))

    cursor.execute("SELECT * FROM courts WHERE court_id=%s", (court_id,))
    court = cursor.fetchone()

    return f"""
    <html>
    <head>
    <style>
        body {{
            margin:0;
            font-family:Arial;
            display:flex;
            justify-content:center;
            align-items:center;
            height:100vh;
            background-image:
                linear-gradient(rgba(0,0,0,0.55), rgba(0,0,0,0.55)),
                url('/static/images/dashboard.jpg');
            background-size:cover;
            background-position:center;
        }}
        .box {{
            background:rgba(255,255,255,0.12);
            backdrop-filter:blur(15px);
            border-radius:18px;
            padding:40px;
            width:400px;
            color:white;
        }}
        h2 {{ margin-bottom:20px; }}
        input {{
            width:100%;
            padding:12px;
            margin:8px 0;
            border:none;
            border-radius:8px;
            background:rgba(255,255,255,0.18);
            color:white;
            font-size:15px;
        }}
        input::placeholder {{ color:rgba(255,255,255,0.75); }}
        button {{
            width:100%;
            padding:13px;
            margin-top:15px;
            border:none;
            border-radius:8px;
            background:#2563eb;
            color:white;
            font-size:16px;
            cursor:pointer;
        }}
        button:hover {{ background:#1d4ed8; }}
        a {{
            display:block;
            text-align:center;
            margin-top:15px;
            color:#93c5fd;
            text-decoration:none;
        }}
    </style>
    </head>
    <body>
        <div class="box">
            <h2> Edit Court</h2>
            <form method="POST">
                <input name="court_name" value="{court[1]}" required>
                <input name="location" value="{court[2]}" required>
                <input name="court_level" value="{court[3]}" required>
                <button>Save Changes</button>
            </form>
            <a href="/courts">← Cancel</a>
        </div>
    </body>
    </html>
    """

# ================= DELETE COURT =================
@app.route('/delete_court/<int:court_id>')
def delete_court(court_id):

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    cursor.execute("DELETE FROM courts WHERE court_id=%s", (court_id,))
    conn.commit()
    return redirect(url_for('courts'))
# ================= EDIT CASE =================
@app.route('/edit_case/<int:case_id>', methods=['GET', 'POST'])
def edit_case(case_id):

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    if request.method == 'POST':
        cursor.execute("""
            UPDATE cases
            SET case_number=%s, case_type=%s, status=%s, court_id=%s
            WHERE case_id=%s
        """, (
            request.form['case_number'],
            request.form['case_type'],
            request.form['status'],
            request.form['court_id'],
            case_id
        ))
        conn.commit()
        return redirect(url_for('cases'))

    cursor.execute("SELECT * FROM cases WHERE case_id=%s", (case_id,))
    case = cursor.fetchone()

    # Get all courts for the dropdown
    cursor.execute("SELECT court_id, court_name FROM courts")
    all_courts = cursor.fetchall()

    return f"""
    <html>
    <head>
    <style>
        body {{
            margin:0;
            font-family:Arial;
            display:flex;
            justify-content:center;
            align-items:center;
            height:100vh;
            background-image:
                linear-gradient(rgba(0,0,0,0.55), rgba(0,0,0,0.55)),
                url('/static/images/dashboard.jpg');
            background-size:cover;
            background-position:center;
        }}
        .box {{
            background:rgba(255,255,255,0.12);
            backdrop-filter:blur(15px);
            border-radius:18px;
            padding:40px;
            width:400px;
            color:white;
        }}
        h2 {{ margin-bottom:20px; }}
        input, select {{
            width:100%;
            padding:12px;
            margin:8px 0;
            border:none;
            border-radius:8px;
            background:rgba(255,255,255,0.18);
            color:white;
            font-size:15px;
        }}
        input::placeholder {{ color:rgba(255,255,255,0.75); }}
        select option {{ background:#1e293b; color:white; }}
        button {{
            width:100%;
            padding:13px;
            margin-top:15px;
            border:none;
            border-radius:8px;
            background:#2563eb;
            color:white;
            font-size:16px;
            cursor:pointer;
        }}
        button:hover {{ background:#1d4ed8; }}
        a {{
            display:block;
            text-align:center;
            margin-top:15px;
            color:#93c5fd;
            text-decoration:none;
        }}
    </style>
    </head>
    <body>
        <div class="box">
            <h2> Edit Case</h2>
            <form method="POST">
                <input name="case_number" value="{case[1]}" placeholder="Case Number" required>
                <input name="case_type" value="{case[2]}" placeholder="Case Type" required>
                <input name="status" value="{case[3]}" placeholder="Status" required>
                <select name="court_id">
                    {''.join(f'<option value="{ct[0]}" {"selected" if ct[0]==case[4] else ""}>{ct[1]}</option>' for ct in all_courts)}
                </select>
                <button>Save Changes</button>
            </form>
            <a href="/cases">← Cancel</a>
        </div>
    </body>
    </html>
    """

# ================= DELETE CASE =================
@app.route('/delete_case/<int:case_id>')
def delete_case(case_id):

    if not session.get('logged_in'):
        return redirect(url_for('login'))

    cursor.execute("DELETE FROM cases WHERE case_id=%s", (case_id,))
    conn.commit()
    return redirect(url_for('cases'))
if __name__ == '__main__':
    app.run(debug=True)

