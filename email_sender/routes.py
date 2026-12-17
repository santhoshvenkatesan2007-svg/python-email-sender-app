from flask import Blueprint, render_template, request, flash, redirect, url_for, send_file
import psycopg2
from dotenv import load_dotenv
import os
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from io import BytesIO
from contextlib import closing
from flask_mail import Mail, Message
import textwrap

email = Mail()

load_dotenv()

def connect_database():
    database = os.getenv('DATABASE')
    user = os.getenv('PGUSER')
    password = os.getenv('PGPASSWORD')
    port = int(os.getenv('PGPORT', 5432))
    host = os.getenv('PGHOST')
    connect_timeout = 10
    
    conn = psycopg2.connect(database=database, user=user, password=password, port=port, host=host, connect_timeout=connect_timeout)
    
    return conn

route_bp = Blueprint('route_bp', __name__)

@route_bp.route('/')
def index():
    return redirect(url_for("route_bp.home"))

@route_bp.route('/home', methods=['GET'])
def home():
    return render_template('home.html')
        
@route_bp.route('/customers', methods=['GET', 'POST'])
def customers():
    query = request.args.get('query', '')
    
    with closing(connect_database()) as conn:
        with conn:
            with conn.cursor() as cur:
                if query:
                    command = "select * from customers where email_id ilike %s or name ilike %s limit 15"
                    cur.execute(command, (f"%{query}%", f"%{query}%"))
                    result = cur.fetchall()
                else:
                    result = []
        
    return render_template(
        'customers.html',
        query=query,
        result=result
    )

@route_bp.route('/emails', methods=['GET', 'POST'])
def emails():
    return render_template('emails.html')

@route_bp.route('/add_customer', methods=['POST'])
def add_customer():
    user_name = request.form.get('user_name').strip().capitalize()
    email_id = request.form.get('email_id').strip()
    
    if not user_name or not email_id:
        flash('Please fill out all fields', category='error')
        return redirect(url_for('route_bp.customers'))
    
    if not (email_id.endswith(('.com'))) or not ('@' in email_id):
        flash('Invalid email entered. Please enter a valid email', category='error')
        return redirect(url_for('route_bp.customers'))
        
    with closing(connect_database()) as conn:
        with conn:
            with conn.cursor() as cur:
                try:
                    query = "insert into customers (name, email_id) values (%s, %s)"      
                    cur.execute(query, (user_name, email_id))
                    conn.commit()
                    flash('User Added successfully', category='success')
                    return redirect(url_for('route_bp.customers'))

                except Exception as e:
                    conn.rollback()
                    flash(f'Error Occurred: {e}', category='error')
                    return redirect(url_for('route_bp.customers'))
                
@route_bp.route('/search_customer', methods=['GET', 'POST'])
def search_customer():
    query = request.form.get('query', '').strip()
    
    if not query:
        flash('Please enter something', category='warning')
        return redirect(url_for('route_bp.customers'))
    
    return redirect(url_for('route_bp.customers', query=query))


@route_bp.route('/edit_customer', methods=['GET', 'POST'])
def edit_customer():
    if request.method == 'POST':
        new_name = request.form.get('new_name', '').strip()
        new_email = request.form.get('new_email', '').strip()
        old_email = request.form.get('old_email', '').strip()

        with closing(connect_database()) as conn:
            with conn:
                with conn.cursor() as cur:
                    check_email = "select count(*) from customers where email_id = %s and email_id != %s"
                    
                    cur.execute(check_email, (new_email, old_email))
                    existing_email_result = cur.fetchone()[0]
                    
                    if existing_email_result > 0:
                        flash('This email already exists. Please use another email.', category='warning')
                        return redirect(url_for('route_bp.edit_customer', name=new_name, email=old_email))

                    update_command = "update customers set name = %s, email_id = %s where email_id = %s"
                    cur.execute(update_command, (new_name, new_email, old_email))
                    
                    try:
                        conn.commit()
                        flash('Customer details updated successfully!', category='success')
                    except Exception:
                        conn.rollback()
                        flash('Could not update the details. Please try again later', category='error')

                    return redirect(url_for('route_bp.customers'))

    return render_template('edit_customer.html')

@route_bp.route('/delete_customer/<email>', methods=['POST'])
def delete_customer(email):
    if request.method == 'POST':
        if not email:
            flash('Provide an email to delete their data', category='warning')
            return redirect(url_for('route_bp.customers')) 
        
        with closing(connect_database()) as conn:
            with conn:
                with conn.cursor() as cur:
                    delete_command = "delete from customers where email_id = %s"
                    cur.execute(delete_command, (email,))
                    
                    try:
                        conn.commit()
                        flash('Customer details deleted successfully', category='success')
                        return redirect(url_for('route_bp.customers')) 
                    
                    except Exception:
                        conn.rollback()
                        flash('Could not delete the data. Please try again later', category='error')
                        return redirect(url_for('route_bp.customers'))
                    
    return redirect(url_for('route_bp.customers'))
 
