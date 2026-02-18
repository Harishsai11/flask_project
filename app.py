from flask import Flask,request, render_template,redirect,url_for,flash,session, send_file, jsonify
from flask_session import Session
from otp import genotp
from cmail import send_mail
from stoken import endata,dndata
from io import BytesIO
import flask_excel as excel
import mysql.connector
import re
mydb = mysql.connector.connect(user = 'root', host = 'localhost', password = 'Harish@123456789', db = 'snmb')
app=Flask(__name__)
excel.init_excel(app)
app.config['SESSION_TYPE'] = 'filesystem'
app.secret_key = b"\x04'_\xd5q\x92"
Session(app)

@app.route('/')
def home():
    return render_template('welcome.html')

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        useremail = request.form['useremail']
        userpassword = request.form['userpassword']
        try:
            cursor = mydb.cursor(buffered = True)
            cursor.execute('select count(*) from userdata where useremail = %s', [useremail])
            email_count = cursor.fetchone() #(1,) or (0,)
            if email_count[0] == 0:
                gotp = genotp()
                userdata = {'username':username, 'useremail':useremail, 
                            'userpassword':userpassword, 'server_otp':gotp}
                subject='OTP Verification for SNM APP'
                body=f'Use the given otp for verfy {gotp}'
                send_mail(to=useremail,subject=subject,body=body)
                flash('OTP has been to given email')
                return redirect(url_for('otpverify',server_data=endata(data=userdata)))
            elif email_count[0] == 1:
                flash('User already exists!')
                return redirect(url_for('register'))
        except Exception as e:
            print(e)
            flash('Could not verify user email')
            return redirect(url_for('register'))
    return render_template('register.html')

@app.route('/otpverify/<server_data>',methods=['GET','POST'])
def otpverify(server_data):
    if  request.method == "POST":
        user_otp = request.form['otp']
        try:
            de_userdata = dndata(server_data) #dictionary
        except Exception as e:
            print(e)
            flash('Could not verify user details')
            return redirect(url_for('register'))
        else:
            if user_otp == de_userdata['server_otp']:
                try:
                    cursor=mydb.cursor()
                    cursor.execute('insert into userdata(username,useremail,userpassword)values(%s,%s,%s)',[de_userdata['username'],de_userdata['useremail'],de_userdata['userpassword']])
                    mydb.commit()
                    cursor.close()
                # return 'success'
                except Exception as e:
                    print(e)
                    flash('could not store user details')
                    return redirect(url_for('register'))
                else:
                    flash('User details stored successfully')
                    return 'login'   
            else:
                flash('OTP was wrong')

    return render_template('otp.html')

