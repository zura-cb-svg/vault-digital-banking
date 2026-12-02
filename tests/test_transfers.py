from app.schemas.transfer import TransferCreate
from decimal import Decimal
from pydantic import ValidationError
import pytest
import uuid
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.account import Account
from app.models.user import User
from app.services.transfer_service import transfer_money
client = TestClient(app)

def  test_valid_transfer():
    transfer = TransferCreate(
        from_account_id=1,
        to_account_id=2,
        amount=Decimal("100.50")
    )
    assert transfer.amount == Decimal("100.50")


def test_negative_amount():
    with pytest.raises(ValidationError):
        TransferCreate(
        from_account_id=1,
        to_account_id=2,
        amount=Decimal("-100.50")
    )


def test_too_many_decimals():
    with pytest.raises(ValidationError):
        TransferCreate(
        from_account_id=1,
        to_account_id=2,
        amount=Decimal("100.123")
    )


def test_transfer_money_success(setup_test_db):
  email = "transfer.test@example.com"
  password = uuid.uuid4().hex
  signup_response = client.post(
      "/signup",
      json={
         "username": "zura",
          "email": email,
          "password": password,
      },
  )
  assert signup_response.status_code == 201

  login_response = client.post(
      "/login",
      data={
          "username": email,
          "password": password,
      },
  )
  assert login_response.status_code == 200
  token = login_response.json()["access_token"]

  headers = {"Authorization": f"Bearer {token}"}
  account1 = client.post(
    "/accounts",
    json={"name": "Main Account"},
    headers=headers
)

  assert account1.status_code == 201

  account2 = client.post(
      "/accounts",
      json={"name": "Savings Accounts"},
      headers=headers
  )
  assert account2.status_code == 201
  account1_id = account1.json()["id"]
  account2_id = account2.json()["id"]

  with Session(
    bind=setup_test_db,
    join_transaction_mode="create_savepoint"
) as db:
      source_account = db.get(Account, account1_id)
      destination_account = db.get(Account, account2_id)

      assert source_account is not None
      assert destination_account is not None 
      source_account.balance = Decimal("500.00")
      destination_account.balance = Decimal("200.00")

      db.commit()

      db.refresh(source_account)
      db.refresh(destination_account)

      assert source_account.balance == Decimal("500.00")
      assert destination_account.balance == Decimal("200.00")

      user_id = signup_response.json()["id"]
      current_user = db.get(User, user_id)

      assert current_user is not None


      transfer = TransferCreate(
          from_account_id=account1_id,
          to_account_id=account2_id,
          amount=Decimal("100.00")
      )
      transfer_money(db, current_user, transfer)

      db.refresh(source_account)
      db.refresh(destination_account)

      assert source_account.balance == Decimal("400.00")
      assert destination_account.balance == Decimal("300.00")

      invalid_transfer = TransferCreate(
          from_account_id= account1_id,
          to_account_id=account2_id,
          amount=Decimal("1000.00")

      )
      with pytest.raises(ValueError, match="Insufficient funds"):
          transfer_money(db, current_user, invalid_transfer)
      db.refresh(source_account)
      db.refresh(destination_account)
      assert source_account.balance == Decimal("400.00")
      assert destination_account.balance == Decimal("300.00")




def create_user_and_accounts(email):
    password = "test-only-password-123"
    assert client.post('/signup', json={'username':'testuser','email':email,'password':password}).status_code == 201
    login = client.post('/login', data={'username':email,'password':password})
    assert login.status_code == 200
    headers = {'Authorization': f"Bearer {login.json()['access_token']}"}
    ids = []
    for name in ('Everyday', 'Savings'):
        response = client.post('/accounts', headers=headers, json={'name':name})
        assert response.status_code == 201
        ids.append(response.json()['id'])
    return headers, *ids


def fund(headers, account_id, amount):
    return client.post(f'/accounts/{account_id}/demo-topup', headers=headers, json={'amount':amount})


