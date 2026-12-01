from ticket_app.orm_models import Ticket
from sqlalchemy import select

def test_create_ticket_sets_owner_from_token(client, ana,db_session):
    # prove that creating a ticket stores what you sent, and that the owner comes from the token, not from anything the client sends
    #Arrange
    payload = {"priority": "high", "title": "Another Title"}
    headers = {"Authorization": f"Bearer {ana['token']}"}

    #Act
    create_ticket = client.post("/tickets", json=payload, headers=headers)
    assert create_ticket.status_code == 201
    body = create_ticket.json()
    assert "id" in body
    assert body["owner_id"] == ana["user_id"]
    assert body["title"] == payload["title"]
    assert body["priority"] == payload["priority"]

    #pending db check
    ticket_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    rows = db_session.get(Ticket, body["id"])
    assert rows is not None
    assert rows.owner_id == ana["user_id"]

def test_create_ticket_duplicate_title_returns_409(client,ana,db_session):
    #Arrange
    token = ana['token']
    payload = {"title": "Ana's ticket", "priority": "low"}
    headers = {"Authorization": f"Bearer {token}"}

    #Act
    create_ticket = client.post("/tickets",json=payload,headers=headers)

    #Assert
    assert create_ticket.status_code == 409
    body = create_ticket.json()
    assert 'detail' in body
    assert body['detail'] == "duplicate title"

    #db_check, what does the optional db_check look like?
    ticket_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    assert len(ticket_check) == 1
    ticket_check = db_session.scalars(select(Ticket).where(Ticket.title == payload["title"])).all()
    assert len(ticket_check) == 1    

def test_create_ticket_without_token_returns_401(client,db_session):
    #Arrange
    payload = {"title": "Ana's ticket 2", "priority": "low"}

    #Act
    create_ticket = client.post("/tickets",json=payload)
    #Assert
    assert create_ticket.status_code == 401
    body = create_ticket.json()
    assert 'detail' in body
    assert body['detail'] == "Not authenticated"

    #db_check
    rows = db_session.scalars(select(Ticket).where(Ticket.title ==payload["title"])).all()
    assert rows == []
    assert len(rows) == 0

def test_create_ticket_invalid_priority_returns_422(client,ana,db_session):
    #Arrange
    token = ana['token']
    payload = {"title": "Ana's ticket 2", "priority": "urgent"}
    headers = {"Authorization": f"Bearer {token}"}
    
    #Act
    create_ticket = client.post("/tickets",json=payload,headers=headers)
    
    #Assert
    assert create_ticket.status_code == 422
    body = create_ticket.json()
    assert 'detail' in body
    assert body['detail'] == "priority must be low or high"
    
    #db_check, what does the optional db_check look like?
    ticket_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    assert len(ticket_check) == 1
    ticket_check = db_session.scalars(select(Ticket).where(Ticket.title == payload["title"])).all()
    assert ticket_check == []  

#
def test_list_tickets_is_public_and_contains_ana_ticket(client,ana):
    #Arrange
    #Act
    get_tickets = client.get("/tickets")
    
    #Assert
    assert get_tickets.status_code == 200
    body = get_tickets.json()
    ids = [t["id"] for t in body]
    assert ana['ticket_id'] in ids

def test_list_tickets_empty_db_returns_empty_list(client):
    #Arrange
    #Act
    get_tickets = client.get("/tickets")
        
    #Assert
    assert get_tickets.status_code == 200
    body = get_tickets.json()
    assert body == []

def test_get_ticket_by_id_returns_ticket(client, ana):
    #Arrange
    ticket_id = ana["ticket_id"]
    #Act
    get_tickets = client.get(f"/tickets/{ticket_id}")
    #Assert
    assert get_tickets.status_code == 200
    body = get_tickets.json()
    assert body is not None
    assert body["id"] == ticket_id
    assert body["owner_id"] == ana["user_id"]
    assert body["title"] == "Ana's ticket"

def test_get_ticket_nonexistent_id_returns_404(client, ana):
    #Arrange
    ticket_id = 999
    #Act
    get_tickets = client.get(f"/tickets/{ticket_id}")
    #Assert
    assert get_tickets.status_code == 404
    body = get_tickets.json()
    assert 'detail' in body
    assert body['detail'] == "TicketNotFound"

def test_delete_own_ticket_returns_204(client,ana,db_session):
    #Arrange
    ticket_id = ana["ticket_id"]
    headers = {"Authorization": f"Bearer {ana['token']}"}
    #Act
    delete_tickets = client.delete(f"/tickets/{ticket_id}",headers=headers)
    assert delete_tickets.status_code == 204

    get_tickets = client.get(f"/tickets/{ticket_id}")
    assert get_tickets.status_code == 404
    get_body = get_tickets.json()
    assert 'detail' in get_body
    assert get_body['detail'] == "TicketNotFound"

    #DB Assert
    ticket_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    assert ticket_check == []
    assert len(ticket_check) == 0
    

def test_delete_without_token_returns_401(client,ana,db_session):
    #Arrange
    ticket_id = ana["ticket_id"]
    
    #Act
    delete_tickets = client.delete(f"/tickets/{ticket_id}")
    assert delete_tickets.status_code == 401
    delete_body = delete_tickets.json()
    assert 'detail' in delete_body
    assert delete_body['detail'] == "Not authenticated"

    get_tickets = client.get(f"/tickets/{ticket_id}")
    assert get_tickets.status_code == 200
    get_body = get_tickets.json()
    assert get_body['id'] == ticket_id
    

    #DB Assert
    ticket_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    assert len(ticket_check) == 1

def test_delete_nonexistent_id_returns_404(client, ana):
    #Arrange
    ticket_id = 99999
    headers = {"Authorization": f"Bearer {ana['token']}"}

    #Act
    get_tickets = client.delete(f"/tickets/{ticket_id}",headers=headers)
    assert get_tickets.status_code == 404
    get_body = get_tickets.json()
    assert 'detail' in get_body
    assert get_body['detail'] == "TicketNotFound"

def test_delete_ticket_not_owner_returns_403(client, ana, bob, db_session):
    #Arrange
    ana_ticket_id = ana["ticket_id"]
    login_bob = client.post("/auth/login", json=bob)
    
    
    assert login_bob.status_code == 200
    bob_token = login_bob.json()["access_token"]
    bob_header = {"Authorization": f"Bearer {bob_token}"}

    #Act
    delete_ticket = client.delete(f"/tickets/{ana_ticket_id}",headers=bob_header)
    assert delete_ticket.status_code == 403
    delete_body = delete_ticket.json()
    assert 'detail' in delete_body
    assert delete_body['detail'] == "Not your ticket"

    #DB Check
    tickets_check= db_session.scalars(select(Ticket).where(Ticket.owner_id ==ana["user_id"])).all()
    assert len(tickets_check) == 1

    row = db_session.get(Ticket, ana["ticket_id"])
    assert row is not None
    assert row.owner_id == ana["user_id"]
