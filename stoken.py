from itsdangerous import URLSafeTimedSerializer
secret_key = 'sai@123'
def endata(data):
    serializer = URLSafeTimedSerializer(secret_key)
    return serializer.dumps(data,salt="sai@111")

def dndata(data):
    serializer = URLSafeTimedSerializer(secret_key)
    return serializer.loads(data,salt="sai@111")