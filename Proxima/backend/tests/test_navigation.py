"""Navigation endpoints and the student profile (app/routers/navigation.py)."""
from tests.conftest import OTHER_USER_ID, USER_ID

# ---------- boards, classes, chapters ----------


def test_get_boards(client, fake_db):
    fake_db.respond("GET", "boards", [{"id": 1, "name": "BIEK"}])
    response = client.get("/api/boards")
    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "BIEK"}]


def test_get_classes_filters_by_board(client, fake_db):
    fake_db.respond("GET", "classes", [{"id": 2, "board_id": 1, "name": "First Year (Part I)"}])
    response = client.get("/api/classes", params={"board_id": 1})
    assert response.status_code == 200
    assert response.json() == [{"id": 2, "board_id": 1, "name": "First Year (Part I)"}]
    assert fake_db.calls[0].params["board_id"] == "eq.1"


def test_get_classes_requires_board_id(client, fake_db):
    response = client.get("/api/classes")
    assert response.status_code == 422
    assert fake_db.calls == []


def test_get_chapters_filters_by_subject_in_order(client, fake_db):
    fake_db.respond("GET", "chapters", [{"id": 10, "number": 1, "title": "Measurements"}])
    response = client.get("/api/chapters", params={"subject_id": 7})
    assert response.status_code == 200
    assert response.json() == [{"id": 10, "number": 1, "title": "Measurements"}]
    assert fake_db.calls[0].params["subject_id"] == "eq.7"
    assert fake_db.calls[0].params["order"] == "number"


def test_get_topics_filters_by_chapter_in_position_order(client, fake_db):
    topics = [
        {"id": 101, "number": "1.1", "section": "Reading Comprehension", "title": "Opening text"},
        {"id": 104, "number": "1.4", "section": "Grammar", "title": "Verb forms"},
    ]
    fake_db.respond("GET", "topics", topics)

    response = client.get("/api/topics", params={"chapter_id": 5})

    assert response.status_code == 200
    assert response.json() == topics
    assert fake_db.calls_to("GET", "topics")[0].params == {
        "select": "id,number,section,title",
        "chapter_id": "eq.5",
        "order": "position",
    }


def test_get_topics_returns_empty_list_when_chapter_has_no_topics(client, fake_db):
    fake_db.respond("GET", "topics", [])

    response = client.get("/api/topics", params={"chapter_id": 5})

    assert response.status_code == 200
    assert response.json() == []


def test_get_topics_requires_chapter_id(client, fake_db):
    response = client.get("/api/topics")

    assert response.status_code == 422
    assert fake_db.calls == []


# ---------- groups ----------


def test_get_groups_returns_only_groups_linked_to_the_class(client, fake_db):
    # The same group appears several times (once per linked subject).
    fake_db.respond(
        "GET",
        "group_subjects",
        [{"group_id": 2}, {"group_id": 1}, {"group_id": 2}, {"group_id": 2}],
    )
    fake_db.respond("GET", "groups", [{"id": 1, "name": "Computer Science"}, {"id": 2, "name": "Pre-Engineering"}])

    response = client.get("/api/groups", params={"class_id": 3})

    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "Computer Science"}, {"id": 2, "name": "Pre-Engineering"}]
    assert fake_db.calls_to("GET", "group_subjects")[0].params["subjects.class_id"] == "eq.3"
    assert fake_db.calls_to("GET", "groups")[0].params["id"] == "in.(1,2)"


def test_get_groups_returns_empty_list_for_class_without_groups(client, fake_db):
    fake_db.respond("GET", "group_subjects", [])
    response = client.get("/api/groups", params={"class_id": 3})
    assert response.status_code == 200
    assert response.json() == []
    assert fake_db.calls_to("GET", "groups") == []


# ---------- subjects ----------

CLASS_SUBJECTS = [
    {"id": 1, "name": "English"},
    {"id": 4, "name": "Math"},
    {"id": 9, "name": "Chemistry"},
]


def test_get_subjects_with_group_returns_only_that_groups_subjects(client, fake_db):
    fake_db.respond("GET", "subjects", CLASS_SUBJECTS)
    fake_db.respond(
        "GET",
        "group_subjects",
        [{"subject_id": 1, "is_compulsory": True}, {"subject_id": 4, "is_compulsory": False}],
    )

    response = client.get("/api/subjects", params={"class_id": 3, "group_id": 2})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "English", "is_compulsory": True},
        {"id": 4, "name": "Math", "is_compulsory": False},
    ]
    assert fake_db.calls_to("GET", "group_subjects")[0].params["group_id"] == "eq.2"


