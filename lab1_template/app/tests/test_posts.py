def test_posts_index(client):
    response = client.get("/lab1/posts/")
    assert response.status_code == 200
    assert "Последние посты" in response.text


def test_posts_index_template(client, captured_templates, mocker, posts_list):
    with captured_templates as templates:
        mocker.patch(
            "lab1_bp.posts_list",
            return_value=posts_list,
            autospec=True
        )

        _ = client.get('/lab1/posts/')
        assert len(templates) == 1
        template, context = templates[0]
        assert template.name == 'lab1/posts.html'
        assert context['title'] == 'Посты'
        assert len(context['posts']) == 1


def test_post_page_status_ok(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert response.status_code == 200


def test_post_page_uses_post_template(client, captured_templates, mocker, posts_list):
    with captured_templates as templates:
        mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
        client.get("/lab1/posts/0/")
        assert len(templates) == 1
        template, _ = templates[0]
        assert template.name == "lab1/post.html"


def test_post_template_context_title(client, captured_templates, mocker, posts_list):
    with captured_templates as templates:
        mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
        client.get("/lab1/posts/0/")
        _, context = templates[0]
        assert context["title"] == posts_list[0]["title"]


def test_post_template_context_post_object(client, captured_templates, mocker, posts_list):
    with captured_templates as templates:
        mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
        client.get("/lab1/posts/0/")
        _, context = templates[0]
        assert context["post"] is posts_list[0]


def test_post_template_context_post_has_required_keys(client, captured_templates, mocker, posts_list):
    with captured_templates as templates:
        mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
        client.get("/lab1/posts/0/")
        _, context = templates[0]
        post = context["post"]
        for key in ("title", "text", "author", "date", "image_id", "comments"):
            assert key in post


def test_post_response_contains_title(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert posts_list[0]["title"] in response.text


def test_post_response_contains_author(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert posts_list[0]["author"] in response.text


def test_post_response_contains_body_text(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert posts_list[0]["text"] in response.text


def test_post_response_contains_image_path(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert posts_list[0]["image_id"] in response.text


def test_post_date_displayed_in_dd_mm_yyyy(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert "10.03.2025" in response.text


def test_post_comment_form_present(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert "Оставьте комментарий" in response.text
    assert "Отправить" in response.text


def test_post_comments_rendered(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert "Комментатор Первый" in response.text
    assert "Текст первого комментария." in response.text
    assert "Комментатор Второй" in response.text


def test_post_replies_rendered(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/0/")
    assert "Автор ответа" in response.text
    assert "Текст ответа на комментарий." in response.text


def test_post_not_found_when_index_out_of_range(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/1/")
    assert response.status_code == 404


def test_post_not_found_for_negative_index(client, mocker, posts_list):
    mocker.patch("lab1_bp.posts_list", return_value=posts_list, autospec=True)
    response = client.get("/lab1/posts/-1/")
    assert response.status_code == 404


def test_lab1_index_uses_index_template(client, captured_templates):
    with captured_templates as templates:
        client.get("/lab1/")
        names = [t[0].name for t in templates]
        assert "lab1/index.html" in names


def test_about_uses_about_template(client, captured_templates):
    with captured_templates as templates:
        client.get("/lab1/about/")
        assert templates[0][0].name == "lab1/about.html"
        assert templates[0][1]["title"] == "Об авторе"


def test_footer_contains_fio_and_group(client):
    response = client.get("/")
    assert "Сафронов Роман" in response.text
    assert "241-371" in response.text
    assert "footer" in response.text.lower()


def test_labs_hub_lists_labs(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Лабораторная №1" in response.text
    assert "Лабораторная №2" in response.text
    assert "Лабораторная №3" in response.text
    assert "/lab1/" in response.text
    assert "/lab2/" in response.text
    assert "/lab3/" in response.text


def test_lab2_index_ok(client):
    response = client.get("/lab2/")
    assert response.status_code == 200
    assert "Лабораторная работа №2" in response.text
    assert "Параметры URL" in response.text
