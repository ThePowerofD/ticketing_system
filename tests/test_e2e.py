from sqlalchemy import select
from ticket_app.orm_models import Ticket

def test_smoke_db_is_reachable(client):
    response = client.get("/health/db")
    assert response.status_code == 200

def test_e2e_happy_path(client, db_session):
    credentials = {"username": "carol", "password": "carol_pw"}

    #Register
    register_response = client.post("/auth/register", json=credentials)

    assert register_response.status_code == 201
    body = register_response.json()
    assert body["username"] == "carol"
    assert "id" in body
    assert "password" not in body

    #Login
    login_response = client.post("/auth/login", json=credentials)
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers={"Authorization": f"Bearer {token}"}

    #Auth/me
    me_response = client.get("/auth/me", headers=headers)
    assert me_response.status_code == 200
    me_body = me_response.json()
    carol_id = me_body["id"]
    assert me_body['username'] == "carol"
    assert 'id' in me_body
    assert 'password' not in me_body
    assert "password_hash" not in me_body

    #create ticket A
    ticket_A = client.post(
            "/tickets",
            json={"title": "Carol_ticket_A", "priority": "low"},
            headers=headers,
        )
    assert ticket_A.status_code == 201
    ticket_a_response = ticket_A.json()
    assert ticket_a_response["owner_id"] == carol_id
    assert ticket_a_response["title"] == "Carol_ticket_A"
    assert ticket_a_response["priority"] == "low"
    
    #Creat Ticket B
    ticket_B = client.post(
            "/tickets",
            json={"title": "Carol_ticket_B", "priority": "high"},
            headers=headers,
        )
    ticket_b_response = ticket_B.json()
    assert ticket_B.status_code == 201
    assert ticket_b_response["owner_id"] == carol_id
    assert ticket_b_response["title"] == "Carol_ticket_B"
    assert ticket_b_response["priority"] == "high"

    #Get Ticket A ## got to correct from here
    get_ticket_response_a = client.get(f"/tickets/{ticket_a_response['id']}")
    assert get_ticket_response_a.status_code == 200
    ticket_a_get = get_ticket_response_a.json()
    assert ticket_a_get["owner_id"] == carol_id
    assert ticket_a_get["title"] == "Carol_ticket_A"
    assert ticket_a_get["priority"] == "low"
    
    #Get Ticket List
    get_ticket_response_list = client.get("/tickets")
    assert get_ticket_response_list.status_code == 200
    response_list = get_ticket_response_list.json()
    assert len(response_list) == 2
    ids = [t["id"] for t in response_list]
    assert ticket_a_response["id"] in ids
    assert ticket_b_response["id"] in ids

    # Delete Ticket A
    delete_ticket_response_a = client.delete(f"/tickets/{ticket_a_response['id']}", headers=headers)
    assert delete_ticket_response_a.status_code == 204 

    #Check list without A
    get_ticket_response_deletecheck = client.get("/tickets")
    assert get_ticket_response_deletecheck.status_code == 200
    after_delete_list = get_ticket_response_deletecheck.json()
    assert len(after_delete_list) == 1
    ids_after_delete = [t["id"] for t in after_delete_list]
    assert ticket_a_response["id"] not in ids_after_delete
    assert ticket_b_response["id"] in ids_after_delete

    #Delete Ticket B
    delete_ticket_response_b = client.delete(f"/tickets/{ticket_b_response['id']}", headers=headers)
    assert delete_ticket_response_b.status_code == 204 

    #Check Deleted all empty list
    get_ticket_response_deletecheck = client.get("/tickets")
    assert get_ticket_response_deletecheck.status_code == 200
    after_delete_list = get_ticket_response_deletecheck.json()
    assert after_delete_list == []
    

    #Check Deleted in DB
    remaining = db_session.scalars(select(Ticket)).all()
    assert remaining == []
    