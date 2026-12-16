# LLM Ask Proxy

[![Проверка Docker и Qwen](https://github.com/Kirill-Alexeev/llm-ask-proxy/actions/workflows/test.yml/badge.svg)](https://github.com/Kirill-Alexeev/llm-ask-proxy/actions/workflows/test.yml)

Сервис на FastAPI принимает вопрос на порту 5555, отправляет его как сообщение
пользователя в OpenAI-совместимый API Chat Completions и возвращает текст первого ответа.
Каждый запрос независим. Модель запускается отдельно.

## Запуск с готовым API

Создайте в корне проекта файл `.env` по образцу [`.env.example`](.env.example).

| Переменная | Значение |
|---|---|
| `API_KEY` | Ключ сервера модели, который передаётся в заголовке `Authorization: Bearer …` |
| `BASE_URL` | Базовый URL API, обычно с окончанием `/v1`. Сервис добавит `/chat/completions` |
| `MODEL` | Имя модели на сервере |

Соберите и запустите контейнер из корня репозитория.

```bash
docker build -t llm-ask-proxy .
docker run --rm --name proxy -p 5555:5555 --env-file .env llm-ask-proxy
```

В другом терминале отправьте вопрос.

```bash
curl -X POST http://localhost:5555/ask -H 'Content-Type: application/json' -d '{"query": "почему трава зелёная"}'
```

Пример ответа с кодом `200 OK`

```json
{"answer":"Трава выглядит зелёной, потому что хлорофилл поглощает преимущественно красный и синий свет, а зелёный свет листья в большей степени отражают и пропускают."}
```

Интерактивная документация доступна по адресу [localhost:5555/docs](http://localhost:5555/docs).
Для пустого или некорректного запроса сервис возвращает `422`, при ошибке API модели — `502`, при тайм-ауте — `504`.

## Локальная модель без платного ключа

Для Docker Desktop на Windows или macOS подойдёт [llama.cpp](https://github.com/ggml-org/llama.cpp)
с [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/blob/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf).
Скачайте файл GGUF, запустите сервер из каталога с моделью и оставьте его работать.

```bash
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias qwen --port 8080 --api-key local -c 4096 -np 1 --temp 0
```

Скопируйте `.env.example` в `.env` и выполните команды сборки и запуска выше.
Внутри контейнера `localhost` указывает на сам контейнер. Для сервера на хосте
в Docker Desktop используется `host.docker.internal`. В Linux можно запустить
обе службы в контейнерах, как в [тесте Docker](.github/workflows/test.yml).

## Тесты

Для проверки без модели в виртуальном окружении Python 3.13 выполните

```bash
python -m pip install -r requirements.txt
python -m unittest -v
```

GitHub Actions дополнительно собирает образ, запускает Qwen через llama.cpp
и проверяет, что на вопрос о траве приходит JSON с единственным полем `answer`
и непустым текстом.
