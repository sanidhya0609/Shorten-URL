import sqlite3
import random
import string
import os
from flask import Flask, render_template, request, redirect, url_for, flash, abort

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_super_secret_key_here' # For flash messages
DATABASE = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DATABASE):
        with app.app_context():
            db = get_db_connection()
            with app.open_resource('schema.sql', mode='r') as f:
                db.cursor().executescript(f.read())
            db.commit()

init_db()

def generate_short_id(num_of_chars=6):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=num_of_chars))

@app.route('/', methods=('GET', 'POST'))
def index():
    if request.method == 'POST':
        original_url = request.form['url']

        if not original_url:
            flash('The URL is required!', 'error')
            return redirect(url_for('index'))
        
        # Simple validation
        if not original_url.startswith(('http://', 'https://')):
             original_url = 'https://' + original_url

        conn = get_db_connection()
        # Check if the URL already exists
        exist_url = conn.execute('SELECT short_code FROM urls WHERE original_url = ?', (original_url,)).fetchone()
        
        if exist_url:
            short_id = exist_url['short_code']
            conn.close()
            return render_template('result.html', short_url=request.host_url + short_id, original_url=original_url)

        # Generate a unique short code
        short_id = generate_short_id()
        while conn.execute('SELECT id FROM urls WHERE short_code = ?', (short_id,)).fetchone() is not None:
             short_id = generate_short_id()
             
        conn.execute('INSERT INTO urls (original_url, short_code) VALUES (?, ?)',
                     (original_url, short_id))
        conn.commit()
        conn.close()

        short_url = request.host_url + short_id
        return render_template('result.html', short_url=short_url, original_url=original_url)

    return render_template('index.html')


@app.route('/<short_id>')
def redirect_to_url(short_id):
    conn = get_db_connection()
    url_data = conn.execute('SELECT original_url, clicks FROM urls WHERE short_code = ?', (short_id,)).fetchone()
    
    if url_data:
        # Increment clicks
        conn.execute('UPDATE urls SET clicks = ? WHERE short_code = ?', (url_data['clicks'] + 1, short_id))
        conn.commit()
        conn.close()
        return redirect(url_data['original_url'])
    else:
        conn.close()
        return render_template('404.html'), 404

@app.route('/stats/<short_id>')
def stats(short_id):
     conn = get_db_connection()
     url_data = conn.execute('SELECT original_url, clicks, created FROM urls WHERE short_code = ?', (short_id,)).fetchone()
     conn.close()

     if url_data:
          return render_template('stats.html', url_data=url_data, short_id=short_id)
     return render_template('404.html'), 404
     
if __name__ == '__main__':
    app.run(debug=True)