@app.route('/login', methods = ['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_useremail = request.form['useremail']
        login_password = request.form['userpassword']
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select count(*) from userdata where useremail = %s', [login_useremail])
            email_count = cursor.fetchone()
            if email_count[0] == 1:
                cursor.execute('select userpassword from userdata where useremail = %s', [login_useremail])
                stored_password = cursor.fetchone()[0] #'123'
                if stored_password == login_password:
                    session['user'] = login_useremail
                    return redirect(url_for('dashboard'))
                else:
                    flash('Incorrect Password')
                    return redirect(url_for('login'))
            elif email_count[0] == 0:
                flash("User with this mail doesn't exist!")
                return redirect(url_for('login'))
        except Exception as e:
            print(e)
            flash('Could not verify the user details')
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if session.get('user'):
        return render_template('dashboard.html')
    else:
        flash('Please Login to get dashboard')
        return redirect(url_for('login'))
    
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
  if session.get('user'):
    if request.method=='POST':
      notes_title=request.form['title']
      notes_content=request.form['content']
      try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
        added_by=cursor.fetchone()[0] #fetchone() is used for a single record
        cursor.execute('insert into notesdata(notes_title,notes_content,user_id) values(%s,%s,%s)',[notes_title,notes_content,added_by])
        mydb.commit()
        cursor.close()
      except Exception as e:
        print(e)
        flash('Could not store notes details')
        return redirect(url_for('addnotes'))
      else:
        flash('notes added successfully')
    return render_template('addnotes.html')
  else:
    flash('pls login first')
    return redirect(url_for('login'))

@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select n_id, notes_title, create_at from notesdata where user_id = %s', [added_by])
            notes = cursor.fetchall()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch notes details')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallnotes.html', notes = notes)
    else:
        flash('Please login to view all the notes')
        return redirect(url_for('login'))

@app.route('/viewnotes/<n_id>')
def viewnotes(n_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select n_id, notes_title, notes_content, create_at from notesdata where user_id = %s and n_id = %s', [added_by, n_id])
            notesdata = cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch notes details')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewnotes.html', notesdata = notesdata)
    else:
        flash('Please login to view all the notes')
        return redirect(url_for('login'))

@app.route('/deletenotes/<n_id>')
def deletenotes(n_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('delete from notesdata where user_id = %s and n_id = %s', [added_by, n_id])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not delete notes details')
            return redirect(url_for('viewallnotes'))
        else:
            flash('Notes deleted successfully')
            return redirect(url_for('viewallnotes'))
    else:
        flash('Please login to view all the notes')
        return redirect(url_for('login'))

@app.route('/updatenotes/<n_id>', methods = ['GET', 'POST'])
def updatenotes(n_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select n_id, notes_title, notes_content, create_at from notesdata where user_id = %s and n_id = %s', [added_by, n_id])
            notesdata = cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch notes details')
            return redirect(url_for('dashboard'))
        else:
            if request.method == 'POST':
                notes_title=request.form['title']
                notes_content=request.form['content']
                try:
                    cursor=mydb.cursor(buffered=True)
                    cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
                    added_by=cursor.fetchone()[0] #single record vachinapudu 'fetchone()' use chestam
                    cursor.execute('update notesdata set notes_title = %s,notes_content = %s where user_id = %s and n_id = %s',
                                   [notes_title,notes_content,added_by, n_id])
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('Could not update notes details')
                    return redirect(url_for('viewallnotes'))
                else:
                    flash('notes updated successfully')
                return render_template('updatenotes.html', notesdata = notesdata)
            return render_template('updatenotes.html', notesdata = notesdata)
    else:
        flash('Please login to view all the notes')
        return redirect(url_for('login'))

@app.route('/fileupload', methods = ['GET', 'POST'])
def fileupload():
    if session.get('user'):
        if request.method == 'POST':
            filedata = request.files['file']
            fname = filedata.filename
            fdata = filedata.read()
            try:
                cursor = mydb.cursor(buffered=True)
                cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
                added_by = cursor.fetchone()[0]
                cursor.execute('insert into filesdata(filename, filesdata, user_id) values(%s, %s, %s)', [fname, fdata, added_by])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Could not upload file')
                return redirect(url_for('fileupload'))
            else:
                flash('File uploaded successfully')
        return render_template('uploadfile.html')
    else:
        flash('Please login to upload files')
        return redirect(url_for('login'))

@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select f_id, filename, create_at from filesdata where user_id = %s', [added_by])
            files = cursor.fetchall()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch files details')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallfiles.html', files = files)
    else:
        flash('Please login to view all the files')
        return redirect(url_for('login'))

@app.route('/viewfile/<f_id>')
def viewfile(f_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select f_id, filename, filesdata, create_at from filesdata where user_id = %s and f_id = %s', [added_by, f_id])
            filedata = cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch files details')
            return redirect(url_for('dashboard'))
        else:
            array_data = BytesIO(filedata[2]) #filedata[2] is filesdata column data
            return send_file(array_data, as_attachment=False, download_name=filedata[1])
    else:
        flash('Please login to view all the files')
        return redirect(url_for('login'))
    
@app.route('/downloadfile/<f_id>')
def downloadfile(f_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select f_id, filename, filesdata, create_at from filesdata where user_id = %s and f_id = %s', [added_by, f_id])
            filedata = cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch files details')
            return redirect(url_for('dashboard'))
        else:
            array_data = BytesIO(filedata[2]) #filedata[2] is filesdata column data
            return send_file(array_data, as_attachment=True, download_name=filedata[1])
    else:
        flash('Please login to view all the files')
        return redirect(url_for('login'))

@app.route('/deletefile/<f_id>')
def deletefile(f_id):
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('delete from filesdata where user_id = %s and f_id = %s', [added_by, f_id])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not delete file details')
            return redirect(url_for('viewallfiles'))
        else:
            flash('File deleted successfully')
            return redirect(url_for('viewallfiles'))
    else:
        flash('Please login to view all the files')
        return redirect(url_for('login'))

@app.route('/getexceldata')
def getexceldata():
    if session.get('user'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')])
            added_by = cursor.fetchone()[0]
            cursor.execute('select n_id, notes_title, notes_content, create_at from notesdata where user_id = %s', [added_by])
            notes = cursor.fetchall()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch notes details')
            return redirect(url_for('dashboard'))
        else:
            columns = ['Notes_id', 'Notes_title', 'Notes_content', 'Created_at']
            array_data = [list(i) for i in notes] #[[], []]
            array_data.insert(0, columns) #[['Notes_id', 'Notes_title', 'Notes_content', 'Created_at'], [], []]
            return excel.make_response_from_array(array_data, "xlsx", file_name='notesdata')
    else:
        flash('Please login to view all the notes')
        return redirect(url_for('login'))

@app.route('/search', methods = ['POST'])
def search():
    if session.get('user'):
        search_data = request.form['search_value'] #user search data
        strg = ['A-Za-z0-9'] #defining a set of characters to be allowed in search data
        pattern = re.compile(f'^{strg}', re.IGNORECASE) #defines a pattern that consists of above characters
        if pattern.match(search_data): #checking the search data matches the defined pattern that means
            #no empty search data and no special characters in search data
            try:
                cursor = mydb.cursor(buffered=True)
                cursor.execute('select user_id from userdata where useremail=%s',[session.get('user')]) #getting user id
                added_by = cursor.fetchone()[0] #comparing the pattern with search data
                cursor.execute('select n_id, notes_title, create_at from notesdata where user_id = %s and '
                '(notes_title like %s or notes_content like %s or create_at like %s)',
                [added_by, search_data+'%', search_data+'%', search_data+'%']) #fetching the notes details based on search data
                notes = cursor.fetchall()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Could not fetch notes details')
                return redirect(url_for('dashboard'))
            else:
                #passing the fetched notes details to the html page to display
                return render_template('viewallnotes.html', notes = notes)
        else:
            flash('Please enter valid search data')
            return redirect(url_for('dashboard'))
    else:
        flash('Please login to search the notes')
        return redirect(url_for('login'))
            
@app.route('/logout')
def logout():
    if session.get('user'):
        session.pop('user')
        return redirect(url_for('login'))
    else:
        flash('Please login to logout')
        return redirect(url_for('login'))

@app.route('/forgotpassword', methods = ['GET', 'POST'])
def forgotpassword():
    if request.method == 'POST':
        useremail = request.form['Email']
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select count(*) from userdata where useremail = %s', [useremail])
            email_count = cursor.fetchone()
            if email_count[0] == 1:
                subject='Reset Link for SNM APP'
                body=f'Use the given Link for password update {url_for('newpassword', data = endata(useremail), _external=True)}'
                send_mail(to=useremail,subject=subject,body=body)
                flash('Reset link has been sent to given email')
                return redirect(url_for('forgotpassword'))
            elif email_count[0] == 0:
                flash("User with this mail doesn't exist!")
                return redirect(url_for('forgotpassword'))
        except Exception as e:
            print(e)
            flash('Could not verify the user details')
            return redirect(url_for('forgotpassword'))
    return render_template('forgot.html')

@app.route('/newpassword/<data>',methods=['GET','PUT'])
def newpassword(data):
    if request.method == 'PUT':
        npassword = request.get_json()['new_password']
        try:
            useremail = dndata(data)
        except Exception as e:
            print(e)
            flash('could not get the email')    
            return redirect(url_for('newpassword',data=data))
        else:
            try:
                cursor = mydb.cursor(buffered = True)
                cursor.execute('select count(*) from userdata where useremail=%s',[useremail])
                email_count = cursor.fetchone()
                if email_count[0] == 1:
                    cursor.execute('update userdata set userpassword=%s where useremail=%s',[npassword,useremail])
                    mydb.commit()
                    cursor.close()
                elif email_count[0] == 0:
                    flash('No user found')    
                    return redirect(url_for('newpassword',data=data))

            except Exception as e:
                print(e)
                flash('Could not verify user email')
                return redirect(url_for('newpassword',data=data))
            else:
                return jsonify({"message":"ok"})
    return render_template('newpassword.html',data=data)            

        

app.run(debug=True,use_reloader=True)