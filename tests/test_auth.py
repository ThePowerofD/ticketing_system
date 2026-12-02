import pytest
from sqlalchemy import select
from ticket_app.orm_models import User

# tests/test_auth.py
def test_register_success(client,db_session):
    # Arrange: what we'll send
    payload = {"username": "bob", "password": "pw123"}

    # Act: call the API
    response = client.post("/auth/register", json=payload)

    # Assert: status first, then the body
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "bob"
    assert "id" in body
    assert "password" not in body          # the API must never echo the password back

    #db_check
    user_list = db_session.scalars(select(User).where(User.username == "bob")).all()
    assert len(user_list) == 1
    assert payload["password"] != user_list[0].password_hash

def test_duplicate_username_returns_409(client,db_session):
    #Arrange:
    payload = {"username": "bob", "password": "pw123"} 
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201
    
    # Act: call the API
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 409
    body = response.json()
    assert 'detail' in body
    assert body['detail'] == "Username already Taken"
    user_check= db_session.scalars(select(User).where(User.username =="bob")).all()
    assert len(user_check) == 1

def test_login_unknown_user_returns_401(client):
    #Arrange: Payload for non-existing user
    payload = {"username": "bob", "password": "pw123"}

    #Act: call the API
    response = client.post("/auth/login", json=payload)

    #Assert: staus first, then body
    assert response.status_code == 401
    body = response.json()
    assert 'detail' in body
    assert body['detail'] == "Incorrect username or password"

def test_login_success(client,bob):
    response = client.post("/auth/login", json=bob)
    assert response.status_code == 200
    body = response.json()
    assert 'access_token' in body
    assert 'token_type' in body
    assert body['token_type']== 'bearer'

def test_login_incorrect_password_returns_401(client,bob):
    # Arrange: what we'll send
    payload = {"username": "bob", "password": "pw1234"}

    # Act: call the API
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 401
    body = response.json()
    assert 'detail' in body
    assert body['detail'] == "Incorrect username or password"

def test_me_with_valid_token_returns_200():
    #Arrange:
    

    #Act:
    

    #Assert:
    pass
def test_me_with_valid_token_returns_user(client, ana):
    #Arrange:
    headers = {"Authorization": f"Bearer {ana['token']}"}

    #Act:
    response = client.get("/auth/me", headers=headers)
    
    #Assert:
    assert response.status_code == 200
    body = response.json()
    assert body['username'] == "ana"
    assert 'id' in body
    assert 'password' not in body
    assert "password_hash" not in body

@pytest.mark.parametrize(["test_header", "expected_detail"], [({"Authorization": "Bearer abc.def.ghi"},"Invalid or expired token"),({},"Not authenticated")], ids=["garbage-token", "no-token"],)
def test_me_without_valid_token_returns_401(client,test_header, expected_detail):
    #Act:
    response = client.get("/auth/me", headers=test_header)
    
    #Assert:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    body = response.json()
    assert body['detail'] == expected_detail