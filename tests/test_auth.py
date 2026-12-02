from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_signup_login_and_me():
    data = {'username':'tester','email':'auth@example.com','password':'test-only-password-123'}
    signup = client.post('/signup',json=data)
    assert signup.status_code == 201
    assert 'hashed_password' not in signup.json()
    assert client.post('/signup',json=data).status_code == 409
    assert client.post('/login',data={'username':data['email'],'password':'incorrect'}).status_code == 401
    login = client.post('/login',data={'username':data['email'],'password':data['password']})
    assert login.status_code == 200
    headers={'Authorization':f"Bearer {login.json()['access_token']}"}
    assert client.get('/me',headers=headers).json()['email'] == data['email']
    assert client.get('/me',headers={'Authorization':'Bearer invalid'}).status_code == 401


def test_home_and_health():
    assert client.get('/health').json() == {'status':'ok'}
    assert 'VAULT' in client.get('/').text
    assert client.get('/assets/app.js').status_code == 200
