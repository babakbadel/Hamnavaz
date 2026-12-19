"""HN-001-003. Real requests, distinct accounts and a migrated isolated database."""

from uuid import uuid4

from fastapi.testclient import TestClient
from test_release_flow import account

from app.main import app


def players(client):
    a, b, c = (account(client) for _ in range(3))
    catalog = {item["name"]: item["id"] for item in client.get("/api/instrument/").json()}
    drum = catalog["درامز"]
    for user in [b, c]:
        assert (
            client.post(
                "/api/musician-instrument/",
                headers=user[1],
                params={"instrument_id": drum, "is_primary": user == b},
            ).status_code
            == 200
        )
    data = {
        "name": "خانه ریتم",
        "city": "Isfahan",
        "practice": "پنجشنبه عصر",
        "purpose": "تمرین",
        "venue": "مکان داریم",
        "payment": "رایگان",
        "instruments": [drum, catalog["پیانو"]],
    }
    return a, b, c, data


def make(client, owner, data):
    created = client.post("/api/bands/", headers=owner[1], json=data)
    assert created.status_code == 201, created.text
    return created.json()["id"]


def get(client, user, band_id, scope="mine"):
    response = client.get("/api/bands/", headers=user[1], params={"scope": scope})
    assert response.status_code == 200, response.text
    return next(b for b in response.json() if b["id"] == band_id)


def test_invite_and_remaining_seat():
    with TestClient(app) as client:
        a, b, c, data = players(client)
        bid = make(client, a, data)
        first, second = get(client, b, bid, "fit")["seats"]
        seat = f"/api/bands/{bid}/seats/{first['id']}"
        assert client.get(seat + "/candidates", headers=b[1]).status_code == 403
        picks = client.get(seat + "/candidates", headers=a[1]).json()
        assert any(p["user_id"] == b[0] and p["same_city"] and p["primary"] for p in picks)
        assert not any("phone" in p or "email" in p or p["user_id"] == a[0] for p in picks)
        assert client.post(seat + "/apply", headers=a[1]).status_code == 403
        assert client.post(seat + f"/invite/{b[0]}", headers=c[1]).status_code == 403
        assert (
            client.post(f"/api/bands/{bid}/seats/{second['id']}/apply", headers=b[1]).status_code
            == 422
        )
        invite = client.post(seat + f"/invite/{b[0]}", headers=a[1])
        assert invite.status_code == 201
        assert get(client, c, bid, "open")["seats"][0]["replies"] == []
        assert client.post(seat + "/apply", headers=b[1]).status_code == 409
        assert client.post(seat + "/apply", headers=c[1]).status_code == 201
        decision = f"/api/bands/{bid}/replies/{invite.json()['id']}"
        body = {"action": "accept"}
        assert client.put(decision, headers=a[1], json=body).status_code == 403
        assert client.put(decision, headers=c[1], json=body).status_code == 404
        assert client.put(decision, headers=b[1], json=body).json()["status"] == "accepted"
        assert client.put(decision, headers=b[1], json=body).status_code == 409
        actual = get(client, c, bid)["seats"][0]
        assert actual["member"]["user_id"] == b[0] and actual["replies"][0]["status"] == "filled"
        assert client.put(decision, headers=a[1], json={"action": "leave"}).status_code == 403
        assert client.put(decision, headers=b[1], json={"action": "leave"}).status_code == 200
        assert get(client, a, bid)["seats"][0]["member"] is None
        assert client.put(f"/api/bands/{bid}/close", headers=c[1]).status_code == 403
        assert client.put(f"/api/bands/{bid}/close", headers=a[1]).status_code == 200
        assert client.post(seat + "/apply", headers=b[1]).status_code == 409


def test_application_accept_and_cancel():
    with TestClient(app) as client:
        a, b, c, data = players(client)
        bid = make(client, a, {**data, "instruments": [data["instruments"][0]] * 2})
        seats = get(client, a, bid)["seats"]
        for index, player in enumerate([b, c]):
            result = client.post(
                f"/api/bands/{bid}/seats/{seats[index]['id']}/apply", headers=player[1]
            )
            assert result.status_code == 201
            path = f"/api/bands/{bid}/replies/{result.json()['id']}"
            assert client.put(path, headers=player[1], json={"action": "accept"}).status_code == 403
            if index:
                assert (
                    client.put(path, headers=player[1], json={"action": "cancel"}).status_code
                    == 200
                )
            else:
                assert client.put(path, headers=a[1], json={"action": "accept"}).status_code == 200
        saved = get(client, a, bid)["seats"]
        assert saved[0]["member"]["user_id"] == b[0]
        assert saved[1]["member"] is None
        assert saved[1]["replies"][0]["status"] == "cancelled"
        assert any(
            item["title"] == "عضویت در گروه تأیید شد"
            for item in client.get("/api/notifications/", headers=b[1]).json()
        )


def test_validation_and_cross_band():
    with TestClient(app) as client:
        a, b, c, data = players(client)
        assert client.get("/api/bands/").status_code == 401
        for patch in (
            {"instruments": []},
            {"instruments": [str(uuid4())]},
            {"owner_id": b[0]},
            {"city": "  "},
            {"instruments": data["instruments"] * 5},
        ):
            assert (
                client.post("/api/bands/", headers=a[1], json={**data, **patch}).status_code == 422
            )
        first, second = make(client, a, data), make(client, c, data)
        sid = get(client, a, first)["seats"][0]["id"]
        assert (
            client.post(f"/api/bands/{second}/seats/{sid}/apply", headers=b[1]).status_code == 404
        )
        rid = client.post(f"/api/bands/{first}/seats/{sid}/apply", headers=b[1]).json()["id"]
        assert (
            client.put(
                f"/api/bands/{second}/replies/{rid}", headers=b[1], json={"action": "cancel"}
            ).status_code
            == 404
        )
        assert (
            client.put(
                f"/api/bands/{first}/replies/{rid}", headers=a[1], json={"action": "decline"}
            ).json()["status"]
            == "declined"
        )


def test_one_final_seat_two_simultaneous_acceptances():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    with TestClient(app) as client:
        owner, b, c, data = players(client)
        bid = make(client, owner, {**data, "instruments": data["instruments"][:1]})
        seat = get(client, owner, bid)["seats"][0]
        path = f"/api/bands/{bid}/seats/{seat['id']}/apply"
        replies = [client.post(path, headers=p[1]).json()["id"] for p in (b, c)]
        gate = Barrier(2)

        def accept(rid):
            gate.wait(timeout=10)
            return client.put(
                f"/api/bands/{bid}/replies/{rid}", headers=owner[1], json={"action": "accept"}
            ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(accept, replies)) == [200, 409]
        final = get(client, owner, bid)["seats"][0]
        assert sorted(r["status"] for r in final["replies"]) == ["accepted", "filled"]
        assert final["member"]["user_id"] in (b[0], c[0])