def test_get_subjects_without_group_returns_all_class_subjects(client, fake_db):
    fake_db.respond("GET", "subjects", CLASS_SUBJECTS)
    # English is linked to two groups; compulsory in one of them.
    fake_db.respond(
        "GET",
        "group_subjects",
        [
            {"subject_id": 1, "is_compulsory": False},
            {"subject_id": 1, "is_compulsory": True},
            {"subject_id": 4, "is_compulsory": False},
        ],
    )

    response = client.get("/api/subjects", params={"class_id": 3})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "English", "is_compulsory": True},
        {"id": 4, "name": "Math", "is_compulsory": False},
        {"id": 9, "name": "Chemistry", "is_compulsory": False},
    ]
    assert "group_id" not in fake_db.calls_to("GET", "group_subjects")[0].params


# ---------- GET /api/profile ----------


def test_get_profile_returns_the_signed_in_students_profile(client, fake_db):
    fake_db.respond("GET", "user_profiles", [{"board_id": 1, "class_id": 2, "group_id": 3}])
    response = client.get("/api/profile")
    assert response.status_code == 200
    assert response.json() == {"board_id": 1, "class_id": 2, "group_id": 3}
    assert fake_db.calls[0].params["user_id"] == f"eq.{USER_ID}"


def test_get_profile_returns_404_when_missing(client, fake_db):
    fake_db.respond("GET", "user_profiles", [])
    response = client.get("/api/profile")
    assert response.status_code == 404


# ---------- PUT /api/profile ----------


def prepare_profile_checks(fake_db, *, class_found=True, linked_group_ids=(3,)):
    fake_db.respond("GET", "classes", [{"id": 2, "board_id": 1}] if class_found else [])
    fake_db.respond("GET", "group_subjects", [{"group_id": group_id} for group_id in linked_group_ids])


def test_put_profile_saves_selection_for_the_token_user(client, fake_db):
    prepare_profile_checks(fake_db, linked_group_ids=(3, 3, 5))
    fake_db.respond(
        "POST",
        "user_profiles",
        [{"user_id": USER_ID, "board_id": 1, "class_id": 2, "group_id": 3}],
    )

    # A user_id in the body must be ignored: the id comes from the token only.
    response = client.put(
        "/api/profile",
        json={"board_id": 1, "class_id": 2, "group_id": 3, "user_id": OTHER_USER_ID},
    )

    assert response.status_code == 200
    assert response.json() == {"board_id": 1, "class_id": 2, "group_id": 3}
    class_check = fake_db.calls_to("GET", "classes")[0]
    assert class_check.params["id"] == "eq.2"
    assert class_check.params["board_id"] == "eq.1"
    upsert = fake_db.calls_to("POST", "user_profiles")[0]
    assert upsert.body == {"user_id": USER_ID, "board_id": 1, "class_id": 2, "group_id": 3}
    assert upsert.params["on_conflict"] == "user_id"
    assert "merge-duplicates" in upsert.prefer


def test_put_profile_allows_no_group_for_class_without_groups(client, fake_db):
    prepare_profile_checks(fake_db, linked_group_ids=())
    fake_db.respond(
        "POST",
        "user_profiles",
        [{"user_id": USER_ID, "board_id": 1, "class_id": 2, "group_id": None}],
    )
    response = client.put("/api/profile", json={"board_id": 1, "class_id": 2})
    assert response.status_code == 200
    assert response.json() == {"board_id": 1, "class_id": 2, "group_id": None}


def test_put_profile_rejects_class_from_another_board(client, fake_db):
    prepare_profile_checks(fake_db, class_found=False)
    response = client.put("/api/profile", json={"board_id": 1, "class_id": 99, "group_id": 3})
    assert response.status_code == 400
    assert fake_db.calls_to("POST", "user_profiles") == []


def test_put_profile_requires_group_when_class_has_groups(client, fake_db):
    prepare_profile_checks(fake_db, linked_group_ids=(3,))
    response = client.put("/api/profile", json={"board_id": 1, "class_id": 2})
    assert response.status_code == 400
    assert fake_db.calls_to("POST", "user_profiles") == []


def test_put_profile_rejects_group_for_class_without_groups(client, fake_db):
    prepare_profile_checks(fake_db, linked_group_ids=())
    response = client.put("/api/profile", json={"board_id": 1, "class_id": 2, "group_id": 3})
    assert response.status_code == 400
    assert fake_db.calls_to("POST", "user_profiles") == []


def test_put_profile_rejects_group_not_linked_to_class(client, fake_db):
    prepare_profile_checks(fake_db, linked_group_ids=(3,))
    response = client.put("/api/profile", json={"board_id": 1, "class_id": 2, "group_id": 4})
    assert response.status_code == 400
    assert fake_db.calls_to("POST", "user_profiles") == []


def test_put_profile_requires_board_and_class(client, fake_db):
    response = client.put("/api/profile", json={"group_id": 3})
    assert response.status_code == 422
    assert fake_db.calls == []
