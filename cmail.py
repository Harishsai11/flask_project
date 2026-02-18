import smtplib
from email.message import EmailMessage
app_pwd = 'hkjs ujkg wnzw kdmo'

def send_mail(to, body, subject):
    server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
    server.login('harishsaikurra@gmail.com', app_pwd)
    msg = EmailMessage()
    msg['FROM'] = 'harishsaikurra@gmail.com'
    msg['TO'] = to
    msg['SUBJECT'] = subject
    msg.set_content(body)
    server.send_message(msg)
    server.close()