@route_bp.route('/send_messages', methods=['GET', 'POST'])
def send_messages():
    if request.method == 'POST':
        message = request.form.get('message', '').strip()
        body = request.form.get('body', '').strip()
        
        if not message or not body:
            flash('Please fill in the required fields', category='warning')
            return redirect(url_for('route_bp.emails'))
        
        from_mail = os.getenv('FROM_MAIL')
        
        try:
            with closing(connect_database()) as conn:
                with conn.cursor() as cur:
                    sent_count = 0
                    
                    cur.execute("select * from customers")
                    result = cur.fetchall()
                    
                    if not result:
                        flash('No customers found', category='warning')
                        return redirect(url_for('route_bp.emails'))

                    for i in range(len(result)):
                        name = result[i][1]
                        email_id = result[i][0]
                        
                        
                        message_body = f"""Dear {name.capitalize()},

                        {body}

                        Regards,
                        L. Venkatesan
                        Phone Number: +91 70103 78025
                        Email ID: gayathri.leanconsultancy@gmail.com
                        Website: https://www.gayathrileanconsultancy.in"""

                        
                        msg = Message(
                            subject=message, 
                            sender=from_mail, 
                            recipients=[email_id]
                        )
                        
                        msg.body = message_body
                        try:
                            email.send(msg)
                            sent_count += 1
                        except Exception as e:
                            flash(f"An error occured: {e}", category='error')
                            return redirect(url_for('route_bp.emails'))
                        
                    flash(f'{sent_count} Email(s) sent successfully', category='success')
                    return redirect(url_for('route_bp.emails'))
                
        except Exception as e:
            flash(f"An error occured: {e}", category='error')
            return redirect(url_for('route_bp.emails'))
                
    return redirect(url_for('route_bp.emails'))


@route_bp.route('/download_data', methods=['GET'])
def download_data():
    try:
        with closing(connect_database()) as conn:
            with conn.cursor() as cur:
                command = "select * from customers"
                cur.execute(command)
                result = cur.fetchall()
                
                data = {
                    'Name': [row[1] for row in result],
                    'Email ID': [row[0] for row in result]
                }
                
                df = pd.DataFrame(data)
                
                current_time = datetime.now(ZoneInfo("Asia/Kolkata"))
                formatted_time = current_time.strftime("%d %B %Y %I-%M-%S %p")
                
                filename = f"Customer Data as on {formatted_time}.xlsx"
                
                output = BytesIO()
                
                df.to_excel(output, index=False, engine='openpyxl')

                output.seek(0)

                return send_file(
                    output,
                    as_attachment=True,
                    download_name=filename,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
            
    except Exception as e:
        flash(f"Error occured: {e}", category='error')
        return redirect(url_for('route_bp.customers'))
        
    return redirect(url_for('route_bp.customers'))

@route_bp.route('/import_data', methods=['GET', 'POST'])
def upload_data():
    if request.method == 'POST':
        file = request.files.get('customer_data')
        if not file or not file.filename:
            flash('Please upload a file', category='error')
            return redirect(url_for('route_bp.customers'))
        
        if not file.filename.lower().endswith(('.csv', '.xlsx')):
            flash('Only CSV and XLSX files are allowed', category='warning')
            return redirect(url_for('route_bp.customers'))
        
        try:
            file.seek(0)
            if file.filename.lower().endswith('.csv'):
                df = pd.read_csv(file)
            elif file.filename.lower().endswith('.xlsx'):
                df = pd.read_excel(file, engine='openpyxl')
        
            df.columns = [str(col_name).strip().lower() for col_name in df.columns]
            
            required_cols = {'name', 'email id'}
            
            if not required_cols.issubset(df.columns):
                flash('Required columns are not there in the file', category='error')
                return redirect(url_for('route_bp.customers'))
            
            cleaned_data = df.dropna(subset=['name', 'email id']).copy()
            cleaned_data['name'] = cleaned_data['name'].str.capitalize()
            cleaned_data = cleaned_data.drop_duplicates(subset=['email id'], keep='first')

            cleaned_data = cleaned_data[
                (cleaned_data['name'] != '') & (cleaned_data['email id'] != '')
            ]
            
            rows_to_insert = [
            (row['name'], row['email id'])
            for _, row in cleaned_data.iterrows()
            ]

            if not rows_to_insert:
                flash('No valid rows found to import', category='warning')
                return redirect(url_for('route_bp.customers'))
            
            try:
                with closing(connect_database()) as conn:
                    with conn:
                        with conn.cursor() as cur:
                            insert_command = """
                                INSERT INTO customers (name, email_id) VALUES (%s, %s)
                                ON CONFLICT (email_id) DO NOTHING;
                            """
                            
                            cur.executemany(insert_command, rows_to_insert)
                            conn.commit()

                flash('Data upload successful', category='success')
                return redirect(url_for('route_bp.customers'))
            
            except Exception as e:
                flash('Error occured. Could not upload the data', category='warning')
                return redirect(url_for('route_bp.customers'))

        except Exception as e:
            flash(f'Error Occurred: {e}', category='error')
            return redirect(url_for('route_bp.customers'))