def balances(headers):
    response = client.get('/accounts', headers=headers)
    assert response.status_code == 200
    return {a['id']: Decimal(a['balance']) for a in response.json()}


def test_transfer_endpoint_success():
    headers, source, dest = create_user_and_accounts('success@example.com')
    assert fund(headers, source, '500.00').status_code == 200
    assert fund(headers, dest, '200.00').status_code == 200
    response = client.post('/transfers', headers=headers, json={'from_account_id':source,'to_account_id':dest,'amount':'100.00'})
    assert response.status_code == 200
    assert response.json()['message'] == 'Transfer completed successfully'
    assert balances(headers) == {source:Decimal('400.00'),dest:Decimal('300.00')}
    history = client.get('/transfers', headers=headers).json()
    assert len(history) == 3
    record = history[0]
    assert record['id'] == response.json()['transfer_id']
    assert record['kind'] == 'transfer'
    assert record['from_account_id'] == source and record['to_account_id'] == dest
    assert Decimal(record['amount']) == Decimal('100.00')
    assert record['currency'] == 'GEL'


def test_transfer_endpoint_insufficient_funds():
    headers, source, dest = create_user_and_accounts('insufficient@example.com')
    assert fund(headers, source, '50').status_code == 200
    response = client.post('/transfers', headers=headers, json={'from_account_id':source,'to_account_id':dest,'amount':'100'})
    assert response.status_code == 400
    assert response.json()['detail'] == 'Insufficient funds'
    assert balances(headers) == {source:Decimal('50'),dest:Decimal('0')}
    assert len(client.get('/transfers',headers=headers).json()) == 1


def test_transfer_ownership_and_history_isolation():
    headers, source, dest = create_user_and_accounts('owner@example.com')
    other, foreign, _ = create_user_and_accounts('other@example.com')
    assert fund(headers, source, '500').status_code == 200
    response = client.post('/transfers',headers=headers,json={'from_account_id':source,'to_account_id':foreign,'amount':'100'})
    assert response.status_code == 400
    assert fund(other, source, '100').status_code == 400
    assert balances(headers)[source] == Decimal('500')
    assert balances(other)[foreign] == Decimal('0')
    assert client.get('/transfers', headers=other).json() == []
    assert client.get(f'/accounts/{source}',headers=other).status_code == 404


def test_transfer_rejects_closed_and_same_account():
    headers, source, dest = create_user_and_accounts('closed@example.com')
    assert fund(headers,source,'500').status_code == 200
    assert client.delete(f'/accounts/{source}',headers=headers).status_code == 409
    assert client.delete(f'/accounts/{dest}',headers=headers).status_code == 200
    for target in (dest,source):
        assert client.post('/transfers',headers=headers,json={'from_account_id':source,'to_account_id':target,'amount':'100'}).status_code == 400
    assert balances(headers)[source] == Decimal('500')
    assert fund(headers,dest,'100').status_code == 400


def test_transfer_requires_authentication_and_valid_amount():
    assert client.get('/transfers').status_code == 401
    assert client.post('/transfers',json={'from_account_id':1,'to_account_id':2,'amount':'1'}).status_code == 401
    headers, source, dest = create_user_and_accounts('invalid@example.com')
    for amount in ('0','-5','0.001'):
        assert client.post('/transfers',headers=headers,json={'from_account_id':source,'to_account_id':dest,'amount':amount}).status_code == 422
    assert fund(headers,source,'10001').status_code == 422


def test_history_pagination():
    headers, source, _ = create_user_and_accounts('history@example.com')
    for value in ('10','20','30'):
        assert fund(headers,source,value).status_code == 200
    first=client.get('/transfers?limit=2',headers=headers).json()
    second=client.get('/transfers?limit=2&offset=2',headers=headers).json()
    assert [Decimal(x['amount']) for x in first] == [Decimal('30'),Decimal('20')]
    assert [Decimal(x['amount']) for x in second] == [Decimal('10')]
