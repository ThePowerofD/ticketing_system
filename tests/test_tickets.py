from ticket_app.orm_models import Ticket

def test_create_ticket_sets_owner_from_token(client, ana,db_session):
    # prove that creating a ticket stores what you sent, and that the owner comes from the token, not from anything the client sends
    #Arrange
    token = {ana['token']}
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